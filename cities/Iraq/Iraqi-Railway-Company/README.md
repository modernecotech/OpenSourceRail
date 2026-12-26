# Iraqi Railway Company

[Investment plan (PDF)](Investment-plan.pdf) · [Iraq comparison](../README.md) · [Regional option](../Mid-Euphrates/README.md) · [Scenarios](scenarios.csv) · [Annual cash flows](annual.csv) · [Model inputs and totals](accounts.json)

The proposed company would hold each concession through an Iraqi project company with separate debt and reporting. The public authority would provide land use during the concession, regulate fares and inspect handback. Agree termination compensation, performance standards, timetable, affordability, lender rights and revenue sharing before financial close. No concession award, public guarantee, land grant or incorporation is assumed to have occurred.

## Investment book

The [book](Investment-plan.pdf) opens with the founding mandate, the UK technical partner, the origin exercise and financing structure. Use the clickable contents on page 7 or the PDF bookmarks. Each ten-page proposal includes a route map, fleet, civil and operating quantities, passenger market, commercial estate, procurement budget, loan, annual cash schedule and investment decision.

| Proposal | Pages | Proposal | Pages |
|---|---:|---|---:|
| Amarah | 9–18 | Baghdad | 19–28 |
| Baqubah | 29–38 | Basra | 39–48 |
| Diwaniyah | 49–58 | Duhok | 59–68 |
| Erbil | 69–78 | Fallujah | 79–88 |
| Hillah | 89–98 | Karbala | 99–108 |
| Kirkuk | 109–118 | Kut | 119–128 |
| Mosul | 129–138 | Najaf | 139–148 |
| Nasiriyah | 149–158 | Ramadi | 159–168 |
| Samawah | 169–178 | Sulaymaniyah | 179–188 |
| Mid-Euphrates | 189–198 | Technical annex | 199–213 |

The annex covers system boundaries, guideways, stations, vehicles, running gear, traction, service power, electronics, train protection, operating procedures, workshop controls and acceptance evidence. Each component example retains its original application. Unverified dimensions and test cases require separate review for the proposed site.

The [origin exercise](origin-budget.csv) allocates each central equipment and advisory package using [December 2026 enquiry weights](../origin.toml). The UK target of 20% includes 4 percentage points for test rigs, metrology and tooling. Iraqi and other supply together account for 80%. No unverified share is assigned exclusively to Iraq. Record machinery and test equipment against existing cost lines before placing any order. The package allocations are suggestions for quotation, with every origin declaration pending. The 85% loan and 15% buyer payment describe a separate funding calculation.

## First enquiry in Diwaniyah

Ask for the full 61.7 km service with 84 sets. Require bidders to reconcile price, safety evidence, maintenance staffing, energy, renewals and supplier origin to the same design. The commercial target uses a lower combination of prices than the central city ledger. It is a negotiation test, with no supplier offer implied.

| USD millions unless stated | Central | Trial bid | Same bid with lower traffic |
|---|---:|---:|---:|
| Installed | 1,020.9 | 426.3 | 426.3 |
| Annual paying journeys, millions | 76.0 | 76.0 | 50.7 |
| Annual fares at maturity | 107.1 | 107.1 | 71.4 |
| Mature cash after debt per paid journey | −$0.19 | $0.71 | $0.36 |
| Minimum debt coverage | −0.18× | 1.49× | 0.55× |
| Pre-tax equity NPV at 12% | −531.9 | 47.3 | −105.4 |

The trial would require $255.5m construction equity including a $3.5m fee, plus $174.3m loan draws. Construction interest brings opening debt to $202.5m. Annual payments run at $22.94m in years 6–20. Even a positive mature surplus can leave an early debt shortfall. Equity bears all additional calls in the model. Do not distribute operating cash until funding covenants and renewal needs are covered.

## Export and commercial strategy

The proposed UK company would manage platform development, package enquiries and train Iraqi maintainers. Invite competing UK suppliers for protection electronics, traction equipment, controls, test services and independent engineering. Reserve local civil works, assembly and long-term repair opportunities. Seek a priced origin ledger for each subassembly and consultant, including imported content, warranty and lifetime spares. Agree independent assurance separately from project management. Do not promise a sole supplier or exclusivity over the open designs.

