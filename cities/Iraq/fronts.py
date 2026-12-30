"""One decision for the company and a directory for separate network studies."""

import csv
import tomllib
import os

from .book import BRIEF_PAGES, FIRST_CITY_PAGE, money, num, price
from .brief import FIRST_RELEASE
from .capital import SEED
from .evaluation import folder as study_folder
from .finance import P
from .funding import ASSUMPTIONS
from .inputs import HERE
from .report import ORIGIN, directory
from .survey import NAMES, REGION
from . import raises

COMPANY = "Iraqi-Railway-Company"
HISTORY = "https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq"


def readers(root, first, stages):
    review = stages["review"]
    case = review["alone"]
    t = case["terms"]
    (f,) = case["facilities"]
    a, full = review["pair"]
    service = review["cases"]["Order1"][review["preference"]]
    start = a["programme_bid"]["first_service_month"]
    dividend = next(y["year"] for y in case["annual"] if y["paid_out"] > 0)
    with (root / "data/independent.csv").open() as stream:
        names = [row["network"] for row in csv.DictReader(stream)]
    if names != list(NAMES):
        raise ValueError("Check network order against the city maps")
    entries = list(directory(names))
    evidence = review["founding"]
    example = evidence["journeys"]["peak"]["examples"]["medical_city"]
    ready = evidence["alternatives"]["Ready"]
    (root / "README.md").write_text(f"""# A private urban railway for Iraq

**[Read the {BRIEF_PAGES}-page proposal for Baghdad]({COMPANY}/Investor-brief.pdf)** · [Check the cash flow]({COMPANY}/Baghdad-capital.xlsx) · [Find another city]({COMPANY}/README.md#individual-proposals)

**We invite investors to establish the Iraqi Railway Company.** Baghdad’s vision is a {full["km"]:.1f} km railway with {full["sites"]} stations. Three rings, four through routes and one local link would connect the city with its suburbs and nearby towns. The Iraqi company would run trains, maintain the railway and operate station shops under a proposed 35-year concession.

**Phase 1 proposes four complete lines.** T01 connects the airport forecourt and Nahrawan, T02 serves Basmaya and T03 serves Abu Ghraib. The M09 ring links all three at five interchanges. Passengers would pay once for the journey, including changes. [See the full network](../Baghdad/concession/README.md) and [how the first four lines were selected](Baghdad-stages/README.md).

**At financial close the four lines would require {money(t['equity'])} in equity.** Investors would commit this amount together and supply {money(f['first_year_cash'])} for year one. Each shareholder would pay the same percentage of every call and receive that percentage of dividends. The first dividend could come in year {dividend}. The projected annual return on the actual payments is {t['irr']:.2%} before tax. The concession, funding and land remain unconfirmed. Capital is at risk.

A founder could keep receiving dividends or seek a [partial or full exit]({COMPANY}/Investor-brief.pdf#page=26) through a possible Iraq Stock Exchange listing after fares begin. Approval, profits and willing buyers would be needed. The projected return assumes the founder holds the shares.

**The decision today** is to invite expressions of interest, appoint an independent lead and authorise up to ${num(FIRST_RELEASE*1e6)} for formation and legal work within a {money(SEED)} development budget. After 90 days, fund a detailed study, change the scope or stop. No construction commitment is sought at this stage.

A passenger from Abu Ghraib could reach Imamain Al-Kadhimain Medical City in an estimated **{example["minutes"]:.0f} minutes** on T03 and M09 with one fare. Test the trip from real homes. Those two lines could operate as a smaller first contract, with {money(ready["equity_m"])} of equity if the factory retains the three-line capacity. The [two, three and four-line comparison]({COMPANY}/Investor-brief.pdf#page=15) shows what each could buy. Only the four-line proposal covers all four priority destinations.

## The Baghdad vision

[![Baghdad’s eight routes with M09, T01, T02 and T03 in colour](Baghdad-stages/network.svg)](Baghdad-stages/network.svg)

**Reserve the other four routes now.** The M15 central ring, M16 outer ring, T04 and U01 would add {full['km']-a['km']:.1f} km and {full["sites"]-a["sites"]} station sites. The [full city study]({COMPANY}/Investment-plan.pdf#page={FIRST_CITY_PAGE}) includes Phase 1. Its ridership and commercial income belong to that separate assessment. Using the Phase 1 assumptions, raising funds for all four additions after {raises.STEP * 3} months would change net present value by **{money(review["both"]["terms"]["increment_npv"])}** at a {raises.HURDLE:.0%} target. Keep the routes available and revisit timing before seeking further commitments.

| Baghdad Phase 1 | Planning assumption |
|---|---|
| Railway | {a['km']:.1f} km, {a['sites']} stations, {service['active']} trains in service and {service['spare']} in reserve |
| Passenger service | Every {t['interval']/60:g} minutes at peak. Assume {num(t['daily'])} paid journeys a day at maturity, averaging {price(t['ticket'])} |
| Delivery | T01, T03 and M09 after month {start} from financial close, then T02 after month {a["programme_bid"]["latest_month"]}. Subject to depot access and approval |
| Installed cost | {money(f['installed'])} including stations, trains, depots, factories, power, transport and installation |
| Funding through opening | {money(f['total'])} including financing, formation and reserves. No approvals assumed |
| Sources to secure | {money(t['equity'])} from shareholders and {money(f['buyer']+f['bank'])} from banks |
| Proposed loans | {money(f['buyer'])} against the {money(f['contract'])} export contract and {money(f['bank'])} from Iraqi banks. [What the {P['loan_share']:.0%} covers](FUNDING.md#what-does-the-85-cover) |

## What each partner would do

- **Investors** would form the Iraqi operator, employ and train local teams, and arrange funding. The business could operate station shops and services under viaducts. The company could retain the profit after staffing, stock and other costs. [See who would pay and when](FUNDING.md).
- **Iraqi authorities** would assess public value and grant agreed rights for the routes, stations, depots, factories, power sites and commercial space. Discuss affordability, access and displacement with the affected communities. [Review the proposed agreement]({COMPANY}/Investor-brief.pdf#page=9).
- **A proposed UK OpenSourceRail partner** would help Iraqi teams standardise parts and civil works, transfer skills and secure eligible UK supply. [Check the cost basis](COSTS.md) and [local production plan](Baghdad-stages/PRODUCTION.md).

**Why open three lines together?** Passengers would be able to change between the airport line and T03 via the ring on day one. M09 would share the T01 and T03 depots. T02 has its own outer depot and is part of the same investment. Confirm the three sites, the timetable for empty trains, backup power and summer cooling before releasing construction funds. [Review the delivery plan](Baghdad-stages/README.md).

## Beyond Baghdad

The [national comparison](../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) looks at independent opportunities. [Central Euphrates](Mid-Euphrates/README.md) links Karbala, Najaf, Hillah, nearby towns, villages and airport corridors on one railway. Assess it as an alternative to the three local proposals.

[Full investment plan]({COMPANY}/Investment-plan.pdf) · [Chapter guide]({COMPANY}/README.md) · [Maps, data and calculations](data/README.md)
""")
    guide(root / COMPANY, entries, t, f, full)
    finance_note(root, case, review)
    field_guide(root, first, entries)
    records(root / "data", entries)


