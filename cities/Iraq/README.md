# Iraq private railway concessions

[Investment plan (PDF)](Iraqi-Railway-Company/Investment-plan.pdf) · [Company and funding](Iraqi-Railway-Company/README.md) · [Mid-Euphrates](Mid-Euphrates/README.md) · [City scenarios](Iraqi-Railway-Company/scenarios.csv) · [Annual cash](Iraqi-Railway-Company/annual.csv)

The [297-page investment book](Iraqi-Railway-Company/Investment-plan.pdf) opens with the company and financing exercise. Use the linked contents on page 16 for the 18 city proposals, the Mid-Euphrates alternative and the technical annex with an illustrated guide. [Origin budgets by network](Iraqi-Railway-Company/origin-budget.csv) give the proposed UK and Iraqi or other supplier allocations.

**Founding invitation.** Release $150,000 for formation within a $1.5m development budget. The Diwaniyah lower-cost case needs $273.9m in equity through opening with the buyer loan alone. A proposed $252m parallel bank loan could reduce that to $44.5m. Both figures include development capital. [Read the conditions and returns](Iraqi-Railway-Company/README.md) · [Land for depots, factories and yards](Iraqi-Railway-Company/land-concession.csv)

The proposed Iraqi Railway Company would seek a **35-year** concession for each network, including construction. A proposed UK OpenSourceRail company would manage the platform and source equipment and consultancy. The Iraqi company would operate trains, collect fares, lease approved space and hand back the assets. This private proposal replaces public financing for the same works in any comparison. Do not add it to the public investment account.

## Choose one project

[Individual proposals and financial terms](Iraqi-Railway-Company/README.md#individual-proposals) · [Download the independent calculations](Iraqi-Railway-Company/independent.csv)

Each concession has its own company, bank debt, development budget and land agreement. The $1 entry and $0.20 per stop cover transfers without a second entry fee. The operator could lease station retail space and sell advertising. It must demonstrate a return before counting uncontracted rent.

For example, the [Diwaniyah proposal](Iraqi-Railway-Company/Proposals/Diwaniyah.pdf) would leave about $54m a year after operating costs, renewal deposits and loan payments once travel settles. Its 13.61% annual pre-tax investor return requires a $426.3m build, 58.2% below the current estimate, and about 208,197 paid trips per day. At the proposed costs, 194,376 paid journeys a day are needed for both investor and bank tests. Verify prices and ridership before investing. The original estimates remain in each proposal for comparison.

Basra and Mosul depend on stronger demand. Baghdad and Mid-Euphrates need separately contracted service payments and remain on hold. The regional proposal would replace the three separate city concessions in its area.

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
