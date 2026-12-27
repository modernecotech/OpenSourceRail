# Iraq private railway concessions

[Investment plan (PDF)](Iraqi-Railway-Company/Investment-plan.pdf) · [Company and funding](Iraqi-Railway-Company/README.md) · [Mid-Euphrates](Mid-Euphrates/README.md) · [City scenarios](Iraqi-Railway-Company/scenarios.csv) · [Annual cash](Iraqi-Railway-Company/annual.csv)

The [278-page investment book](Iraqi-Railway-Company/Investment-plan.pdf) opens with the company and financing exercise. Use the linked contents on page 16 for the 18 city proposals, the Mid-Euphrates alternative and the technical annex with an illustrated guide. [Origin budgets by network](Iraqi-Railway-Company/origin-budget.csv) give the proposed UK and Iraqi or other supplier allocations.

**Founding invitation.** Release $150,000 for formation within a $1.5m development budget. The Diwaniyah lower-cost case needs $273.9m in equity through opening with the buyer loan alone. A proposed $252m parallel bank loan could reduce that to $44.5m. Both figures include development capital. [Read the conditions and returns](Iraqi-Railway-Company/README.md) · [Land for depots, factories and yards](Iraqi-Railway-Company/land-concession.csv)

The proposed Iraqi Railway Company would seek a **35-year** concession for each network, including construction. A proposed UK OpenSourceRail company would manage the platform and source equipment and consultancy. The Iraqi company would operate trains, collect fares, lease approved space and hand back the assets. This private proposal replaces public financing for the same works in any comparison. Do not add it to the public investment account.

**Seek prices and passenger evidence in Diwaniyah first.** A $1 entry plus $0.20 per stop leaves a mature cash loss of $0.19 per paid journey there at central costs during repayment. At an illustrative $426.3m installed, with correspondingly lower operations and renewals, the same service could leave $0.71 per journey. The trial requires 194,375 paid trips per day at maturity to clear both tests. No local survey or binding offer supports that case yet.

| Central planning measure | 18 standalone systems | 15 cities and Mid-Euphrates |
|---|---:|---:|
| Service route km | 2,343.3 | 2,555.9 |
| Trainsets including reserves | 2,603 | 2,643 |
| Installed cost including UK uplift | $54.02bn | $59.83bn |
| UK sourcing target | $3.76bn | $4.05bn |
| Requested loan draws | $15.97bn | $17.20bn |
| Construction equity including fee | $38.36bn | $42.97bn |
| Annual fares at maturity | $2,931m | $2,939m |
| Annual advertising and leases | $24m | $25m |
| Annual operating cost | $1,966m | $2,128m |
| Annual renewal deposits | $764m | $784m |
| Annual debt service during overlapping repayment | $2,163m | $2,322m |
| Equity present value at 12% | −$32.97bn | −$37.70bn |

These sums compare independent opportunities with a common valuation date. They do not establish a simultaneous construction programme or national loan capacity. No city clears the central test. Investigate the reasons for the low estimates before accepting a tender. Preserve accessible stations, independent safety review, maintenance access, protection and recovery throughout.

## Railway scope and rebuild

The 26 December 2026 rebuild uses only the [active eight-service Baghdad](../Baghdad/METROPOLITAN-DELIVERY.md), replayed from its selected three-ring layout, plus 17 selected [city outlines](../catalogue/README.md). The [earlier general catalogue calculation](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) has a superseded Baghdad input and cannot supply the concession total. The original outline archive remains available for reproduction. No older Baghdad price enters these results.

For 17 cities the engine replays alignment and service identities, checks the original price identity, then sets the land acquisition rate to zero and recalculates the cost ledger including indirect costs. Land saving includes these effects. In Baghdad the indivisible land, utilities and disruption provision stays as a risk allowance. Include depots, workshops, factories and yards under the same rent-free land rights as the guideway through expiry in all cases. Survey title, relocation, easements and utilities separately. There is no land resale.

From the project root with Python 3.13, project dependencies, ReportLab 4.5.1, CairoSVG 2.9.0 and Poppler, run the following. The publisher uses a monitored 128 MiB reservation with a 20 GiB floor. Check mode replays all 18 and compares every generated file.

```sh
python3 -m cities.Iraq.publish
python3 -m cities.Iraq.publish --check
python3 -m unittest cities.Iraq.test_plan
./osr coherence
```

[Business assumptions](plan.toml) · [Railway inputs](inputs.py) · [Finance calculation](finance.py) · [Candidate and evaluation IDs, costs and totals](Iraqi-Railway-Company/accounts.json) · [File hashes](Iraqi-Railway-Company/manifest.json)
