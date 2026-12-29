"""Public readers linked to the same first-service and concession accounts."""

import csv
from .book import money, price, num
from .finance import P
from .capital import SEED, REQUEST
from .starter import trial, case_for, percent, capture_warning
from .first_cash import OPEN
from .construction import FX
from .survey import REGION

HISTORY = "https://github.com/modernecotech/OpenSourceRail/tree/c9e80b5e81ae2657983b4d2326e8a9e16a591c0d/cities/Iraq"


def opening_terms(data, key):
    from .reserve_system import PREFERRED
    from .reserve_cases import EARLY

    (row,) = [
        x
        for x in data["review"]["tables"]["opening-fares"]
        if x["network"] == key
        and x["configuration"] == PREFERRED
        and x["headway"] == EARLY
        and x["rail_fare"] == 2.0
    ]
    return dict(
        row,
        installed=row["installed_m"],
        through_opening=row["through_opening_m"],
        paid=row["paid_total"],
    )


def opening(path, data):
    current = opening_terms(data, "First")
    joint = opening_terms(data, "Together")
    x = data["candidate"]
    m = x["First"]
    p = x["Together"]
    a = m["field"]
    b = p["field"]
    t = case_for(data, "First")
    z = case_for(data)
    funding = data["funding"]
    both = funding["Together"]
    weak = both["five per cent at 2.00"]
    quiet = both["five per cent at 2.00 75%"]
    stress = case_for(data, suffix="three quarters")
    energy = p["power"]
    production = p["factory"]
    context = OPEN["benefits"]
    monthly = 44 * FX * t["ticket"]
    rows = "\n".join(
        f"| {r['city']} · {r['lines']} | {r['km']:.2f} | {r['sites']} | {num(x[k]['access']['short_walk'])} | {num(x[k]['field']['paid'])} | {num(r['cap_8'])} | {r['trains']} | {money(r['installed'])} |"
        for k in ("First", "Crossing", "Together", "T01", "T02", "Basra", "Hillah")
        for r in [x[k]["cost"]]
    )
    terms = "\n".join(
        f"| {title} | {money(v['installed'])} | {money(v['eligible_loan'])} | {money(v['bank'])} | {money(v['through_opening'])} | {num(v['minimum'])} | {v['cover']:.2f}× | {percent(v['irr'])} |"
        for title, v in [
            ("M09", t),
            ("M09 + T03", z),
            ("Both, 15% works equity", both["fifteen per cent at 2.00"]),
            ("Both, 5% works equity", weak),
        ]
    )
    (path / "README.md").write_text(f"""# Two possible first lines in eastern Baghdad

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Field guide](Field-book.pdf) · [Equipment and finance](Procurement-and-finance.pdf) · [Full Baghdad proposal](../Iraqi-Railway-Company/Proposals/Baghdad.pdf) · [Other concessions](../README.md)

**Survey both corridors now. Seek a price for opening them together and a separate price for M09 alone.** The two lines could serve {num(p['access']['short_walk'])} residents within an 800 m walk. M09 offers a smaller opening if either traffic or capital is limited. Request a non-binding survey mandate and up to $150,000 for governance within a {money(SEED)} founding limit. No works, land grant, tariff or credit is approved.

![The two proposed lines and their shared station in eastern Baghdad](network.svg)

M09 would run from the Hayy Sabah Nisan and Al-Baladiyat area towards Ur, near Sadr City. Walk both sides of the proposed line with residents. Keep room at M09 stop 4 for a paid-area transfer to T03 stop 5. Check the building at that site, two more at the western end of T03, and the eastern canal approaches. The indicated endpoints can move. A protected transfer is a planning request, with detailed costs outstanding.

[See the larger investment option](../Baghdad-stages/README.md). The 152.9 km first stage includes both short sections. The shorter openings below are alternatives if funding or route evidence is limited.

## Current four-minute openings

| Service | Installed cost | Cash to completion | Equity | Paid/day | Minimum/day | Cover | Equity IRR |
|---|---:|---:|---:|---:|---:|---:|---:|
| M09 | {money(current["installed"])} | {money(current["all_in_m"])} | {money(current["through_opening"])} | {num(current['paid'])} | {num(current['minimum'])} | {current['cover']:.3f}× | {current['irr']:.2%} |
| Both lines | {money(joint["installed"])} | {money(joint["all_in_m"])} | {money(joint["through_opening"])} | {num(joint['paid'])} | {num(joint['minimum'])} | {joint['cover']:.3f}× | {joint['irr']:.2%} |

These trials use the smaller opening demand, return [feeder routes](../Feeders/README.md), premium wages and [equipment reserves](../Reserves/README.md). Both lines together fall below the {P["coverage"]:.2f}× cover target at $2 per fare. Check [other fares](../Reserves/opening-fares.csv) and the investment section of [the summary](summary.json) before deciding. The field guide and procurement packet retain earlier engineering controls for surveys.

## Earlier comparison for survey design

The remainder tests the original high-frequency, high-demand assumptions. Use the four-minute table above for the current investment comparison.

### What to compare

We examined **{num(data['windows'])} sections across 18 cities**, each 8 to 12 km long with 6 to 12 stops. {num(data['eligible'])} serve at least four mapped destination categories within a 1.3 km walk. Rank them by residents within 800 m over the street network, then nearby destinations, then shorter length. This identifies where to count, without claiming to know where those people go.

Compare {data['comparisons']} further sections with one shared interior stop on M09. T03 adds {num(p['access']['short_walk']-m['access']['short_walk'])} people within 800 m, after removing overlap. The runner-up reaches only {num(p['access']['short_walk']-data['next_pair'])} fewer. Keep both in the land survey. T01 and T02 are the strongest short sections of longer Baghdad services. Hillah remains a comparator and part of the [Central Euphrates plan](../Mid-Euphrates/README.md).

| Two-minute peak test | km | Sites | People at 800 m | Paid trips/day | Capacity/day | Trains | Installed works |
|---|---:|---:|---:|---:|---:|---:|---:|
{rows}

Each alternative carries its own depot, control centre, production tooling and fleet. The pair shares facilities, counts its interchange once and includes {p['cost']['active']} active trains and {p['cost']['trains']-p['cost']['active']} in reserve. These opening sections have a different service and catchment from the complete city bids.

## What would it cost to make here?

**Both lines cover {p['cost']['km']:.2f} km, all elevated.** The installed works cost {money(z['installed'])} or {price(p['cost']['usd_m_per_km'])}m per route km. Include the high-frequency service, civil works, manufacturing, testing and contingency. Renewals are in the operating accounts. [Review installed costs](costs.csv) and [obtain unit prices](buy-list.csv).

- Assemble {production['cars']} cars in Iraq. Start with cut steel parts, purchased running gear, Chinese electric bus drive and cooling estimates and industrial embedded boards. Include converters, brakes, protection, wiring, integration and proof tests. No supplier has certified these parts for rail.
- Six 400 kWh packs power each train. Charge at selected stops through isolated contacts. Omit pantographs, overhead wires and a continuous traction rail. Demonstrate disconnection before movement, emergency stopping, battery life and heat rejection. [Review the charging duty](charging.csv).
- Test {energy['pv_mwp']:.1f} MWp of solar, {energy['stationary_mwh']:.1f} MWh of stationary storage and grid backup. The hourly calculation supplies {energy['solar_fraction']:.1%} of use from solar. Seek {energy['area_m2']/10000:.1f} ha of suitable roof or other land alongside the [depot, yard and workshop sites](land.csv). Check simultaneous charging peaks separately. [View a typical day](hourly-power.csv).
- Opening shops, letting space and selling advertising could add {money(trial(m,'shops')['net_other'])} annually on M09 after operating costs. Test sales and commercial rights before counting that money in a loan application.

## How many people would have to ride?

Give full weight to residents within 800 m on foot and half weight out to {data['walk_m']} m. Test 2.4 journeys a day and 15% choosing and paying for rail at $1 entry, $0.20 per interval and $0.20 per km. Test 40% of each line and its intervals per boarding. Split the overlap evenly. Allow 12% changing trains on the pair, paying one entry. A distance charge of {price(OPEN['service']['offer_rate'])} per km raises the mean fares to {price(a['ticket'])} and {price(b['ticket'])}. Reduce sales with an elasticity of −0.4. Exclude induced trips, visitor demand and population growth.

**Test $2 net per paid journey** after passes and discounts. Keep the lower passenger count from the higher fares. A commuter making 44 journeys would pay {price(44*t['ticket'])}, about IQD {num(monthly)} at the [reference exchange rate](https://cbi.iq/news/view/3355), or {monthly/context['spending_household_month_iqd']:.1%} of [mean national household spending]({context['source']}). Compare current local incomes, feeder costs, taxi fares, parking and travel times in the field.

Allow 700 places per train, 85% usable capacity, 99% availability, 95% collection and an 8% busiest directional hour. Concentrating 10% in that hour would cut daily limits to **{num(a['cap_10'])} and {num(b['cap_10'])}**, below both forecasts. The [turnback check](../COSTS.md#what-a-speed-change-does-on-the-proposed-routes) finds insufficient clearance time at a simple two-berth terminal with all recovery there. Resolve that conflict before relying on the 120-second timetable, 180-second turns or the projected receipts. Cost 30, 20 and 10 departures per hour for four, eight and six hours daily over 365 days. Sell 350 equivalent full days at maturity.

## Who pays and who takes the risk?

| $2 test | Installed | Export loan | Iraqi bank | Cash by opening | Paid/day needed | Debt cover | Equity IRR |
|---|---:|---:|---:|---:|---:|---:|---:|
{terms}

The first two rows limit shareholder cash to $200m. Test the same works and fare with a different share of borrowing in the last two rows. With **25% fewer journeys**, the $200m plan for the pair would have {num(stress['paid'])} daily sales and {stress['cover']:.2f}× cover. [Check the passenger thresholds](../Iraqi-Railway-Company/funding-thresholds.csv) and [the cost and speed tests](../COSTS.md).

**Check a smaller market.** {capture_warning(data)} See the [passenger and financing tests](../Iraqi-Railway-Company/financing.csv).

The proposed split of 85% buyer loan, 10% Iraqi bank and 5% equity applies to the {money(z['export'])} export contract. Confirm that the buyer can borrow part of its down payment. Another {money(z['outside'])} of work needs funding. For equity to cover just 5% of **all works**, investors would contribute {money(weak['equity_works'])} to construction and the Iraqi bank would need to lend {money(weak['bank'])}. Only {money(weak['iraqi_down'])} of that would go towards the 15% down payment. Total shareholder calls through opening would be {money(weak['through_opening'])}. With 25% fewer riders the debt cover would be {quiet['cover']:.2f}×. Require written terms from both banks.

Under the $200m plan for both lines, shareholders pay the full 15% deposit and contribute to local works. They fund {money(z['equity_works'])} of works, {money(z['construction_interest'])} of interest during construction, {money(z['fees'])} of lender fees, premium and undrawn charges, {money(z['debt_reserve']+z['working'])} of reserves and working cash, plus formation. This includes {money(z['signing_equity'])} at signing. The 35-year investment includes four years of construction. Repay both lenders from opening. Measure nominal pre-tax equity returns on every cash call. Exclude operating grants, retail and land resale. [Check the financing rules](../FUNDING.md), [loan tests](../Iraqi-Railway-Company/financing.csv) and [annual cash flows](../Iraqi-Railway-Company/loan-cash.csv).

## First 90 days

| When | Accountable team | Evidence for the next decision |
|---|---|---|
| Days 1–15 | Lead investor or consortium | Capital and ownership checks, written remit, spending cap, conflicts register |
| Days 16–30 | City, transport and land teams | Walk both options, compare sites and grant survey access |
| Days 31–55 | Independent research team | Directional counts, trip diaries, accessible journeys, fares, demand uncertainty |
| Days 31–65 | Engineers and finance team | Matched lifetime bids, production training, written lending terms, land and utility risks |
| Days 66–80 | Independent reviewer | Compare better buses, bus lanes and rail under both public delivery and concession, including the public cost of land and guarantees |
| Days 81–90 | Board and authority | Publish reasons to fund feasibility, revise the scope or stop |

Score verified evidence from zero to five using ordinary demand 30%, travel time and access 20%, sites 20%, operations and finance 15%, integration 10% and institutional readiness 5%. Missing evidence leaves the result open. Never override unresolved safety, accessibility, tenure or funding issues with a score. After opening, monitor at least two years of ordinary traffic, costs, disruptions and affordability before deciding to extend.

## Evidence for review

[All route windows](windows.csv) · [City shortlist](shortlist.csv) · [Connecting sections](pairs.csv) · [Geographic data](network.geojson) · [Station register](stations.csv) · [Street and building checks](site-checks.csv) · [Site requirements](land.csv) · [Financial tests](scenarios.csv) · [Annual accounts](annual.csv) · [Full assumptions](summary.json) · [Calculation method](../METROPOLITAN.md) · [Historic comparisons]({HISTORY})

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). Locations and counts are for assessment only.
""")


