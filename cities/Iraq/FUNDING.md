# How would Baghdad Phase 1 be financed?

**The first four routes require $3,279.3m through opening.** That is $3,059.5m to install the railway and $219.8m for financing, reserves, working capital and formation. Deduct the proposed $985.0m of borrowing. The remaining **$2,294.3m** is the equity to raise from investors. Require signed funding commitments before construction.

[Funding diagram, page 21](Iraqi-Railway-Company/Investor-brief.pdf#page=21) · [Check the workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Cost and delivery plan](Baghdad-stages/README.md)

## Who supplies the money?

| Proposed source | US$ millions | Proposed terms |
|---|---:|---|
| Shareholders together | 2,294.3 | Four annual calls, in proportion to ownership |
| Bank lending with UK export cover | 670.0 | 7.5% for 15 years |
| Iraqi bank group | 315.0 | 9.0% for 20 years |
| **Total** | **3,279.3** | Indicative terms only |

Start with a $2.00 average fare and 750,958 paid journeys at maturity. Allow for the years as ridership builds up. Deduct staff, power, minibuses, routine maintenance and money set aside for replacement equipment. Size the Iraqi loan so that, even with **10% fewer passengers and 25% lower solar yield**, each year’s remaining cash is at least 1.30 times the scheduled debt payment. Round the maximum loan down in steps of $1m. At 1.3007 times, the downside has almost no room for further loss.

The calculation includes a 5% allowance on buyer principal for the guarantee premium. It charges 0.5% a year on undrawn loans. Obtain quotes for both.

Full repayments are modelled from the opening of all four lines. Confirm each contract’s start of credit and repayment dates with lenders. Rates, guarantees, eligibility and disbursement dates are assumptions. Any shortfall requires a new cash calculation.

### When is repayment tightest?

The model sets aside **$64.51m** to cover the largest 6 consecutive months of scheduled loan payments. It also reserves $15.29m for operations. This cash is included in the funding total.

With both shocks, the weakest year clears the modelled minimum by only **$95,766**. In quarter 17 the railway has $33.2m left after paying lenders. Retain that cash. The following quarter includes a UK loan instalment and runs $14.3m short on its own. The first six months together cover payments 1.292 times. If lenders require 1.30 every six months, reduce the loan and recalculate equity. A cash reserve can pay a bill but cannot change this ratio. Lower solar yield would also add $248,241 to the working cash requirement.

### Can the fare and the number of trips be achieved together?

Use **Fare review** in the [capital workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx). Enter the collected USD fare in `C34` and a percentage change in trips in `G34`. The trial does not overwrite the subscription plan.

Year 5 starts at 60% of mature use. Keep 157.701 million paid trips, $61.1m of operating costs, $55.0m for renewals and $128.2m for lenders. Each journey pays once, even with a train change. The first three columns change only the price. The fourth gives annual trips needed to reach 1.30×. The final three test how riders might respond to price.

| Fare | Fixed trips revenue | Cover | Trips needed | Response trial trips | Trial cover | Mature peak use |
|---|---:|---:|---:|---:|---:|---:|
| $2.00 | $315.4m | 1.555× | 141.39m | 157.70m | 1.555× | 84.3% |
| $1.80 | $283.9m | 1.308× | 157.10m | 164.28m | 1.401× | 87.9% |
| $1.50 | $236.6m | 0.939× | 188.52m | 176.35m | 1.158× | 94.4% |
| $1.00 | $157.7m | 0.324× | 282.77m | 206.57m | 0.705× | 110.7% |

The minimum at fixed demand is $1.7931, or $1.80 rounded up to a cent. A $1.50 fare needs 19.5% more trips. The response trial applies the [city model](plan.toml) elasticity of -0.4 to walk-up demand only. It holds minibus use and service costs fixed. Loads above 100% need new capacity or a lower traffic estimate. No Iraqi price response has been measured. Verify fares and trip counts together before using any figure.

For 22 workdays at two fares a day, one commuter pays **IQD 132,880**. Two pay IQD 265,760, about 18% of [national mean household spending in the earlier survey](https://mop.gov.iq/archives/29726). The comparison uses [IQD 1,510 per dollar](https://cbi.iq/news/view/3355) for illustration. It cannot establish affordability for a Baghdad household. Ask about actual bus connections, shared vehicles, passes and discounts. Require a named payer, claim evidence and dates for any subsidy.

A fixed dinar fare yielding 15% fewer dollars per ticket leaves $1.70 and 1.185× cover, with unchanged dollar costs and loans. Test exchange protection and permitted fare changes with lenders. This measures lost proceeds per fare. It differs from a 15% rise in the dinar price of a dollar.

## What must be paid before opening?

Approve up to **$150,000** for formation and legal work first. The board can release the rest of the initial 90-day budget against evidence and invoices.

| Development allowance | US dollars |
|---|---:|
| Formation, legal advice and governance | $150,000 |
| Local project team and office | $250,000 |
| Demand, fares and accessibility fieldwork | $300,000 |
| Land applications and site due diligence | $250,000 |
| Independent bid and supplier review | $250,000 |
| Lender, insurance and currency diligence | $150,000 |
| Contingency under board control | $150,000 |
| **Total** | **$1,500,000** |

Further feasibility, permitting and financing work needs a separate budget when defined. If the project stops, early spending could be lost. At financial close credit agreed development spending towards subscriptions. The full $1.5m is already counted in the first year.

| Year from close | Uses | Loans drawn | Equity at start of year | Per 1% stake |
|---:|---:|---:|---:|---:|
| 1 | $459.5m | $20.1m | **$439.4m** | $4.39m |
| 2 | $749.3m | $93.8m | **$655.5m** | $6.56m |
| 3 | $1,200.9m | $328.3m | **$872.7m** | $8.73m |
| 4 | $869.6m | $542.8m | **$326.8m** | $3.27m |

The first year requires **$439.4m**. With $1.5m credited, the **new deposit into the company at close is $437.9m**. Signing costs including the export deposit and development allowance account for $172.9m. Net needs reach $216.7m through the first quarter. Each amount is included in the annual call.

The largest call is $872.7m at month 24. Keep binding commitments for all $1,855.0m due after the first year. No early fares are used to pay construction invoices.

The [quarterly plan](Baghdad-stages/quarterly.csv) assumes the banks can reimburse eligible invoices on time. Paying suppliers before the banks release cash can require as much as **$131.4m temporarily**. Agree payment on the same day or secure a separate revolving line and reprice its interest and fees.

If **both lenders pay a full quarter late**, two claims may overlap before settlement. The peak uncovered amount reaches **$262.8m in quarter 16**. Use a temporary facility for unpaid claims only. Keep early fares, working capital and debt reserves out of the calculation. Scheduled debt payments remain in place.

A revolving line at 9%, with a 2% arrangement fee and 0.5% on unused capacity, would cost $19.1m through settlement. Investors funding those charges could earn 12.19% before tax. This sensitivity keeps the same underlying debt costs and charges interest on balances carried between settlements. It gives no credit for any delay in starting interest on the main loans. Obtain actual settlement terms and a price for the facility.

## How to place the shares

Use the [shareholder workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx) to record the proposed stake in `Summary!C17` and the amounts offered in `Funding!D27:D29`. An expression of interest earns no credit towards a binding commitment. Keep conditional and signed amounts separate. Confirm disbursement dates and the conditions for each lender before treating a gap as covered.

1. Obtain written lending proposals and updated contractor prices. Appoint the Iraqi company’s investment adviser and issue one information pack and timetable.
2. Invite non-binding interest from local business groups, infrastructure funds and operating partners. Ask for their share of the total and ability to meet each call. Each 1% represents **$22.94m** over the four calls. There is no prescribed minimum stake.
3. Confirm the final amount and obtain signed subscriptions, proof of funds and a remedy for missed calls. Agree governance, share rights, reporting, dilution and protection for additional costs.
4. Keep ownership and procurement separate. Require interested shareholders to disclose conflicts before tendering and abstain from award votes. Compare bids independently. Record supplier liability for delays or defects, the company contingency and the vote required for further calls.
5. Release construction funds only when the round is fully covered, depot and route rights are secured and the concession and financing conditions are met. A funding shortfall requires a fresh decision.

## What does the 85% cover?

**85% of $788.2m gives $670.0m of buyer credit.** The [standard credit terms](https://www.gov.uk/government/publications/guide-to-credit-terms/uk-export-finance-guide-to-credit-terms) apply to the export contract. The loan would fund 21.9% of Baghdad’s installed railway. The Iraqi company would pay $118.2m directly from equity. That payment is already in the budget.

UK Export Finance (UKEF) could [guarantee the bank](https://www.gov.uk/guidance/buyer-credit-facility). Even a guarantee of the entire loan would leave the borrower responsible for every payment. With the Iraqi loan, borrowing would cover **32.2% of installed cost** or 30.0% of all cash needed through opening.

### Which purchases count?

We estimated the exported parts of seven budgets. The [fractions](funding.toml) are provisional. The remaining $2,271.3m includes the viaducts, earthworks, stations, site labour, local assembly and other costs outside this request. UKEF has yet to assess the package.

| Phase 1 budget | Whole item ($m) | Share proposed for export | Included ($m) |
|---|---:|---:|---:|
| Trains | 408.00 | 75% | 306.00 |
| Traction power supply | 266.62 | 65% | 173.30 |
| Grid connections, charging and storage | 222.00 | 80% | 177.60 |
| Braking, protection and recovery | 13.68 | 50% | 6.84 |
| Signalling and communications | 25.11 | 70% | 17.58 |
| Production tooling | 19.98 | 10% | 2.00 |
| Design | 137.58 | 65% | 89.43 |
| Additional cost of UK sourcing | | | 15.45 |
| **Export contract** | | | **788.19** |

Figures are rounded after adding 10% to the UK share of the selected purchases. This is separate from the lender’s guarantee premium. Under the [usual content policy](https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content), target **20% UK value** in the resulting contract, or $157.6m. The rest, $630.6m, assumes eligible supply from other countries. Verify each [purchasing lot](origin.toml). Separate direct Iraqi purchases before applying the export percentage.

### Could the UK support more?

Ask UKEF to review related contracts for machinery, systems integration and training. Seek a separate ruling on Iraqi goods and services needed to deliver the contract. The [Category II ceiling](https://www.gov.uk/government/news/new-oecd-rules-on-support-for-local-costs) for local costs is 50% of export value, up to **$394.1m** here. The calculation assumes no such support. Confirm scope, [Iraq cover](https://www.gov.uk/guidance/country-cover-policy-and-indicators#iraq), security, exchange risk, environmental review and terms in writing. Recalculate both loans together so no purchase is financed twice.

### Could fares repay a loan for 85% of the entire railway?

Suppose one loan replaced both lenders, holding construction prices and the timetable fixed. Borrowing 85% of $3,059.5m would mean **$2,600.6m** of debt. At 7.5% for 15 years with equal principal every six months, the first repayment year would cost **$365.2m**. To meet the 1.30 times coverage requirement, the railway would need $474.7m after running costs and renewal savings.

| First repayment year | Cash available | Shortfall before any safety margin | Cash per $1 due |
|---|---:|---:|---:|
| Expected fares | $199.3m | $165.9m | $0.55 |
| Fewer passengers and less sun | $166.7m | $198.4m | $0.46 |

Ask lenders about longer terms and repayments that start lower as patronage grows. The [OECD rules, Annex I](https://one.oecd.org/document/TAD/PG%282026%291/en/pdf) allow consideration of up to 22 years for qualifying zero-emission vehicles and essential infrastructure. The proposal keeps 15 years until lenders confirm eligibility, rates and payment dates.

## Could the EBRD participate?

The European Bank for Reconstruction and Development [operates in Iraq](https://www.ebrd.com/home/what-we-do/where-we-invest/iraq.html). Ask whether it would [lend alongside the Iraqi banks](https://www.ebrd.com/home/what-we-do/products-and-services/ebrd-project-financing/loans.html). A commitment could replace part of the proposed loan. Recalculate the debt payments on written terms. There is no EBRD commitment, subsidy or rate reduction in the figures.

## What if the timetable slips?

Slower installation could push the funding need to **$3,374.9m** and lower annual cover in the joint downside to 1.274 times. That misses the lending condition. Obtain revised offers and check the equity gap before proceeding.

If installation and approval both take longer, costs escalate and demand and solar output fall together, the [cash calculation](Baghdad-stages/finance-tests.csv) needs $3,738.4m. It assumes lenders agree to $671.8m of export credit, including the extra design allowance, and $315.0m of local lending. Neither increase nor rescheduling is automatic. Confirm the cost of handback as fewer operating years can push a planned renewal beyond expiry.

- **Before signing**, rephasing all subscriptions could yield 8.86% on $2,751.6m of equity.
- **After the first two payments**, investors have already contributed $1,094.9m. Apply unspent cash to later bills without earning interest. With the same eventual equity and dividends, the return falls to 8.73%. At a 12% target, the investment has a net present value of -$818.9m.

Require new shareholder approval for cost increases and changes to the payment schedule. Agree limits on further calls, a contingency facility and the right to pause before awarding each major contract.

## What could investors earn?

All shareholders would fund the calls pro rata. The projected annual internal rate of return is **12.25%** on equity paid at the start of each construction year, before tax and in nominal US dollars. The first dividend could be $87.9m across all investors in year five. That includes $71.1m left after payments to lenders in year five and $16.8m retained from the first three months of fares in year four. Cumulative dividends could recover the investment in year 12. The model begins at financial close. Money advanced earlier is at risk for longer.

The business plan assumes 750,958 paid trips per day at maturity and $2.00 collected per trip. Fares and operating costs both rise 3% a year after opening. This can make fixed debt payments easier to cover. It does not automatically reduce the share of receipts spent on operations. Verify demand, fare increases, construction prices, currency and taxes. [See what happens if fewer people travel](Iraqi-Railway-Company/Investor-brief.pdf#page=27) before relying on any return.

## Could a founder sell some or all of their shares?

**Prepare for a possible Iraq Stock Exchange listing once the first lines carry paying passengers.** Investors could keep their shares, sell part and retain a claim on future dividends, or sell their entire stake over time. Admission, timing, price and sufficient buyer demand remain uncertain. The base return includes only payments to and from the company. No sale proceeds support loan repayments or construction.

**During the first 90 days** ask Iraqi counsel to check the joint-stock company structure, voting arrangements, founder holding periods, permitted transfers and any continuing capital commitments. Negotiate ownership changes, required consents and service continuity with the authority and lenders. Identify pledged shares and guarantee releases. Share transfers should leave the concession, land and obligations with the licensed company.

**After fares begin** publish audited accounts and reconciled results for riders, collections, operating costs, reserves and debt service. Check the [Iraqi Securities Commission’s regular-market Rule 6](https://uploads.isc.gov.iq/upload/2026/09/13/6aa699a52914f.pdf) dated 13 September 2026, especially articles 1–9 and 14–19. These include at least 100 shareholders, equity at least equal to paid-in capital, and distributable profit from actual operations in the two preceding financial years. The [listing process](https://isc.gov.iq/en/pages/19) also requires exchange and regulatory review. Confirm the rules then in force and any requirements for a company that changes legal form. Cash available for dividends in this projection cannot establish accounting profit or eligibility.

**What price would meet the founder’s objectives?** For a 1% stake, planned contributions total $22.94m. Suppose the investor has received $5.90m in cumulative dividends just after year 7 ends. This date illustrates the maths. The figures below are net proceeds required by the seller after sale costs and before tax, in nominal dollars.

| Choice | Company sold | Company retained | Recover cash paid on shares sold | Earn 12% a year on shares sold |
|---|---:|---:|---:|---:|
| Partial exit | 0.50% | 0.50% | $8.52m | $18.41m |
| Full exit | 1.00% | 0.00% | $17.05m | $36.83m |

For the capital recovery column subtract the dividends from contributions on the sold shares. For the return target add each start-of-year contribution to the balance, apply 12% for the year and deduct the year-end dividend. Multiply the final balance by the fraction of the holding sold. Use unrounded payments. Future dividends on those shares belong to the buyer. Enter your ownership percentage in **Summary C17** in the [capital workbook](Iraqi-Railway-Company/Baghdad-capital.xlsx). See **Returns** rows 79–94 for your sale targets in dollars. The published 1% example is under `founding.share_sale` in [the calculation](Baghdad-stages/plan.json). The example sets no valuation or admission date.

**Before selling** obtain an independent valuation, estimate tax, fees and currency exposure, and ask a licensed broker how many shares the market could absorb. Stage any sale around actual demand, disclosure and consent requirements. If trading is thin, allow for a longer hold and possible loss. A buyer pays the selling shareholder. Issuing new shares for expansion is a separate decision that could dilute existing holders.