def guide(folder, entries, t, f, full):
    rows = []
    for i, (name, _, start, end) in enumerate(entries):
        pages = str(start) if start == end else f"{start}–{end}"
        if i < len(NAMES):
            path = os.path.relpath(study_folder(name) / "README.md", HERE / COMPANY)
            label = (
                "Central Euphrates"
                if name == REGION
                else "Baghdad, full network" if name == "Baghdad" else name
            )
            rows.append(
                f"| [{label}]({path}) | [{pages}](Investment-plan.pdf#page={start}) |"
            )
        else:
            rows.append(f"| {name} | [{pages}](Investment-plan.pdf#page={start}) |")
    cities = "\n".join(rows[: len(NAMES)])
    annex = "\n".join(rows[len(NAMES) :])
    (folder / "README.md").write_text(f"""# Iraqi Railway Company

**We invite founders to lead a 90-day review in Baghdad.** Start with up to ${num(FIRST_RELEASE*1e6)} for formation and governance inside a {money(SEED)} development limit. Indicate interest without committing construction funds. Verify demand, site rights, prices and loan terms before deciding what to finance.

The proposed company would need **{money(t['equity'])} in equity commitments** at financial close for the first four lines of [Baghdad’s eight-line vision](../Baghdad-stages/README.md). The {t["km"]:.1f} km first phase connects Baghdad airport, Nahrawan, Basmaya and Abu Ghraib via the M09 ring. The full network would reach {full["km"]:.1f} km. The first year requires **{money(f['first_year_cash'])}** from the investor group. Each investor chooses a stake and contributes that share of each payment.

1. [Read the {BRIEF_PAGES}-page investment proposal](Investor-brief.pdf) for the company, route map, funding request, projected dividends and risks.
2. [Follow a passenger from Abu Ghraib](Investor-brief.pdf#page=4), [compare the three contract sizes](Investor-brief.pdf#page=15) and [review the founders’ decision](Investor-brief.pdf#page=30).
3. [Calculate your share of the payments](Baghdad-capital.xlsx) over the proposed 35-year concession. Enter your stake in **Summary C17**. See **Returns** from row 79 for sale targets. Change fare and demand on **Fare review**.

[Could I sell my stake?](Investor-brief.pdf#page=26) Once the first lines earn fares the founders could prepare for an Iraq Stock Exchange listing. [Compare a partial and a full exit](../FUNDING.md#could-a-founder-sell-some-or-all-of-their-shares). The model relies on dividends. No sale date, price or buyer is assured.

The **[investment plan](Investment-plan.pdf)** opens with those same {BRIEF_PAGES} pages. Continue at [page {BRIEF_PAGES+1}](Investment-plan.pdf#page={BRIEF_PAGES+1}) for the directory, then page {FIRST_CITY_PAGE-1} for the difference between Phase 1 and a full city network. If your viewer ignores a link, enter the printed page number or use the PDF bookmarks.

## Individual proposals

Each chapter studies a complete railway with its own demand, fare, commercial operations and financing. The Baghdad chapter includes the Phase 1 routes. Central Euphrates overlaps Hillah, Karbala and Najaf. Keep all accounts separate.

| Map and local plan | Book pages |
|---|---:|
{cities}

To share one study, print the indicated range to PDF. From the repository root, `python3 -m cities.Iraq.publish --extract Basra` saves that chapter with links in `build/iraq-extracts/`. Substitute any city name, `Mid-Euphrates` or `all`.

## Supporting evidence

| Subject | Book pages |
|---|---:|
{annex}

[Baghdad funding](../FUNDING.md) · [Cost basis](../COSTS.md) · [Data and methods](../data/README.md) · [Iraq overview](../README.md)
""")


