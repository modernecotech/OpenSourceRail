"""Readers and supporting schedules for a single, phased Baghdad concession."""

from html import escape
from itertools import chain
import json
from . import cartography as art, delivery
from .book import money, num, price
from .capital import write_csv
from .inputs import study
from .stage_access import RULES, NETWORK, OUT, stages
from .stage_orders import orders, works
from .raises import (
    trials,
    expansion_limit,
    price_second_issue,
    credit_exposure,
    inflation_room,
    PEAK,
    TARGET,
    TICKET,
    MIN_COVER,
    HURDLE,
    TEST,
)

URL = "cities/Iraq/Baghdad-stages/"


def view():
    data = study("Baghdad")
    geo = data["geography"]
    _, case = stages()
    case["access"] = geo["cases"]["extended"]["access"]
    return dict(name="Baghdad", geography=dict(geo, cases=dict(extended=case)))


def stage_map(folder):
    d = view()
    n = d["geography"]["cases"]["extended"]["net"]
    project, scale = art.projection(d)
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 352" width="1527" height="1056" role="img">',
        "<title>Baghdad | Two investment stages</title>",
        '<clipPath id="frame"><rect width="509" height="303"/></clipPath>',
        '<rect width="509" height="352" fill="' + art.PAPER + '"/>',
        '<g stroke-linejoin="round" stroke-linecap="round" font-family="Liberation Sans,Arial,sans-serif" font-weight="bold">',
        '<g clip-path="url(#frame)">',
    ]
    items.extend(art.draw(*x) for x in art.context(d["geography"], project))
    stops = iter(n["stations"].items())
    for op in art.content(d, False, project, scale):
        element = art.draw(*op)
        if op[0] == "point":
            key, v = next(stops)
            title = escape(" / ".join([key, *v["lines"]]))
            element = element[:-2] + "><title>" + title + "</title></circle>"
        items.append(element)
    if next(stops, None) is not None:
        raise ValueError("Incomplete stations")
    items.extend(["</g>", art.draw("box", 0, 303, 509, 49, art.INK)])
    features = []
    for i, (key, l) in enumerate(n["lines"].items()):
        number = 1 if key in NETWORK["first"] else 2
        x = 16 + i * 81
        items.append(art.draw("box", x, 314, 11, 5, art.COLOURS[i]))
        items.append(
            art.draw("text", x + 15, 319, "S" + str(number) + "   " + key, 8, art.WHITE)
        )
        features.append(
            dict(
                type="Feature",
                properties=dict(
                    stage=number, line=key, km=l["one_way_km"], calls=l["station_ids"]
                ),
                geometry=dict(type="LineString", coordinates=l["geometry"]),
            )
        )
    for key, v in n["stations"].items():
        features.append(
            dict(
                type="Feature",
                properties=dict(
                    id=key,
                    lines=v["lines"],
                    open_stage=1 if set(v["lines"]) & set(NETWORK["first"]) else 2,
                ),
                geometry=dict(type="Point", coordinates=v["coordinates"]),
            )
        )
    items.extend(
        [
            art.draw(
                "text",
                16,
                339,
                "Baghdad   /   S1 and S2 • Proposed routes    |    Map data © OpenStreetMap contributors, ODbL",
                7,
                art.WHITE,
            ),
            "</g></svg>",
        ]
    )
    (folder / "network.svg").write_text("\n".join(items) + "\n")
    (folder / "network.geojson").write_text(
        json.dumps(
            dict(type="FeatureCollection", features=features),
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def record(folder, cases):
    for name, key in [("annual", "annual"), ("quarterly", "quarterly")]:
        write_csv(
            folder / (name + ".csv"), list(chain.from_iterable(c[key] for c in cases))
        )
    write_csv(folder / "tests.csv", [c["terms"] for c in cases])
    write_csv(
        folder / "facilities.csv",
        [dict(case=c["terms"]["case"], **r) for c in cases for r in c["facilities"]],
    )
    write_csv(
        folder / "subscriptions.csv",
        [
            dict(case=c["terms"]["case"], pricing=k, investor=g, **r)
            for c in cases
            for k in ("investors", "repriced")
            for g, r in c[k].items()
        ],
    )
    main = cases[0]
    write_csv(folder / "tranches.csv", list(chain.from_iterable(main["accounts"])))
    write_csv(
        folder / "bills.csv",
        [
            dict(stage=j, level=level, group=kind, scope=k, amount=v)
            for level in ("optimised",)
            for j, order in enumerate(works(level), 1)
            for kind in ("build", "components", "upkeep")
            for k, v in order[kind].items()
        ],
    )
    write_csv(
        folder / "renewals.csv",
        [
            dict(stage=j, level=level, item=k, **v)
            for level in ("optimised",)
            for j, order in enumerate(works(level), 1)
            for k, v in order["renewals"].items()
        ],
    )
    selected = orders()[PEAK][:2]
    write_csv(
        folder / "routes.csv",
        [
            dict(after_stage=i, **v)
            for i, x in enumerate(selected, 1)
            for v in x["boarding"]["lines"]
        ],
    )
    write_csv(folder / "construction.csv", selected[-1]["programme"])
    stage_map(folder)


def publish(parent):
    folder = parent / OUT.name
    folder.mkdir(parents=True, exist_ok=True)
    cases = list(trials())
    record(folder, cases)
    group = {c["terms"]["case"]: c for c in cases}
    full, alone = cases[:2]
    order = orders()
    limit = expansion_limit(full, alone)
    issue = price_second_issue(full, alone)
    exposure = list(credit_exposure(full))
    write_csv(folder / "lenders.csv", exposure)
    limits = dict(
        buyer_peak=max(exposure, key=lambda x: x["buyer_balance"]),
        overall_peak=max(exposure, key=lambda x: x["debt_balance"]),
        annual_escalation=[inflation_room(x) for x in full["accounts"]],
    )
    comparison = [
        price_second_issue(group[new], group[old], issue["midpoint"])
        for new, old in (
            ("second delayed", "first only"),
            ("add M16 U01", "first only"),
            ("90% traffic", "first only at 90%"),
            ("75% traffic", "first only at 75%"),
        )
    ]
    write_csv(
        folder / "issues.csv",
        list(chain.from_iterable(x["groups"] for x in [issue, *comparison])),
    )

    def compact(c):
        return {
            key: val for key, val in c.items() if key not in ("accounts", "quarterly")
        }

    snapshot = dict(
        guidance=RULES,
        orders=order,
        boundary=limit,
        issue=issue,
        limits=limits,
        primary=compact(full),
        first=compact(alone),
        financial_close=False,
        construction_release=False,
    )
    (folder / "plan.json").write_text(
        json.dumps(snapshot, allow_nan=False, sort_keys=True, indent=2) + "\n"
    )
    plan = dict(
        cases=group,
        full=full,
        first=alone,
        boundary=limit,
        issue=issue,
        order=order[PEAK][:2],
    )
    plan["limits"] = limits
    plan["delivery"] = delivery.publish(folder, plan)
    reader(folder, plan)
    return plan


def year_end_renewals(full):
    """Bill at expiry for the second fleet, after construction and ramp-up."""
    f, g = full["facilities"]
    age = len(full["annual"]) - g["opening"] // 4
    system = works("optimised")[1]["renewals"][
        "traction storage and thermal protection"
    ]
    cost = system["amount"] if age % system["age"] == 0 else 0.0
    return cost * (1 + full["terms"]["costs"]) ** (
        len(full["annual"]) - f["opening"] // 4 - 1
    )


def reader(folder, p):
    case = p["cases"]
    audit = p["delivery"]
    pkg = audit["packages"][0]
    fast = audit["cash"]["earlier resized loans"]
    labour = pkg["resources"]
    full = p["full"]
    first = p["first"]
    a, b = p["order"]
    boundary = p["boundary"]
    f, g = full["facilities"]
    r = full["terms"]
    yr = full["annual"]
    own = full["investors"]
    step = full["repriced"]
    starter = first["terms"]
    issue = p["issue"]
    lead, _, entrant, _ = issue["groups"][4:]
    bridge = case["advance invoices"]
    bl1, bl2 = bridge["facilities"]
    pro1, pro2 = case["pro rata bank"]["facilities"]
    maxq = max(full["quarterly"], key=lambda x: x["before_reimbursement"])
    limit = case["all local debt"]
    nominal = year_end_renewals(full)
    limits = p["limits"]
    peak = limits["buyer_peak"]
    debt = limits["overall_peak"]
    rates = limits["annual_escalation"]
    inflation = case["build inflation"]["facilities"]

    def funding(label, k):
        return f"| {label} | {money(f[k])} | {money(g[k])} |"

    calls = "\n".join(
        f"| {x['year']} | {money(x['anchor'])} | {money(x['partner'])} | {money(x['buyer_draw'])} | {money(x['bank_draw'])} | {money(x['works'])} | {money(x['build_interest'])} | {money(x['cash'])} |"
        for x in yr[:8]
    )
    trials_table = []
    for key, heading in [
        ("first only", "First stage only"),
        ("two closes", "Two stages"),
        ("earlier fixed loans", "Earlier service with unchanged loans"),
        ("earlier resized loans", "Earlier service with resized loans"),
        ("earlier 90% traffic", "Earlier service at 90% traffic"),
        ("earlier escalation", "Earlier service, 3% annual works inflation"),
        ("second delayed", "Raise Stage 2 a year late"),
        ("reuse surplus", "Reinvest available cash"),
        ("advance invoices", "Banks reimburse a quarter later"),
        ("pro rata bank", "Local bank funds each invoice pro rata"),
        ("no buyer loan", "No buyer loan"),
        ("higher rate", "Local bank at 11%"),
        ("all local debt", "Bank funds all remaining works"),
        ("90% traffic", "10% fewer journeys"),
        ("75% traffic", "25% fewer journeys"),
        ("build inflation", "Construction prices rise 3% a year"),
        ("fixed fares", "Costs rise, fares freeze"),
        ("higher receipt", "$2.50, lower volume"),
        ("longer export term", "22-year export enquiry"),
    ]:
        x = case[key]["terms"]
        one, *other = case[key]["facilities"]
        later = money(other[0]["total"]) if other else "—"
        result = (
            "Pass"
            if x["screen"]
            else "Over budget" if not x["within_envelopes"] else "Fails"
        )
        trials_table.append(
            f"| {heading} | {money(one['total'])} | {later} | {money(x['equity'])} | {x['coverage']:.2f}× | {x['lead_irr']:.1%} | {x['irr']:.1%} | {result} |"
        )
    options = []
    for key, data in case.items():
        if key != "two closes" and not key.startswith("add "):
            continue
        t = data["terms"]
        next_case = orders()[PEAK][t["option"]]
        label = " + ".join(next_case["codes"][len(NETWORK["first"]) :])
        s = data["facilities"][1]
        options.append(
            f"| {label} | {s['km']:.1f} | {s['sites']} | {num(s['additional_paid'])} | {money(s['total'])} | {money(t['npv']-starter['npv'])} |"
        )
    (folder / "README.md").write_text(f"""# Baghdad • Raising capital in two stages

[30-page investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Investment plan](../Iraqi-Railway-Company/Investment-plan.pdf) · [Quarterly cash](quarterly.csv) · [Annual accounts](annual.csv) · [Funding tests](tests.csv) · [Engineering](../BATTERY.md)

**Invite a lead investor to subscribe {money(f['anchor'])} and seek a second {money(g['anchor'])} a year later.** Set a separate ${TARGET/1000:g}bn funding limit for each order. The first subscription would cover a {money(f['deposit'])} buyer payment, formation and finance fees and the first construction bills. Before signing, secure commitments for the full remaining cost, including interest, reserves and standby money.

One 35-year Baghdad concession would contain two orders. Start with complete lines M09, M15 and T03. They include the [eastern survey corridors](../First-lines/README.md). Add M16, T01 to the airport and U01 if the second financing closes. The [complete eight-line proposal](../../Baghdad/concession/README.md) remains a separate alternative. None of these estimates includes a second purchase of the same routes.

![First and second orders with station and street layers](network.svg)

[Open the map](network.svg) · [Download lines and stations](network.geojson) · [Inspect service loads](routes.csv) · [Construction sequence](construction.csv)

## What would make an earlier opening credible

[See the schedule, labour, machinery and SWOT](DELIVERY.md) · [Illustrated cost guide](Delivery-and-costs.pdf) · [Test a contractor price](Quote-check.html)

Allow six years for the first railway, then seven years from the separate second close for the larger ring order. The work overlaps. First fares arrive in years 7 and 9. The ring allowance is {RULES['mandate']['ring_build_quarters']} quarters. Bring both openings forward {RULES['test']['earlier_quarters']} quarters in the timing test. Ask contractors to price years 6 and 8 with the same lines and safety checks. Bring {money(fast['annual_equity_first_m'])} at formation, including {money(fast['annual_equity_first_m']-f['anchor'])} alongside the founder. That moves month 12 equity from {money(yr[1]['equity'])} to {money(fast['annual_equity_second_m'])} before any extra construction premium. The faster case needs earlier handovers and resized loans.

The first {f['km']:.1f} km allow **{money(pkg['installed_per_km'])}/km installed** and **{money(pkg['funded_per_km'])}/km through opening**. Station, train, depot, control, factory and rescue packages comprise {money(pkg['direct_m'])} before shared costs. [The bill](package-costs.csv) includes equipment and contracted work. [Recorded hours](labour.csv) cover {labour['identified_hours']/1e6:.2f} million hours in delivery and train works, with rail and fastener supply shown separately. Site services, special works, training and field vehicles need matched bids.

## What the company needs to raise

| Optimised local production | Stage 1 | Added in Stage 2 |
|---|---:|---:|
| Routes | {f['km']:.2f} km | {g['km']:.2f} km |
| Stations | {f['sites']} | {g['sites']} |
| Six-car trains | {a['fleet']} | {b['fleet']-a['fleet']} |
| Paid journeys per day at maturity | {num(f['additional_paid'])} | {num(g['additional_paid'])} |
{funding('Installed railway','installed')}
{funding('Construction interest','interest')}
{funding('Loan fees','fee')}
{funding('Insurance premium allowance','premium')}
{funding('Undrawn loan charges','undrawn_fee')}
{funding('Half the highest annual debt service','debt_reserve')}
{funding('Working cash','working')}
{funding('Formation and diligence','seed')}
{funding('Total needed','total')}
{funding('Proposed export buyer loan','buyer')}
{funding('Other bank lending','bank')}
{funding('Opening subscription','anchor')}
{funding('Further equity commitments','partner')}

The first order needs **{money(f['partner'])} more equity** after the lead payment. The extension needs another **{money(g['partner'])}** beyond the second subscription. Keep the two loan offers and unpaid capital commitments conditional on the evidence for each order. Cash for studies is capped at {money(f['seed'])}, starting with $150,000 for governance. Keep the rest in a controlled account until conditions are met. If the banks decline, reopen financing before any building contract.

Seek bids from Iraqi industrial investors and infrastructure funds for the remaining ordinary shares. Ask a local arranging bank to invite other lenders into the construction loan. Request a funded equity commitment, evidence of liquidity for each annual call and a remedy for default. Keep guarantees separate from paid-in capital. No investors or lenders have committed.

**Use the local works equity first.** Ask the Iraqi bank to commit at close and lend only when paid local bills would exceed the equity assigned to them. The first such draws fall in quarters {f['first_bank_draw']} and {g['first_bank_draw']} from formation. Export claims keep their own dates. This requires earlier equity calls. If the local bank funds the same share of every invoice from the start, the identical works and loan amounts need **{money(pro1['total'])} and {money(pro2['total'])}** through opening. Both exceed the limit after interest and commitment fees.

**Protect the construction price.** The unspent margins are {money(-f['gap'])} and {money(-g['gap'])}. At fixed loan amounts these absorb annual increases of just {rates[0]:.2%} and {rates[1]:.2%}, respectively, on invoices after the deposit. Both use the same price date at formation. At 3%, the orders require {money(inflation[0]['total'])} and {money(inflation[1]['total'])}. Secure fixed rates, a funded contingency or a smaller scope before proceeding.

## The first eight years

| Year | Lead or new investor | Other equity | Buyer draws | Bank draws | Works | Build interest | Closing cash |
|---:|---:|---:|---:|---:|---:|---:|---:|
{calls}

The last column includes earmarked cash. The [annual accounts](annual.csv) also include fees, reserves, operations and payments on loans. [See each quarter by order](tranches.csv). The investors subscribe at the start of the year, lenders reimburse eligible bills at the end of each quarter. Require binding commitments at each close, evidence of available funds and replacement rights following a missed payment.

- **Year 1**. The first investor subscribes {money(f['anchor'])}. Test ownership, draw conditions and the 35-year land offer. Include factories, yards, depots, station businesses and solar sites. Ring-fence each construction account.
- **Year 2**. Seek the second investor's {money(g['anchor'])} and call {money(yr[1]['partner'])} for the first order. Without further equity, even with both sets of loans, Stage 1 would run out in quarter {f['first_unfunded']} and Stage 2 in quarter {g['first_unfunded']} from the start.
- **Years 3–8**. Call equity against signed work programmes. Year {max(yr,key=lambda x:x['partner'])['year']} has the largest additional call of {money(max(x['partner']for x in yr))}. Test opening Stage 1 in year 7 and Stage 2 in year 9. If banks allow, apply {money(case['reuse surplus']['terms']['retained'])} earned by Stage 1 to the following year's order. Secure the backstop until that money is available.
- **If the second raise fails**, complete Stage 1 on its original funding. Its nominal pre-tax equity IRR is {starter['irr']:.1%} and the lead investor's is {starter['lead_irr']:.1%} at equal share prices. Postpone the new order, keep its route rights and avoid signing its supply contracts.

### What happens if the bank pays late?

Arrange direct settlement with suppliers on each agreed draw date. If the company pays invoices before receiving that quarter's loans, the maximum shortfall across the two dedicated accounts is **{money(maxq['before_reimbursement'])} in quarter {maxq['q']}**. That figure allows for the unspent equity in each account.

Ask for separate revolving limits of {money(bl1['bridge_limit'])} and {money(bl2['bridge_limit'])} against all qualifying bills for up to one quarter. In the [advance invoices test](tests.csv), each draw clears at quarter end. The two limits peak at different times. Price 9% on amounts used, 2% upfront and 0.5% a year on the rest. Interest and fees add {money(bridge['terms']['all_in']-r['all_in'])}. Stage totals rise to {money(bl1['total'])} and {money(bl2['total'])}. That breaches both stage limits. Negotiate direct payment or resize the first order. A longer delay would need another test. This facility cannot replace an equity commitment.

## What a UK guarantee could support

Ask OpenSourceRail UK to obtain origin evidence and quotations. See [each component](bills.csv) and the [buyer facility tests](facilities.csv). The prospective export contracts are {money(f['contract'])} and {money(g['contract'])}. Seek documented UK value of {money(f['uk'])} and {money(g['uk'])}, respectively. Obtain separate confirmation for third-country and local costs. Allow 15% in buyer cash at each signature and seek up to 85% in supported credit. On a hypothetical $2bn eligible export contract the 15% alone would be $300m. A guarantee protects a lender. The borrower must still service the loan.

The normal [Buyer Credit Facility](https://www.gov.uk/guidance/buyer-credit-facility) limit applies to the accepted contract. Verify the [buyer's resources](https://www.gov.uk/government/publications/guide-to-credit-terms/uk-export-finance-guide-to-credit-terms), [origin policy](https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content) and [current cover for Iraq](https://www.gov.uk/guidance/country-cover-policy-and-indicators#iraq). A second $200m does not automatically qualify another order. Obtain written approval of any 10% borrowed contribution before relying on 5% equity.

The two [buyer loans](lenders.csv) would require limits totalling **{money(r['buyer'])}** at the second close. The largest outstanding principal at quarter end is {money(peak['buyer_balance'])} in quarter {peak['q']}. The first order has already started repayments. Across both types of loan the peak is {money(debt['debt_balance'])} in quarter {debt['q']}. The signed columns are cumulative amounts agreed at each close. They do not show unused facilities. Check settlement within each quarter, the end of the draw period and any obligations on undrawn amounts. None of these figures is a measure of the government’s maximum liability.

On 28 December 2026, [UKEF’s Iraq entry](https://www.gov.uk/guidance/country-cover-policy-and-indicators#iraq) indicated medium and long-term cover with location checks. It quoted a market risk appetite of £1bn to £2bn for the country. This is guidance across transactions. It gives Baghdad no reserved allocation. Ask about the exact route locations, sterling conversion, other exposures and security at both closes. Keep the orders and accounts in US dollars for this comparison.

Even if banks financed every dollar of work outside the export packages, other subscribers would still have to provide {money(limit['facilities'][0]['partner'])} and {money(limit['facilities'][1]['partner'])} beyond the two opening cheques. That deliberately high borrowing test exceeds both budgets and leaves only {limit['terms']['coverage']:.2f}× annual debt cover. It fails the minimum.

Ask separately about eligible local costs. [OECD category II for Iraq](https://www.oecd.org/content/dam/oecd/en/topics/policy-sub-issues/aid-and-export-credits/cty-class-en.pdf#page=4) and [Arrangement article 11](https://one.oecd.org/document/TAD/PG%282026%291/en/pdf#page=9) give a 50% outer limit relative to export contract value. The amounts to investigate are at most {money(f['local_ceiling'])} and {money(g['local_ceiling'])}. Support above 15% is subject to prior notification. No such support is included. Replace or reduce existing funding for any approved amount, verify the UK content basis and obtain fresh consent on both packages.

## Return on cash actually subscribed

| Test | Stage 1 | Stage 2 | Equity | Min annual cover | Lead IRR | All equity IRR | Financial screen |
|---|---:|---:|---:|---:|---:|---:|---|
{chr(10).join(trials_table)}

All trials start from [the same optimised unit rates](../COSTS.md). Check both funding limits and confirm the terms of the two loans. No binding quote, tariff, passenger survey, project approval, credit decision or equity subscription exists. The calculations exclude taxes, currency hedging, government payments, resale, shop earnings and advertising income. They assume rent-free rights for the concession. A positive IRR alone cannot establish debt capacity.

At one issue price the founder ultimately holds {own['start_investor']['fraction']:.2%} and could earn {own['start_investor']['irr']:.2%} annually. If new shares cost 12% more for each year elapsed, the founder retains {step['start_investor']['fraction']:.2%} and earns {step['start_investor']['irr']:.2%}. This redistributes returns. The railway earns the same cash. Require valuation and shareholder approval for each issue. [Compare subscriptions](subscriptions.csv).

### How can the first shareholders preserve their investment?

At one price, expanding reduces the founder’s present value by {money(-issue['groups'][0]['gain'])} compared with finishing Stage 1 alone, even though all investors together gain {money(r['increment_npv'])}. The first shareholder vote should address that dilution.

Set one price for committed Stage 1 shares, including later calls. Quote the Stage 2 shares separately. At a 12% discount rate, the lower price that preserves the original shareholders’ present value is about {issue['minimum']:.3f} times the first issue price. The highest multiple at which the new lead subscriber can still earn 12% is about {issue['maximum']:.3f}. At the midpoint of {issue['midpoint']:.2f}, the founder holds {lead['fraction']:.2%} and earns {lead['irr']:.2%} a year. The new lead holds {entrant['fraction']:.2%} and earns {entrant['irr']:.2%}. These are negotiation tests. No valuation is agreed.

[Compare four investor groups and five cases](issues.csv). Check `interval_feasible` for whether any price could work. Check `feasible` for the price on that row. Use dividends discounted to formation. Divide their present value by issued shares to compare each old share with its value without expansion. The earliest new subscriber pays at the second close and sets the upper price. With 10% fewer journeys, **no single issue price meets both conditions**. Revisit the scope and value at that point.

## Which expansion merits the second raise?

| Added lines | km | New sites | Added paid/day | Stage 2 cost | Added equity NPV |
|---|---:|---:|---:|---:|---:|
{chr(10).join(options)}

Compare the equity cash flows with finishing Stage 1 alone, discounted at 12% to the first subscription. Of the complete extensions between 135 and 165 km, M16, T01 and U01 give the largest added present value. They need about **{num(boundary['required_extra'])} additional daily journeys** to match the value of stopping at Stage 1 at the same prices and borrowing. Verify the airport section separately. M16 and U01 alone have a higher present value but leave the airport outside the railway. Seek evidence of airport demand or a contribution before committing to the full option.

Pool receipts only inside the proposed Baghdad concession. Stage 2 in isolation reaches {g['incremental_cover']:.2f}× repayment cover at its weakest point. The combined minimum is {r['coverage']:.2f}×. Shared security and accounts need the first lenders' consent. Reject or resize the expansion if the combined business misses {MIN_COVER:.2f}×, needs unfunded calls, loses value or breaches train capacity.

## Calculation and verification

Read [the construction and finance inputs](../raises.toml), [capital model](../raises.py), [order calculation](../stage_orders.py), [street survey](walks.json), [equipment lives](renewals.csv) and [complete order record](plan.json). All figures are millions of US dollars unless stated. Work uses fixed prices at the optimistic 2026 rates. Quotes must cover procurement, construction, acceptance and cost risk. The initial power and construction assumptions are in the [local manufacturing study](../BATTERY.md).

- Count each resident once at the shortest walk on the street graph. Split exact ties. Give full weight within 800 m and half from 800 to 1,300 m. Test 2.4 linked trips per person, 15% by rail, 95% collected and 350 equivalent paid days. Test $2 net per paid trip. No extra airport, visitor or growth premium. Allow 1.25 boardings per linked journey, 8.5 km maximum assumed mean per boarding and unequal onboard loads. Check actual platform movements and origin-destination flows.
- Run trains every {PEAK} seconds at peak and every six minutes in the shoulders and evenings. Run for 18 hours every day. Allow {RULES['mandate']['build_quarters']} quarters to build the first lines, with the next close {RULES['mandate']['interval_quarters']} quarters after the first. Allow seven years for the extension with a third road plant set and casting yard. On the long rings, price distinct morning and afternoon crews and verify the access permits. Include at least {RULES['mandate']['trial_months']} months to test each order. Survey sites, validate 270-tonne braking and charging, prove production and certify unattended running before accepting the timetable. Keep the six-minute proposal as a failed first-stage peak comparison.
- Each order repays its own 7.5% 15-year export loan with equal principal every half year and a 9% 20-year bank loan with level quarterly payments from service. Cap debt at 80% of installed cost and bank lending at remaining local scope. Reduce lending to keep annual cover at least 1.30× with 10% fewer journeys. Confirm the bank appetite and draw dates. Test 2% fees, a 5% allowance on buyer principal for insurance and 0.5% a year on undrawn loans. Obtain a premium quote.
- Spend 15% of the export package at each close. On the original dates, spread each annual invoice share evenly over four quarter ends. For an earlier opening, keep deposits and spread the other shares in proportion to how much of each work period falls in each new quarter. Pay construction interest on prior balances. Set aside half the highest annual debt service and three months of running costs. Start each passenger increment at 60%, then 80%, then full demand. Fares, operations and renewal costs rise by 3% per year from first service. Size quarterly deposits to fund each replacement when due and 3% handback cost on expiry.
- Allow 50% of the initial automation equipment price for replacement after 15 years. At year 35, spend {money(yr[-1]['renewal_bill'])} on renewals and handback including {money(nominal)} on traction storage for the second fleet. This assumes a serviceable fleet on return. Verify the transfer contract, duty cycles, battery warranties and disposal costs.
- Apply available receipts first to operations, scheduled replacement contributions and loans. Retain surpluses until both orders in the case operate and cover passes. Pay dividends at year end. Return residual reserves at year 35. Terminal land and railway value to shareholders is zero. Record any cash deficit as a separate emergency subscription. The tests distinguish debt cover, shareholders’ present value, capacity and the funding limit for each order.

In [the funding tests](tests.csv), `cash_test` requires adequate capacity and annual cover, no rescue subscription and positive equity value at 12%. The full `screen` also checks the actual debt share of each order, 90% traffic cover at each close and the two $2bn limits. It requires a nonnegative present value for each subscribing group at equal prices. An extension must preserve the combined equity value of the first order on matching terms. The [separate share negotiation](issues.csv) also tests whether early shareholders retain their personal value. All these are comparisons, subject to the stated settlement terms and outstanding evidence.

Run `python3 -m cities.Iraq.stage_access --data PATH --check` against the [retained inputs](../METROPOLITAN.md), then `python3 -m cities.Iraq.publish --check`. The cash records use consecutive quarters from formation. Each start-of-year subscription precedes that year's invoices. Rows in [tranches.csv](tranches.csv) describe the two orders. [Quarterly cash](quarterly.csv) and [annual accounts](annual.csv) describe the concession by scenario. Settlement between accounts cancels in the cash check. A blank return indicates no unique nonnegative result under the model.
""")