The 20% target is a share of equipment and advice. For the trial it means $41.0m of the $205.1m package. The [UKEF content policy](https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content) tests the normal 20% against support requested, illustratively $34.9m on loan draws alone. Origin, any covered construction interest and eligible local costs need written confirmation. The [Buyer Credit Facility](https://www.gov.uk/guidance/buyer-credit-facility) permits consideration of private buyers and up to 85% of the export contract. Equity funds the 15% buyer contribution before repayment and the remaining project cost. [Iraq cover](https://www.gov.uk/guidance/country-cover-policy-and-indicators) is location-sensitive. Recheck country appetite and seek lender terms before any bid. Figures reviewed 26 December 2026.

The provisional export package includes rolling stock, line equipment, chargers, recovery assets and design/testing for city outlines. Baghdad uses vehicles, traction, grid, protection, signalling, tooling and design. These broad allowances include some installation and require contract separation. Apply a 10% premium to one fifth of the original package, then seek UK supply equal to one fifth of the adjusted contract. The assumed loan rate spans 7% to 7.5%. These are sponsor sensitivities. Obtain a separate quote for premiums, interest during construction, security and IQD/USD hedging. The 2% fee is an allowance.

Confirm signage, access, night trading, utilities and safety rights for every parcel. Offer leases for a 24-hour shop chain and food or coffee units, and tender separate under-station parcels and viaduct advertising. Require tenant fit-out, fire protection, service access and reinstatement. Treat area and net rents in [plan.toml](../plan.toml) as unverified. Elevated and bridge walkway length divided by two gives potential advertising frontage outside Baghdad. No value is assigned to outright land disposal.

## Reading the calculation

- Monetary columns are USD millions except individual fare and cash-per-trip values in dollars. Time starts with the first construction year. The concession lasts 35 years including five years of construction, nine in Baghdad to allow for its longer deck programme. Opening dates need engineering review. Equal year-end draws accrue interest until opening. A level 15-year amortising payment follows. Flat prices and interest imply zero inflation. The 12% equity discount rate and 1.30× coverage floor are study choices.
- Apply the [city time profile](../../../engineering/city_reports/planning-policy.json) to peak directional flow, service days, hours and station intervals. Include 60% reverse flow and 50% mean section loading. Assume each boarding covers 35% of a line's intervals with a one-interval minimum. Divide boardings by 1.25 for linked journeys. Charge $1 once and $0.20 per interval, including the destination. Assume 95% collection. Central demand uses 75% of that profile, with 60% and 80% ramp in the first two operating years. The urban 4,000 passengers/hour/direction and regional 800 are hypotheses. Fare elasticity and correlated flows remain unknown.
- Use the city's annual operating costs and reverse discounting on each scheduled renewal and disposal event. Round fractional replacement years up. Keep disposal as an exit reserve. Baghdad uses its renewal schedule plus a 3% handback allowance. The annual deposit is the largest cumulative bill divided by elapsed operating years. The fund earns no interest. Release excess at expiry. Debt coverage divides receipts after operating costs and deposits by scheduled principal and interest. Negative coverage means operations and deposits already exceed income.
- The scenario table includes two rate endpoints, low and high cost, traffic and lease tests. The bid ceiling interpolates annual costs, acquisition and event amounts between the low and base paths using 36 bisections at 7.5%, 75% traffic and zero leases. Trial bids use 80% of that interpolation weight. Fifteen cities have a trial. Baghdad, Basra and Mosul fail even at the low endpoint under these conditions. This procedure tests prices, without establishing achievable savings or probabilities. The lower-traffic bid holds costs fixed and uses 50% traffic.
- Hurdle fare solves for zero equity NPV at fixed trips. Required daily paid journeys meet both the equity and first-year debt tests at fixed ticket yield. A required profile above one exceeds the demand envelope. Do not extrapolate it as a service plan. Results exclude a full tax, insurance, working capital, currency, site and concession fee assessment. Compare household income, shared taxi fares, parking and travel time before describing the fare as affordable.