def company(folder, first, stages):
    review = stages["review"]
    plan = review["both"]["terms"]
    initial, expansion = review["both"]["facilities"]
    primary = review["alone"]["terms"]
    baghdad = stages["feeders"][1]["baghdad"]
    lead = review["cases"]["Order1"][review["preference"]]

    def read(name):
        with (folder / name).open() as f:
            return list(csv.DictReader(f))

    bids = read("independent.csv")
    u = {r["network"]: r for r in bids}

    def cash(row, k):
        return f"{float(row[k]):,.1f}"

    def pct(row, k):
        return f"{float(row[k]):.2%}" if row[k] else "—"

    def entry(row):
        n = row["network"]
        i = bids.index(row)
        fee = float(row["annual_service_fee_usd_m"])
        status = f"Hold · {fee:,.0f}" if fee else f"{float(row['km_rate']):.2f}/km"
        return f"| [{n}](Proposals/{n}.pdf) | {30+15*i}–{44+15*i} | {price(float(row['mean_fare']))} | {num(float(row['paid_daily']))} | {cash(row,'installed_usd_m')} | {cash(row,'total_equity_calls')} | {cash(row,'annual_commercial_usd_m')} | {float(row['unsupported_dscr']):.2f}× | {pct(row,'unsupported_irr')} | {status} |"

    table = "\n".join(map(entry, bids))
    base = opening_terms(first, "First")
    pair = opening_terms(first, "Together")
    pending = [n for n in u if not first["funding"][n]["prompt repayment"]["screen"]]
    payment_result = (
        "Hold " + ", ".join(pending) + " for redesign."
        if pending
        else "Each passes at the selected bid price with a separately sized equity contribution. Each still needs lender approval."
    )
    paid = sum(not float(x["annual_service_fee_usd_m"]) for x in bids)
    b = u["Baghdad"]
    r = u[REGION]
    staff = {
        x["scenario"]: x for x in read("staffing.csv") if x["network"] == "Baghdad"
    }
    (folder / "README.md").write_text(f"""# Iraqi Railway Company

**[Investor brief, 30 pages](Investor-brief.pdf)** · [Investment plan, 383 pages](Investment-plan.pdf) · [First lines in eastern Baghdad](../First-lines/README.md) · [National comparison](../../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md)

[Explore the speed and cost diagram](Speed-and-cost.html) or [read the cost account](../COSTS.md). The diagram runs offline in a browser and shows when a lower speed changes the civil works.

## What we invite investors to do

Form an Iraqi urban railway business with one qualified lead investor or a consortium. Use common engineering, procurement and training across governorates. Give each concession its own assets, borrower, regulator interface and accounts. Start with a limited written mandate, a conflicts register and independent review. Separate shareholders’ rights from orders to supply equipment.

**[Raise capital in two stages](../Baghdad-stages/README.md).** Invite {money(initial['anchor'])} from a founder to start {initial['km']:.1f} km and {money(expansion['anchor'])} from a second investor a year later to add {expansion['km']:.1f} km. Secure {money(initial['partner'])} and {money(expansion['partner'])} of additional equity commitments at the respective closings. The orders cost {money(initial['total'])} and {money(expansion['total'])} including interest, fees and reserves at fixed 2026 prices. The first investor could earn {plan['lead_irr']:.2%} annually at equal share prices. The {plan['irr']:.2%} return for all shareholders uses their actual calls. Both are nominal, pre-tax and subject to field studies, binding supply prices and two credit decisions.

[Capital calls and loan draws by quarter](../Baghdad-stages/quarterly.csv) · [Annual cash](../Baghdad-stages/annual.csv) · [Ownership and dilution](../Baghdad-stages/subscriptions.csv) · [Extension choices](../Reserves/finance-tests.csv)

[Read the illustrated delivery and cost guide](../Baghdad-stages/Delivery-and-costs.pdf) · [Inspect labour and machinery](../Reserves/README.md) · [Review feeder routes](../Feeders/OpenSourceRail_Iraq_Feeder_Review.pdf)

**Open routes in parallel with construction elsewhere.** Plan to release M09 at month 39, T03 at 42 and M15 at 48 if each passes its own trials. The first order allows ${initial['installed']/initial['km']:.2f}m/km installed and ${initial['total']/initial['km']:.2f}m/km through completion. Secure {money(review['alone']['annual'][0]['equity'])} equity in year one. Stage 1 tests {primary['irr']:.2%} equity IRR and {primary['coverage']:.3f}× cover. Both orders exceed their $2bn funding targets. The second covers {expansion['incremental_cover']:.2f}× of its own payments and relies on Stage 1.

**Keep experienced people and production space.** Offer twice the Baghdad trade rate, plus retention and shift pay. Include assembly, civil and mechanical installation and delivery. Provide {lead['assembly_bays']} assembly bays, {num(lead['works_m2'])} m² inside the factory and {lead['factory_mva']:.0f} MVA of power. Test capacity for {lead['series_capacity']} sets against {lead['fleet']} ordered. Provide {lead['pv_mwp']:.1f} MWp and {lead['stationary_mwh']:.1f} MWh. Check cooling, backup power and ground conditions before ordering.

**Price a shorter opening as a fallback.** A 22.45 km railway would connect M09 and T03 near Sadr City. With a $2 net fare and {num(pair['paid'])} paid journeys daily, {money(pair['through_opening'])} of shareholder capital could earn {pair['irr']:.2%} a year before tax. At four-minute intervals the installed railway costs {money(pair['installed'])} before finance. Cover of {pair['cover']:.3f}× misses the target. Rework the funding before proceeding. Test M09 alone as a smaller first phase. With {money(base['through_opening'])} of shareholder cash it requires {num(base['minimum'])} paid trips per day and could earn {base['irr']:.2%} at {num(base['paid'])}.

Use the [field guide](../First-lines/Field-book.pdf) for counts, transfers, bus comparisons, affordability and the 90-day decision. [Request prices and finance](../First-lines/Procurement-and-finance.pdf) for the same service with Iraqi assembly, bus components, protected embedded controls, battery trains and mostly solar electricity. Test the equipment before committing to the factory.

Release no more than $150,000 initially, within a proposed **{money(SEED)} founding budget**. Set conditions for the balance. The founding money could be lost. Seek feasibility funding only after the land, fares, capacity, local authority and demand checks. No award, financing, technical certification or operating permit is assumed.

## Individual proposals

Each PDF covers one complete 35-year opportunity, including construction. The page range locates the same chapter in the reference book. [Central Euphrates](../Mid-Euphrates/README.md) replaces the separate Karbala, Hillah and Najaf bids if selected. The full Baghdad plan would include the first line. Do not add overlapping costs, people or revenue.

All financial amounts below except fares are USD millions. **Cover and IRR exclude public operating payments.** The investor cash column includes all calls in the proposed bid, including any support shown. The commercial column is annual income after trading costs at full traffic and opening prices. A dash means there is no reportable positive, single-crossing return.

| Proposal | Pages | Fare | Paid/day | Build | Investor cash | Commercial | Cover | Equity IRR | Distance fare or payment needed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
{table}

**{paid} proposals** meet this financial test without an operating grant. Use the [same local production basis](../COSTS.md) for every city. Set the service and quantities before testing fares. The last column gives the charge per km in dollars or an annual service payment where needed. [Review each independent account](independent.csv).

Pay formation, the buyer deposit, lender fees and the premium at signing. Credit the deposit against later construction invoices. The full-network figures in the table assume deferred bank payments. [Test payment from opening](financing.csv) with interest paid during construction and 10% fewer rides. Vary shareholder cash and debt, keeping the service and prices. {payment_result} Review the last page of each PDF and the [annual loan accounts](loan-cash.csv).

## How daily journeys size the railway

The [service schedule](service.csv) and [demand comparisons](demand.csv) test complete networks. Their populations and shares are separate from the first-line walking study.

1. Treat 2026 city populations as proxies. Project 2% yearly growth to opening and 2.4 journeys per resident per day. Test 80% access, with a 20% adjustment for the fraction of mapped destinations outside 1300 metres on foot. Use the same geographic population once. For Central Euphrates use the three city populations as one market. Do not add village populations twice.
2. Use {num(baghdad["paid"])} paid journeys as a working midpoint in Baghdad including suburban riders. Test rail shares of 30% in Central Euphrates and 21% in other cities, with 5% additional travel, a 3% visitor allowance or 10% in Central Euphrates, then fare response and 95% collection. These are deliberately optimistic hypotheses. Walking-only demand reduces debt cover to {float(b['walking_only_dscr']):.2f}× in Baghdad and {float(r['walking_only_dscr']):.2f}× in Central Euphrates. Verify feeder services, ordinary trips and repeat purchases.
3. Allocate by the square root of calls times distance, with 20% of the weighting for mapped destinations when available. Test shorter boardings up to 35% of a line and 8.5 km. On through services allow 5% of boardings a longer trip up to 25 km within the same fraction. One linked journey attracts one entry charge. The first distance trial adds $0.05 per km to $1 plus $0.20 per stop. Also test $0.10, $0.15 and $0.20 per km. A fare elasticity of −0.4 reduces demand.
4. Size both directions separately. Model morning and evening commute peaks, daytime ring traffic and quieter hours. Preserve the six-minute service floor and a limit of 30 trains per hour per direction. Recheck capacity at 1.2 times demand. [Follow all {num(baghdad["runs"])} Baghdad runs](../Feeders/baghdad-runs.csv). The [feeder study](../Feeders/README.md) tests $100 per station per day. Count bus riders once. The 15% walk and suburban feeder test still leaves {num(baghdad["gap_paid"])} daily fares to justify.
5. The **matched prior bid** compares a utilisation assumption on the same revised geometry. The Baghdad control tests 5800 passengers per peak hour and direction and 0.2 of a line per boarding. Central Euphrates uses 0.65 of peak during intermediate hours. These controls differ from both the current demand case and the [earlier published routes]({HISTORY}).

Baghdad would require {b['fleet']} trains for {num(float(b['paid_daily']))} paid journeys a day. Central Euphrates would require {r['fleet']} for {num(float(r['paid_daily']))}. The estimated nominal equity returns are {pct(b,'unsupported_irr')} and {pct(r,'unsupported_irr')}. Testing 10% fewer journeys and reducing debt to 65% gives {float(b['resilient_dscr']):.2f}× and {float(r['resilient_dscr']):.2f}× cover. This requires more equity. None of these cases establishes observed demand.

## How shareholder returns work

A $200m shareholder investment in a $1bn project earns 15% cash yield if $30m remains for shareholders after operations, reserves and debt. The full bids test a debt share of 80% of installed cost. Add loan fees, working cash, an opening debt reserve and formation to the investor contribution. Include later calls in cumulative ROI. Discount actual annual flows for IRR and present value. The [investor accounts](investor-capital.csv) and [equity cash flows](investor-cash.csv) record each alternative.

Test fixed nominal buyer rates of 7%, 7.25% and 7.5%. The independent bids use 7.5% over 15 years and a second bank at 9% over 20 operating years. Interest builds up during construction. The second loan pays 20% and 60% of its normal instalment during the first two operating years. The balance can rise after opening. The [parallel bank comparison](pilot-financing.json) asks a second bank to finance all local work on the full Baghdad network. Investors pay the export deposit in cash at signing. The [opening tests](../First-lines/README.md) compare smaller sections. Their lead cases pay interest during construction and both lenders in full from opening. [Review both funding methods](../FUNDING.md).

From opening apply {P["inflation"]:.0%} per year to fares, costs, commercial trading and renewals. Fixed payments shrink relative to revenue. Operating costs also rise. Compare **matched frozen fares** and **matched flat**. Require positive equity value at 12%, annual debt cover of at least 1.30 and no later calls. Seek 18% as a preference. Construction escalation, tax, exchange risk, insurance and physical compliance could materially alter these pre-tax scenarios.

## Driverless service after 2030

Design for unattended trains, protected access, electronic barriers and help points. Plan one security officer on duty per station for 18 hours, response teams, remote controllers and a small office. AI can prepare schedules, invoices, orders and maintenance flags. People approve payments and supervise safety, recovery and emergency response. Budget 1800 hours a year per person with relief pooled across each concession. Keep unseparated maintenance and existing payroll in the price until suppliers confirm scope.

The [staffing schedules](staffing.csv) compare the same full Baghdad timetable at {money(float(staff['independent']['annual_opex']))} per year with the proposed cover and {money(float(staff['matched more staff']['annual_opex']))} with more staff. Both include technology. Page 3 of the investment book compares London, Sydney, Dubai and Tokyo. The potential advantage is combining unattended operation, direct retail and automated administration at design stage. Test the staffing against crowding, assistance, outages and actual workload.

## Running the shops

Use [commercial-sites.csv](commercial-sites.csv) to investigate 100 m blocks on eligible elevated sections after station and crossing exclusions. Reserve at least 15 m each side of mapped local conflicts, 35 m at major roads and railway crossings, and 100 m around mapped water or bridges. Keep 150 m either side of each stop clear. These are enquiry allowances. Ground and ramp sections have no undercroft credit. Test using 30% of candidate blocks with a six-metre depth and 80 m frontage. Allocate 0.25 of each developed block to company shops, then let eligible space at 70% occupancy. Seek advertising rights and check safe access, utilities, deliveries, noise, fire separation and uninterrupted rescue routes.

Plan one 120 m² shop per station with convenience goods, coffee and hot food, plus local services under suitable viaducts. Test one staff member for eight hours per outlet and automated sales beyond those hours, subject to food safety and security. Charge equipment, inventory, labour, goods, waste and payments before crediting income. Compare **matched leases**, **matched half orders** and fares alone. The [land schedule](land-concession.csv) identifies depot, assembly and casting needs. It is a site search, with full plot areas and rights outstanding.

## Export and commercial strategy

[Price the train, depot, tooling, charging and solar equipment for each bid](equipment.csv). Multiply each quantity by its estimated unit price in US dollars. The bid totals cover those packages within the construction budget. Do not add them again. A lot is one bundled allowance. Obtain individual supplier returns before ordering. [Follow the manufacturing and energy calculations](../BATTERY.md).

Invite a linked UK company to coordinate engineering, supply and training. Budget a **UK target of 20%** in the equipment and advisory package and 80% for Iraqi and other supply. The [origin exercise](origin-budget.csv) follows [origin.toml](../origin.toml) and includes 1 percentage point for test fixtures, calibration and diagnostics. Verify origin and value added line by line. Compare alternative supply and credit on identical scope. Start with inspection, training, repair and assembly. Delay a shared factory until committed orders cover its equipment and staff.

Seek a complete financing plan. The [UKEF Buyer Credit Facility](https://www.gov.uk/guidance/buyer-credit-facility) can support a loan up to 85% of an eligible contract with at least 15% from the buyer. A request for full guarantee cover of an eligible lender exposure is separate from total project financing. Review [foreign content](https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content), [country policy](https://www.gov.uk/guidance/country-cover-policy-and-indicators), repayment terms and security with the agency. No eligibility, guarantee or loan is assumed secured.

## Investment book

Pages 1–29 introduce the company and full-network assumptions. Pages 4–13 cover the staged investment. Each proposal has 15 pages. Pages 315–329 cover system interfaces and pages 330–347 illustrate the railway, civil works, rolling stock, power, control and operations. Pages 348–360 show current factory, labour, capacity, programme and resilience tests. Pages 361–375 retain the engineering comparison, drawings and earlier bills. Pages 376–383 test feeder routes and two-way fleet coverage. Each city closes with its own SWOT. Technical examples retain their stated configuration. They provide no physical acceptance for a city.

[Rebuild and evidence](../METROPOLITAN.md) · [Physical comparison](guideway.csv) · [Annual project flows](annual.csv) · [All scenarios](scenarios.csv) · [Inputs and selected cases](accounts.json) · [Source and publication hashes](manifest.json)
""")