def finance_note(root, case, review):
    from .stage_chapter import contrast
    from .reserve_funding import export_request

    joint = contrast(review, trial="both")
    late = contrast(review, trial="joint cost delay")
    slow = contrast(review, trial="crew delay")
    lost_margin = joint["second_payment_gap_m"]
    evidence = review["founding"]
    delayed = evidence["delayed_draw"]
    sale = evidence["share_sale"]
    rules = raises.RULES["listing"]
    targets = "\n".join(
        f"| {what} | {x['sold']:.2%} | {x['retained']:.2%} | ${x['recovery_m']:.2f}m | ${x['hurdle_m']:.2f}m |"
        for what, x in (("Partial exit", sale["partial"]), ("Full exit", sale["full"]))
    )
    fare_review = evidence["fare_review"]
    fixed = fare_review["fixed"]
    home = fare_review["example"]
    current_fx = fare_review["settlement"]
    response = evidence["response"]
    fares = "\n".join(
        f"| {price(x['net_usd'])} | {money(x['revenue_m'])} | {x['cover']:.3f}× | {x['required_trips_m']:.2f}m | {trial['annual_trips_m']:.2f}m | {trial['cover']:.3f}× | {trial['mature_load']:.1%} |"
        for x, trial in zip(fixed["fares"], response["trials"], strict=True)
    )
    largest = max(case["annual"], key=lambda r: r["equity"])
    ledger = case["annual"][case["terms"]["low_year"] - 1]
    slack = (joint["cover"] - raises.MIN_COVER) * ledger["service"]
    from .capital import REQUEST

    (f,) = case["facilities"]
    t = case["terms"]
    yrs = case["annual"]
    rows = "\n".join(
        f"| {x['year']} | {money(x['uses'])} | {money(x['buyer_draw']+x['bank_draw'])} | **{money(x['equity'])}** | ${x['equity']/100:.2f}m |"
        for x in yrs[: f["opening"] // 4]
    )
    development = "\n".join(
        f"| {key} | ${num(value*1e6)} |"
        for key, value in REQUEST["development"].items()
    )
    owner = case["investors"]["all"]
    refs = ASSUMPTIONS["references"]
    enquiry = export_request(review["pair"][0], case, joint)
    labels = {
        "vehicles": "Trains",
        "line_traction_supply": "Traction power supply",
        "grid_charging_buffers": "Grid connections, charging and storage",
        "brake_protection_recovery": "Braking, protection and recovery",
        "signalling_comms": "Signalling and communications",
        "tooling_recovery": "Production tooling",
        "design": "Design",
    }
    purchase_rows = "\n".join(
        f"| {labels[x['item']]} | {x['gross']:,.2f} | {x['fraction']:.0%} | {x['included']:,.2f} |"
        for x in enquiry["items"]
    )
    share = P["loan_share"]
    debt = f["bank"] + f["buyer"]
    (root / "FUNDING.md").write_text(f"""# How would Baghdad Phase 1 be financed?

**The first four routes require {money(f['total'])} through opening.** That is {money(f['installed'])} to install the railway and {money(f['total']-f['installed'])} for financing, reserves, working capital and formation. Deduct the proposed {money(f['buyer']+f['bank'])} of borrowing. The remaining **{money(f['equity'])}** is the equity to raise from investors. Require signed funding commitments before construction.

[Funding diagram, page 21](Iraqi-Railway-Company/Investor-brief.pdf#page=21) · [Check the workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Cost and delivery plan](Baghdad-stages/README.md)

## Who supplies the money?

| Proposed source | US$ millions | Proposed terms |
|---|---:|---|
| Shareholders together | {f['equity']:,.1f} | Four annual calls, in proportion to ownership |
| Bank lending with UK export cover | {f['buyer']:,.1f} | {raises.RATE:.1%} for {f['export_term']} years |
| Iraqi bank group | {f['bank']:,.1f} | {f['bank_rate']:.1%} for {raises.TERM} years |
| **Total** | **{f['total']:,.1f}** | Indicative terms only |

Start with a {price(t['ticket'])} average fare and {num(t['daily'])} paid journeys at maturity. Allow for the years as ridership builds up. Deduct staff, power, minibuses, routine maintenance and money set aside for replacement equipment. Size the Iraqi loan so that, even with **10% fewer passengers and 25% lower solar yield**, each year’s remaining cash is at least {raises.MIN_COVER:.2f} times the scheduled debt payment. Round the maximum loan down in steps of ${raises.SUBSCRIPTIONS["local_loan_step_m"]:g}m. At {f['stress_cover']:.4f} times, the downside has almost no room for further loss.

The calculation includes a {raises.M["premium_share"]:.0%} allowance on buyer principal for the guarantee premium. It charges {raises.M["standby_rate"]:.1%} a year on undrawn loans. Obtain quotes for both.

Full repayments are modelled from the opening of all four lines. Confirm each contract’s start of credit and repayment dates with lenders. Rates, guarantees, eligibility and disbursement dates are assumptions. Any shortfall requires a new cash calculation.

### When is repayment tightest?

The model sets aside **${f["debt_reserve"]:.2f}m** to cover the largest {REQUEST["debt_reserve_months"]} consecutive months of scheduled loan payments. It also reserves ${f["working"]:.2f}m for operations. This cash is included in the funding total.

With both shocks, the weakest year clears the modelled minimum by only **${slack*1e6:,.0f}**. In quarter 17 the railway has {money(joint["first_payment_surplus_m"])} left after paying lenders. Retain that cash. The following quarter includes a UK loan instalment and runs {money(lost_margin)} short on its own. The first six months together cover payments {joint["first_six_months_cover"]:.3f} times. If lenders require {raises.MIN_COVER:.2f} every six months, reduce the loan and recalculate equity. A cash reserve can pay a bill but cannot change this ratio. Lower solar yield would also add ${(joint["working_m"]-f["working"])*1e6:,.0f} to the working cash requirement.

### Can the fare and the number of trips be achieved together?

Use **Fare review** in the [capital workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx). Enter the collected USD fare in `C34` and a percentage change in trips in `G34`. The trial does not overwrite the subscription plan.

Year {fare_review['year']} starts at {P['ramp'][0]:.0%} of mature use. Keep {fixed['journeys_m']:.3f} million paid trips, {money(fixed['opex_m'])} of operating costs, {money(fixed['renewals_m'])} for renewals and {money(fixed['debt_service_m'])} for lenders. Each journey pays once, even with a train change. The first three columns change only the price. The fourth gives annual trips needed to reach {raises.MIN_COVER:.2f}×. The final three test how riders might respond to price.

| Fare | Fixed trips revenue | Cover | Trips needed | Response trial trips | Trial cover | Mature peak use |
|---|---:|---:|---:|---:|---:|---:|
{fares}

The minimum at fixed demand is ${fixed['required_fare']:.4f}, or {price(fixed['minimum_cent_fare'])} rounded up to a cent. A {price(fixed['fares'][2]['net_usd'])} fare needs {fixed['fares'][2]['change_needed']:.1%} more trips. The response trial applies the [city model](plan.toml) elasticity of {response['elasticity']:g} to walk-up demand only. It holds minibus use and service costs fixed. Loads above 100% need new capacity or a lower traffic estimate. No Iraqi price response has been measured. Verify fares and trip counts together before using any figure.

For {home['workdays']} workdays at two fares a day, one commuter pays **IQD {num(home['monthly_iqd'])}**. Two pay IQD {num(home['pair_iqd'])}, about {home['share_household']:.0%} of [national mean household spending in the earlier survey](https://mop.gov.iq/archives/29726). The comparison uses [IQD {num(home['iqd_per_usd'])} per dollar](https://cbi.iq/news/view/3355) for illustration. It cannot establish affordability for a Baghdad household. Ask about actual bus connections, shared vehicles, passes and discounts. Require a named payer, claim evidence and dates for any subsidy.

A fixed dinar fare yielding {1-current_fx['share']:.0%} fewer dollars per ticket leaves {price(current_fx['net_usd'])} and {current_fx['cover']:.3f}× cover, with unchanged dollar costs and loans. Test exchange protection and permitted fare changes with lenders. This measures lost proceeds per fare. It differs from a {1-current_fx['share']:.0%} rise in the dinar price of a dollar.

## What must be paid before opening?

Approve up to **${num(FIRST_RELEASE*1e6)}** for formation and legal work first. The board can release the rest of the initial 90-day budget against evidence and invoices.

| Development allowance | US dollars |
|---|---:|
{development}
| **Total** | **${num(SEED*1e6)}** |

Further feasibility, permitting and financing work needs a separate budget when defined. If the project stops, early spending could be lost. At financial close credit agreed development spending towards subscriptions. The full {money(SEED)} is already counted in the first year.

| Year from close | Uses | Loans drawn | Equity at start of year | Per 1% stake |
|---:|---:|---:|---:|---:|
{rows}

The first year requires **{money(f['first_year_cash'])}**. With {money(SEED)} credited, the **new deposit into the company at close is {money(f['fresh_at_close'])}**. Signing costs including the export deposit and development allowance account for {money(f['cash_at_close'])}. Net needs reach {money(f['first_quarter_cash'])} through the first quarter. Each amount is included in the annual call.

The largest call is {money(largest['equity'])} at month {(largest['year']-1)*12}. Keep binding commitments for all {money(f['later_calls'])} due after the first year. No early fares are used to pay construction invoices.

The [quarterly plan](Baghdad-stages/quarterly.csv) assumes the banks can reimburse eligible invoices on time. Paying suppliers before the banks release cash can require as much as **{money(t['temporary_shortfall'])} temporarily**. Agree payment on the same day or secure a separate revolving line and reprice its interest and fees.

If **both lenders pay a full quarter late**, two claims may overlap before settlement. The peak uncovered amount reaches **{money(delayed['limit_m'])} in quarter {delayed['peak_q']}**. Use a temporary facility for unpaid claims only. Keep early fares, working capital and debt reserves out of the calculation. Scheduled debt payments remain in place.

A revolving line at {delayed['annual_rate']:.0%}, with a {P['fee']:.0%} arrangement fee and {delayed['standby_rate']:.1%} on unused capacity, would cost {money(delayed['cost_m'])} through settlement. Investors funding those charges could earn {delayed['equity_irr']:.2%} before tax. This sensitivity keeps the same underlying debt costs and charges interest on balances carried between settlements. It gives no credit for any delay in starting interest on the main loans. Obtain actual settlement terms and a price for the facility.

## How to place the shares

Use the [shareholder workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx) to record the proposed stake in `Summary!C17` and the amounts offered in `Funding!D27:D29`. An expression of interest earns no credit towards a binding commitment. Keep conditional and signed amounts separate. Confirm disbursement dates and the conditions for each lender before treating a gap as covered.

1. Obtain written lending proposals and updated contractor prices. Appoint the Iraqi company’s investment adviser and issue one information pack and timetable.
2. Invite non-binding interest from local business groups, infrastructure funds and operating partners. Ask for their share of the total and ability to meet each call. Each 1% represents **${t['equity']/100:.2f}m** over the four calls. There is no prescribed minimum stake.
3. Confirm the final amount and obtain signed subscriptions, proof of funds and a remedy for missed calls. Agree governance, share rights, reporting, dilution and protection for additional costs.
4. Keep ownership and procurement separate. Require interested shareholders to disclose conflicts before tendering and abstain from award votes. Compare bids independently. Record supplier liability for delays or defects, the company contingency and the vote required for further calls.
5. Release construction funds only when the round is fully covered, depot and route rights are secured and the concession and financing conditions are met. A funding shortfall requires a fresh decision.

## What does the 85% cover?

**{share:.0%} of {money(f['contract'])} gives {money(f['buyer'])} of buyer credit.** The [standard credit terms]({refs['repayment']}) apply to the export contract. The loan would fund {f['buyer']/f['installed']:.1%} of Baghdad’s installed railway. The Iraqi company would pay {money(f['deposit'])} directly from equity. That payment is already in the budget.

UK Export Finance (UKEF) could [guarantee the bank]({refs['buyer']}). Even a guarantee of the entire loan would leave the borrower responsible for every payment. With the Iraqi loan, borrowing would cover **{debt/f['installed']:.1%} of installed cost** or {debt/f['total']:.1%} of all cash needed through opening.

### Which purchases count?

We estimated the exported parts of seven budgets. The [fractions](funding.toml) are provisional. The remaining {money(f['local'])} includes the viaducts, earthworks, stations, site labour, local assembly and other costs outside this request. UKEF has yet to assess the package.

| Phase 1 budget | Whole item ($m) | Share proposed for export | Included ($m) |
|---|---:|---:|---:|
{purchase_rows}
| Additional cost of UK sourcing | | | {enquiry['uplift']:,.2f} |
| **Export contract** | | | **{f['contract']:,.2f}** |

Figures are rounded after adding {P['uk_uplift']:.0%} to the UK share of the selected purchases. This is separate from the lender’s guarantee premium. Under the [usual content policy]({refs['origin']}), target **{P['uk_share']:.0%} UK value** in the resulting contract, or {money(f['uk'])}. The rest, {money(f['contract']-f['uk'])}, assumes eligible supply from other countries. Verify each [purchasing lot](origin.toml). Separate direct Iraqi purchases before applying the export percentage.

### Could the UK support more?

Ask UKEF to review related contracts for machinery, systems integration and training. Seek a separate ruling on Iraqi goods and services needed to deliver the contract. The [Category II ceiling]({refs['local_costs']}) for local costs is {enquiry['local_cap']:.0%} of export value, up to **{money(enquiry['local_limit'])}** here. The calculation assumes no such support. Confirm scope, [Iraq cover]({refs['country']}), security, exchange risk, environmental review and terms in writing. Recalculate both loans together so no purchase is financed twice.

### Could fares repay a loan for {share:.0%} of the entire railway?

Suppose one loan replaced both lenders, holding construction prices and the timetable fixed. Borrowing {share:.0%} of {money(f['installed'])} would mean **{money(enquiry['principal'])}** of debt. At {raises.RATE:.1%} for {f['export_term']} years with equal principal every six months, the first repayment year would cost **{money(enquiry['service'])}**. To meet the {raises.MIN_COVER:.2f} times coverage requirement, the railway would need {money(enquiry['required'])} after running costs and renewal savings.

| First repayment year | Cash available | Shortfall before any safety margin | Cash per $1 due |
|---|---:|---:|---:|
| Expected fares | {money(enquiry['available'])} | {money(enquiry['service']-enquiry['available'])} | ${enquiry['available']/enquiry['service']:.2f} |
| Fewer passengers and less sun | {money(enquiry['downside'])} | {money(enquiry['service']-enquiry['downside'])} | ${enquiry['downside']/enquiry['service']:.2f} |

Ask lenders about longer terms and repayments that start lower as patronage grows. The [OECD rules, Annex I]({refs['arrangement']}) allow consideration of up to {raises.T['extended_term']} years for qualifying zero-emission vehicles and essential infrastructure. The proposal keeps {f['export_term']} years until lenders confirm eligibility, rates and payment dates.

## Could the EBRD participate?

The European Bank for Reconstruction and Development [operates in Iraq](https://www.ebrd.com/home/what-we-do/where-we-invest/iraq.html). Ask whether it would [lend alongside the Iraqi banks](https://www.ebrd.com/home/what-we-do/products-and-services/ebrd-project-financing/loans.html). A commitment could replace part of the proposed loan. Recalculate the debt payments on written terms. There is no EBRD commitment, subsidy or rate reduction in the figures.

## What if the timetable slips?

Slower installation could push the funding need to **{money(slow["funding_m"])}** and lower annual cover in the joint downside to {slow["annual_downside_cover"]:.3f} times. That misses the lending condition. Obtain revised offers and check the equity gap before proceeding.

If installation and approval both take longer, costs escalate and demand and solar output fall together, the [cash calculation](Baghdad-stages/finance-tests.csv) needs {money(late["funding_m"])}. It assumes lenders agree to {money(late["buyer_m"])} of export credit, including the extra design allowance, and {money(late["local_m"])} of local lending. Neither increase nor rescheduling is automatic. Confirm the cost of handback as fewer operating years can push a planned renewal beyond expiry.

- **Before signing**, rephasing all subscriptions could yield {late["irr"]:.2%} on {money(late["equity_m"])} of equity.
- **After the first two payments**, investors have already contributed {money(yrs[0]["equity"]+yrs[1]["equity"])}. Apply unspent cash to later bills without earning interest. With the same eventual equity and dividends, the return falls to {late["after_two_calls_irr"]:.2%}. At a {raises.HURDLE:.0%} target, the investment has a net present value of {money(late["after_two_calls_npv_m"])}.

Require new shareholder approval for cost increases and changes to the payment schedule. Agree limits on further calls, a contingency facility and the right to pause before awarding each major contract.

## What could investors earn?

All shareholders would fund the calls pro rata. The projected annual internal rate of return is **{t['irr']:.2%}** on equity paid at the start of each construction year, before tax and in nominal US dollars. The first dividend could be {money(yrs[4]['paid_out'])} across all investors in year five. That includes {money(yrs[4]['cfads']-yrs[4]['service'])} left after payments to lenders in year five and {money(yrs[3]['cfads'])} retained from the first three months of fares in year four. Cumulative dividends could recover the investment in year {owner['payback_year']:.0f}. The model begins at financial close. Money advanced earlier is at risk for longer.

The business plan assumes {num(t['daily'])} paid trips per day at maturity and {price(t['ticket'])} collected per trip. Fares and operating costs both rise {t['fares']:.0%} a year after opening. This can make fixed debt payments easier to cover. It does not automatically reduce the share of receipts spent on operations. Verify demand, fare increases, construction prices, currency and taxes. [See what happens if fewer people travel](Iraqi-Railway-Company/Investor-brief.pdf#page=27) before relying on any return.

## Could a founder sell some or all of their shares?

**Prepare for a possible Iraq Stock Exchange listing once the first lines carry paying passengers.** Investors could keep their shares, sell part and retain a claim on future dividends, or sell their entire stake over time. Admission, timing, price and sufficient buyer demand remain uncertain. The base return includes only payments to and from the company. No sale proceeds support loan repayments or construction.

**During the first 90 days** ask Iraqi counsel to check the joint-stock company structure, voting arrangements, founder holding periods, permitted transfers and any continuing capital commitments. Negotiate ownership changes, required consents and service continuity with the authority and lenders. Identify pledged shares and guarantee releases. Share transfers should leave the concession, land and obligations with the licensed company.

**After fares begin** publish audited accounts and reconciled results for riders, collections, operating costs, reserves and debt service. Check the [Iraqi Securities Commission’s regular-market Rule 6]({rules['rules']}) dated 13 September 2026, especially articles 1–9 and 14–19. These include at least 100 shareholders, equity at least equal to paid-in capital, and distributable profit from actual operations in the two preceding financial years. The [listing process]({rules['regulator']}) also requires exchange and regulatory review. Confirm the rules then in force and any requirements for a company that changes legal form. Cash available for dividends in this projection cannot establish accounting profit or eligibility.

**What price would meet the founder’s objectives?** For a {sale['initial_stake']:.0%} stake, planned contributions total ${sale['paid_m']:.2f}m. Suppose the investor has received ${sale['dividends_m']:.2f}m in cumulative dividends just after year {sale['year']} ends. This date illustrates the maths. The figures below are net proceeds required by the seller after sale costs and before tax, in nominal dollars.

| Choice | Company sold | Company retained | Recover cash paid on shares sold | Earn {sale['hurdle']:.0%} a year on shares sold |
|---|---:|---:|---:|---:|
{targets}

For the capital recovery column subtract the dividends from contributions on the sold shares. For the return target add each start-of-year contribution to the balance, apply {sale['hurdle']:.0%} for the year and deduct the year-end dividend. Multiply the final balance by the fraction of the holding sold. Use unrounded payments. Future dividends on those shares belong to the buyer. Enter your ownership percentage in **Summary C17** in the [capital workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx). See **Returns** rows 79–94 for your sale targets in dollars. The published 1% example is under `founding.share_sale` in [the calculation](Baghdad-stages/plan.json). The example sets no valuation or admission date.

**Before selling** obtain an independent valuation, estimate tax, fees and currency exposure, and ask a licensed broker how many shares the market could absorb. Stage any sale around actual demand, disclosure and consent requirements. If trading is thin, allow for a longer hold and possible loss. A buyer pays the selling shareholder. Issuing new shares for expansion is a separate decision that could dilute existing holders.
""")


def field_guide(root, first, entries):
    pair = first["candidate"]["Together"]
    scope = first["scope"]
    terms = ASSUMPTIONS["terms"]
    field = next(start for _, k, start, _ in entries if k == "chapter23")
    (root / "First-lines/README.md").write_text(f"""# Eastern Baghdad fieldwork

The two short sections on this map are **survey sites within M09 and T03**. They cannot open as independent railways. Neither sample provides land and access for a depot at its city-centre endpoints. The [Phase 1 proposal](../Baghdad-stages/README.md) funds those lines in full and adds T01 and T02. The survey boundaries are measurement points. Local stop numbers start at 1. Use [the transfer diagram](../Iraqi-Railway-Company/Investment-plan.pdf#page={field+1}) to match them to the complete routes.

![Survey stops on M09 and T03](network.svg)

## Why measure here?

M09 reached the most residents within walking distance ({scope["selection"]["short_walk_m"]} m) among {num(first['eligible'])} qualifying sections. The search tested {num(first['windows'])} sections in 18 cities. The two sample sections together reach {num(pair['access']['short_walk'])} residents within {scope["selection"]["short_walk_m"]} m after removing overlap. A resident near a stop may travel in another direction or prefer a bus.

1. Walk [the proposed stops](stations.csv) with residents. Check access for wheelchair users, crossings, entrances, utilities and suitable places for minibuses.
2. Count origins, destinations, transfers and fares by direction and hour. Keep one trip identifier through a change of train. Test weekends, school days and religious events separately.
3. Check the rest of both routes plus T01 and T02 before estimating revenue. Compare bus priority, taxis and private cars using total cost and door-to-door time.

[Field guide and stop lists, page {field}](../Iraqi-Railway-Company/Investment-plan.pdf#page={field}) · [Section shortlist](shortlist.csv) · [All sections](windows.csv) · [Transfer pairs](pairs.csv) · [GIS](network.geojson)

## Earlier engineering tests

The [short route study](summary.json), [service sensitivities](scenarios.csv), [equipment](buy-list.csv), [charging](charging.csv) and [hourly power](hourly-power.csv) use different track lengths and timetables. Use these for component enquiries. Never add their costs or passengers to Phase 1.

A separate workshop in this earlier study would have to cover ${scope['workshop']['fixed_m_per_year']:.1f}m a year in fixed costs. At ${scope['workshop']['contribution_m_per_car']*1e6:,.0f} per accepted car, it needs {first["workshop_break_even_cars"]} cars a year to break even after any agreed service margins. Confirmed orders total {scope['workshop']['confirmed_cars']}. The [Phase 1 factory](../Baghdad-stages/PRODUCTION.md) has its own production quantities and budget.

The original [route selection](../opening.toml) gave ordinary demand {scope["review"]["Regular demand"]}% of the score. It used {scope["service"]["places"]} places per train and compared a distance charge of ${scope["service"]["offer_rate"]:.2f} per km with a flat fare. One comparison paired the distance fare and {scope["finance"]["lower_debt_share"]:.0%} works borrowing.

The [earlier financing assumptions](../funding.toml) ask how much support a short section might need. The split of {terms["bank_downpayment_share"]:.0%} Iraqi bank and {(1-P["loan_share"]-terms["bank_downpayment_share"]):.0%} equity applies only to the export contract. The equity for the works is {terms["minimum_works_equity"]:.0%} at minimum before fees, reserves and cash shortfalls. The {terms["extended_term"]}-year case and a ${terms["test_ticket"]:.2f} average paid fare are [sensitivities](../data/financing.csv). Use [the current four-line calculation](../FUNDING.md) for shareholders.
""")


def records(folder, entries):
    mob = P["mobility"]
    c = P["commercial"]
    uk = tomllib.loads(ORIGIN.read_text())["UK"]
    (folder / "README.md").write_text(f"""# Iraq study data

For the **four-line Baghdad investment**, use the [Phase 1 ledger and delivery plan](../Baghdad-stages/README.md). The files here describe independent networks, feeder tests and cost comparisons. Identify the network and service before using a figure.

| Question | Evidence |
|---|---|
| What is the route? | [Maps and book chapters](../Iraqi-Railway-Company/README.md#individual-proposals), [lengths by structure](guideway.csv), [methods](../METROPOLITAN.md) |
| Can the trains carry the demand? | [Demand](demand.csv), [service by line](service.csv), [staffing](staffing.csv) |
| Can neighbourhoods reach stations? | [Minibus analysis](FEEDERS.md), [offline city maps](Iraq_Feeder_Planner.html), [street checks](stations.csv) |
| How does speed change construction? | [Interactive bend study](Speed-and-cost.html), [operating tests](speed-tests.csv), [curve limits](turn-limits.csv), [girder orders](deck-orders.csv) |
| What would the company buy? | [Cost basis](../COSTS.md), [equipment](equipment.csv), [origin targets](origin-budget.csv), [battery tests](../BATTERY.md) |
| Where could it trade? | [Land rights](land-concession.csv), [candidate commercial sites](commercial-sites.csv) |
| Could a complete network pay? | [Independent accounts](independent.csv), [annual flows](annual.csv), [investment](investor-capital.csv), [shareholder cash](investor-cash.csv) |
| What is the loan risk? | [Financing](financing.csv), [loan payments](loan-cash.csv), [thresholds](funding-thresholds.csv), [sensitivity tests](scenarios.csv) |

## How to read a full-network account

These 19 cases use separate concessions. Select one network and the `independent` case. Keep the same physical design and time period when comparing sensitivities. The [full assumptions](accounts.json) and [source data](../plan.toml) identify the inputs.

### Complete networks

- **Travel.** Allow {mob['journeys']} journeys per resident per day. Check destinations within {mob['destination_radius_m']} metres of walking. Model up to {mob['max_tph']} trains per hour per direction. Check capacity at {mob['upside']} times demand. Count paid journeys once through transfers. The 2.5 million daily trips for the full Baghdad network include suburban and feeder passengers.
- **Distance and fares.** Cap long journeys at {mob["long_boarding_km"]} km within the same fraction of line length as local trips. The first distance charge adds ${c["km_prices"][0]} per km. Other city rates appear in [the individual accounts](independent.csv).
- **Income.** Check {c["block_m"]} m blocks under elevated structures. Leave at least {c["site_clearance_m"]} m each side of local obstacles and more around junctions, stations and water. The operator uses {P["retail"]["own_share"]} of each developed block. Compare net earnings with matched leases. Allow {P["automation"]["cover_hours"]} hours per full-time employee per year.
- **Funding.** These networks assume a debt share of {c["debt_share"]:.0%} of installed works, with a second loan over {raises.TERM} operating years. Compare full repayments and any public support on the last page of each [proposal](../Iraqi-Railway-Company/Investment-plan.pdf#page=31). From opening apply {P["inflation"]:.0%} per year to fares and operating costs. The matched frozen fares comparison keeps only prices paid by riders flat.
- **Purchasing.** The [origin exercise](../origin.toml) sets a UK target of {P["uk_share"]:.0%} of each proposed export package. This includes {uk["Test fixtures, calibration and diagnostic tools"]} percentage point for test fixtures, calibration and diagnostics. Suppliers must document the origin of each lot. The [earlier financing record](pilot-financing.json) retains separate terms.

### How to read the comparisons

The matched prior bid holds geometry fixed. Its Baghdad assumptions were {P["baghdad"]["peak"]} passengers per hour per direction and {P["baghdad"]["trip_fraction"]} of a line per boarding. Central Euphrates used {P["mid_euphrates"]["shoulder"]} of peak traffic between rush hours. Another comparison combines 10% fewer journeys with reducing debt to {c["resilience_debt_share"]:.0%} of installed works. This needs more equity. The [short sections](../First-lines/README.md) provide survey locations and have no independent depot access.

## Rebuild or share

Use the commands in the [engineering method](../METROPOLITAN.md). `python3 -m cities.Iraq.publish --check` rebuilds the published files and checks the [source and output record](manifest.json). The book has {entries[-1][-1]} pages. Generate city chapters and the GIS package only when needed with `python3 -m cities.Iraq.publish --extract all` and `python3 -m cities.Iraq.publish --feeder-kit`. Files go under `build/iraq-extracts/`.

The [previous publication]({HISTORY}) preserves the original [partner comparison and earlier workbooks]({HISTORY}/Iraqi-Railway-Company), [short-route reports]({HISTORY}/First-lines), [component drawings and supplier checks]({HISTORY}/Baghdad-stages), [reserve review]({HISTORY}/Reserves) and [feeder pack]({HISTORY}/Feeders). Those prices and schedules describe their original cases.
""")
