# Iraq private railway concessions

[Investment plan (PDF)](Iraqi-Railway-Company/Investment-plan.pdf) · [Company and funding](Iraqi-Railway-Company/README.md) · [Mid-Euphrates](Mid-Euphrates/README.md) · [City scenarios](Iraqi-Railway-Company/scenarios.csv) · [Annual cash](Iraqi-Railway-Company/annual.csv)

The [337-page investment book](Iraqi-Railway-Company/Investment-plan.pdf) opens with the operating case. Pages 2 and 3 compare four international metros and show how the proposed staffing and retail choices affect Diwaniyah’s costs and investor returns. Use the linked contents on page 18 for the 18 city proposals, the Mid-Euphrates alternative and the technical annex with an illustrated guide. [Origin budgets by network](Iraqi-Railway-Company/origin-budget.csv) give the proposed UK and Iraqi or other supplier allocations.

**Founding invitation.** Release $150,000 for formation within a $1.5m development budget. Each concession would borrow 80% of its construction cost through two banks. Shareholders pay the remaining 20%, fees and reserves. [Read the conditions and returns](Iraqi-Railway-Company/README.md) · [Land for depots, factories and yards](Iraqi-Railway-Company/land-concession.csv)

The proposed Iraqi Railway Company would seek a **35-year** concession for each network, including construction. A proposed UK OpenSourceRail company would manage the platform and source equipment and consultancy. The Iraqi company would operate driverless trains, collect fares, operate station and neighbourhood shops, lease other approved units and hand back the assets. This private proposal replaces public financing for the same works in any comparison. Do not add it to the public investment account.

Assume construction begins in 2027 and passengers start travelling in 2032, or 2036 in Baghdad. The [staffing comparison](Iraqi-Railway-Company/staffing.csv) tests one security officer per station throughout service, one attendant per shop for eight hours daily and AI-assisted office work. It includes relief and a higher staffing trial. Unattended operation requires independent approval before opening.

[National planning brief](../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) · [City and regional comparisons in the book](Iraqi-Railway-Company/Investment-plan.pdf#page=19)

The national brief links each technical study to its own investment proposal. Compare annual costs with the same technology and timetable under two staffing levels. Establish whether trials support the smaller team before relying on the projected returns.

## Choose one project

[Individual proposals and financial terms](Iraqi-Railway-Company/README.md#individual-proposals) · [Download the independent calculations](Iraqi-Railway-Company/independent.csv)

Each concession has its own company, bank debt, development budget and land agreement. The $1 entry and $0.20 per stop are supplemented by a distance charge of $0.05 to $0.20 per km. Transfers carry one entry fee. Pages 8–10 of each proposal show the automated station shop, a mix of railway businesses and leased space below the viaduct, and returns if sales fall by half.

The [Diwaniyah proposal](Iraqi-Railway-Company/Proposals/Diwaniyah.pdf) needs a projected $129.3m of investor cash for a $440.4m build. Its illustrated pre-tax equity IRR is 24.18% nominal against 22.24% with leasing alone and 21.86% with half the planned orders. This relies on much lower prices than the central estimate, assumed retail sales and rents and unverified trips. Diwaniyah is an example. No city has been chosen to open first.

[Demand scenarios](Iraqi-Railway-Company/demand.csv) · [Service by route](Iraqi-Railway-Company/service.csv) · [Calculation](mobility.py). Each plan starts with opening population, daily travel and destinations. It sizes the timetable before distance pricing and adds fleet, operating, station and power costs. The 3 million daily Mid-Euphrates test exceeds the service screen and requires redesign.

**Study Baghdad and the Mid-Euphrates first.** All independent bids test 3% annual increases in fares and running costs after opening. [Baghdad](Iraqi-Railway-Company/Proposals/Baghdad.pdf) tests 4,432,766 paid journeys daily and 22.31% nominal equity IRR. [Mid-Euphrates](Iraqi-Railway-Company/Proposals/Mid-Euphrates.pdf) tests 2,013,765 and 29.98%. Both depend on lower construction prices and unverified traffic. Neither includes a public operating payment. The regional option replaces the three individual city bids.

## Railway scope and rebuild

The 27 December 2026 rebuild uses only the [active eight-service Baghdad](../Baghdad/METROPOLITAN-DELIVERY.md), replayed from its selected three-ring layout, plus 17 selected [city outlines](../catalogue/README.md). The [earlier general catalogue calculation](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) has a superseded Baghdad input and cannot supply a concession estimate. The original outline archive remains available for reproduction. No older Baghdad price enters these results.

For 17 cities the engine replays alignment and service identities, checks the original price identity, then sets the land acquisition rate to zero and recalculates the cost ledger including indirect costs. Land saving includes these effects. In Baghdad the indivisible land, utilities and disruption provision stays as a risk allowance. Include depots, workshops, factories and yards under the same rent-free land rights as the guideway through expiry in all cases. Survey title, relocation, easements and utilities separately. There is no land resale.

From the project root with Python 3.13, project dependencies, ReportLab 4.5.1, CairoSVG 2.9.0 and Poppler, run the following. The publisher uses a monitored 128 MiB reservation with a 20 GiB floor. Check mode replays all 18 and compares every generated file.

```sh
python3 -m cities.Iraq.publish
python3 -m cities.Iraq.publish --check
python3 -m unittest cities.Iraq.test_plan
./osr coherence
```

[Business assumptions](plan.toml) · [Railway inputs](inputs.py) · [Finance calculation](finance.py) · [Candidate and evaluation IDs, costs and separate bids](Iraqi-Railway-Company/accounts.json) · [File hashes](Iraqi-Railway-Company/manifest.json)