def readers(folder, first, stages):
    rev = stages["review"]
    first_order, later = rev["both"]["facilities"]
    current = rev["cases"]["Order1"][rev["preference"]]
    baghdad = stages["feeders"][1]["baghdad"]
    base = folder / "Iraqi-Railway-Company"
    opening(folder / "First-lines", first)
    company(base, first, stages)
    with (base / "independent.csv").open() as f:
        bids = {x["network"]: x for x in csv.DictReader(f)}
    t = opening_terms(first, "First")
    z = opening_terms(first, "Together")
    power = rev["cases"]["Together"][rev["preference"]]

    def system(n):
        a = bids[n]
        return (
            f"{num(float(a['paid_daily']))} paid trips a day at {price(float(a['mean_fare']))} on average, "
            f"{a['fleet']} trains including spares, {money(float(a['total_equity_calls']))} in shareholder funds "
            f"and {float(a['irr']):.2%} nominal pre-tax equity IRR"
        )

    (folder / "README.md").write_text(f"""# Iraq private railway concessions

**[Read the 30-page investor brief](Iraqi-Railway-Company/Investor-brief.pdf)** · [Baghdad first lines](First-lines/README.md) · [Iraqi Railway Company](Iraqi-Railway-Company/README.md) · [All independent bids](../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) · [Investment and engineering book](Iraqi-Railway-Company/Investment-plan.pdf)

An Iraqi private operator could seek a **35-year concession** for each network. Invite an Iraqi investor or consortium to fund a {money(SEED)} investigation in stages. Agree a limited written mandate and independent appraisal before registering the concession vehicle. Assess each proposal separately. No route, fare, loan or land agreement is in place.

## Where to start

**[Finance the first three Baghdad routes and a later extension](Baghdad-stages/README.md).** With a $200m lead subscription, test {first_order['km']:.1f} km for {money(first_order['total'])} all-in. A further $200m a year later could support a second financing of {money(later['total'])} for {later['km']:.1f} km. Order 1 needs another {money(first_order['partner'])} of equity. The second needs {money(later['partner'])} more and relies on the first order for debt cover. Both need commercial loans, approved buyer credit and increased funding limits. Check the [quarterly account](Baghdad-stages/quarterly.csv). The staged proposal fixes construction at 2026 prices and raises fares and operating costs 3% annually from full opening.

[Review the first-order SWOT, labour and equipment](Baghdad-stages/Delivery-and-costs.pdf) and [inspect the drawings, production, pay and tests](Reserves/Reserve-review.pdf). Run the work in parallel. Target months 39, 42 and 48 for approved route releases. Keep trained staff with twice the Baghdad trade rate, plus retention and shift pay. The first order includes {current["fleet"]} trainsets, {current["series_capacity"]}-set production capacity, {current["pv_mwp"]:.1f} MWp and {current["stationary_mwh"]:.1f} MWh. Verify cooling, backup power, foundations and production rates.

[Map feeder routes and test the fare](Feeders/Iraq_Feeder_Planner.html) · [Illustrated neighbourhood and fleet review](Feeders/OpenSourceRail_Iraq_Feeder_Review.pdf). Budget $100 per station per day. In the complete Baghdad railway, {baghdad["commercial"]["active"]} active trainsets cover both directions with {baghdad["commercial"]["fleet"]-baghdad["commercial"]["active"]} spare. The midpoint includes suburban and feeder riders. Establish demand in the field.

**Investigate M09 and T03 together in eastern Baghdad.** M09 reached the most residents within 800 m on foot among {num(first['windows'])} sections in 18 cities. T03 would connect at one station near Sadr City. [Survey the routes](First-lines/Field-book.pdf), transfer, feeder buses, commercial streets, schools and hospitals. Publish the reasons for the choice after 90 days.

![The first two routes for survey in eastern Baghdad](First-lines/network.svg)

| Alternative at $2 per paid trip | Installed works | Investor cash to open | Paid/day tested | Minimum/day | Cover | Equity IRR |
|---|---:|---:|---:|---:|---:|---:|
| M09, ten stops | {money(t['installed'])} | {money(t['through_opening'])} | {num(t['paid'])} | {num(t['minimum'])} | {t['cover']:.2f}× | {t['irr']:.1%} |
| Both lines, twenty stations | {money(z['installed'])} | {money(z['through_opening'])} | {num(z['paid'])} | {num(z['minimum'])} | {z['cover']:.2f}× | {z['irr']:.1%} |

[Download the interactive speed and cost diagram](Iraqi-Railway-Company/Speed-and-cost.html) and open it in a browser to compare the bend designs and the two-line timetable.

**Buy parts and assemble locally.** The [calculated cost](COSTS.md) for both lines is {money(z['installed'])} before finance. [Review the parts and the cash needed](First-lines/Procurement-and-finance.pdf). Test Chinese electric bus equipment and embedded controls against railway duties. Use onboard batteries and isolated chargers at stations. Hourly modelling supplies {power['normal_share']:.1%} of demand from solar, with {power['grid_gwh']:.1f} GWh per year purchased from the grid.

The two-line case misses the cover target. Treat passenger counts as hypotheses. Verify the four-minute peak, accessible transfers, charging in heat and emergency braking. Both opening cases pay interest during construction and start repaying debt at opening. Returns are nominal, pre-tax and measured on shareholder cash. No commercial income is needed in these two tests. [Check the limits of 85% export credit](FUNDING.md).

## Longer-term alternatives

- **[Baghdad](Iraqi-Railway-Company/Proposals/Baghdad.pdf)** tests {system("Baghdad")}. Follow [the routes and outer towns](../Baghdad/concession/README.md) on the enlarged three-ring design. No tunnels are assumed.
- **[Central Euphrates](Mid-Euphrates/README.md)** tests {system(REGION)}. E1, E2 and E3 continue across the city networks through villages and past the two airport approaches. Choose the combined concession or the three separate Karbala, Hillah and Najaf bids.
- **[All proposals](Iraqi-Railway-Company/README.md#individual-proposals)** use route-specific service, fleet, land and debt schedules. Full-network results assume two reduced payments to the second bank. Check the supplier assumptions and the additional repayment test in each proposal. Volumes and financing are tests, including 3% annual ticket and cost increases. Check the walking-only and lower-demand cases.

![Regional trains with city interchanges and village stations](Mid-Euphrates/through-services.svg)

## What the partners would contribute

Request rent-free use of agreed routes, depots, factories, stations, solar sites and commercial sites, subject to title, public value and handback terms. The authority could tender certain civil works or pay for verified service if justified. The operator would manage a protected driverless railway, one station security post, mostly automated shops and a small AI-assisted office. Carry full safety, maintenance and response duties. Check retail demand separately from fares.

The proposed UK OpenSourceRail partner would coordinate training, equipment and consultancy with a 20% UK sourcing target and 80% Iraqi or other supply. [Review export credit and the additional funding required](Iraqi-Railway-Company/README.md#export-and-commercial-strategy). No supplier or bank commitment is assumed.

## Railway scope and rebuild

Apply the Baghdad method first, then generate the city and integrated alternatives. Retain walkable streets and city layers, test an unextended network, extend services towards outer settlements and price protected ground sections against elevated equivalents. Include ramps, crossings, utilities, flood and rescue allowances. The [engineering method](METROPOLITAN.md) and [manufacturing and energy notes](BATTERY.md) explain the quantities, assumptions and reproducible checks. Earlier city outlines and the [previous concession release]({HISTORY}) retain their own results.
""")
