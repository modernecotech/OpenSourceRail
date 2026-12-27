"""Investment mandate and discussions with the three founding counterparties."""

from .book import money, price, num
from .capital import REQUEST, SEED, land
from .finance import P


def pitch(b, results, offers, deals):
    a = results["Diwaniyah", "bid"]
    core = results["Diwaniyah", "central"]

    def structure(key, mode="buyer"):
        return offers["Diwaniyah", key, mode]

    bid = structure("bid")
    low = structure("bid downside")
    standard = structure("central")
    full = structure("bid", "full debt")
    unlevered = structure("bid", "unlevered")
    deal = deals["target"]
    stress = deals["lower traffic"]
    expensive = deals["higher rate"]
    parcels = land("Diwaniyah")

    def page(t):
        b.page("Founding proposal   /   Diwaniyah", t)

    page("Found an Iraqi urban rail operator")
    b.p(
        "We invite an Iraqi lead investor to form the company, appoint its first board and negotiate the first city contract. A successful first network would give the company a trained workforce, supplier contracts and an operating record for subsequent bids."
    )
    b.kpis(
        (money(SEED), "Development cap"),
        ("90 days", "First board review"),
        ("5 lines", "Pilot network"),
    )
    b.h("The first investment decision")
    b.p(
        "Set a firm limit on what the founders can spend. Release $150,000 for formation and governance first. Release the balance only against written survey access, agreed scopes and invoices. The board can stop before committing construction capital."
    )
    b.table(
        ["Proposed use of founding capital", "USD"],
        [
            [label, "$" + num(amount * 1e6)]
            for label, amount in REQUEST["development"].items()
        ],
        [385, 124],
        23,
    )
    b.p(
        "These are unquoted development limits for one founding exercise. Separate owner diligence from design and construction contracts. Credit overlapping costs once. Unspent contingency stays with investors."
    )
    b.call(
        "Founders could lose the entire development budget. No construction commitment follows automatically. Negotiate share ownership, dilution, governance and exit rights before buying shares."
    )
    page("What investors could earn")
    b.p(
        f"Start with Diwaniyah. Of the cities we tested, its five lines and 84 trains leave the most room for costs to rise above the low estimate. A {money(a['installed'])} target needs a {(1-a['installed']/core['installed']):.0%} reduction from the {money(core['installed'])} central estimate. It also requires lower operating and renewal costs."
    )
    b.kpis(
        (f"{bid['irr']:.1%}", "Trial equity IRR"),
        (money(bid["npv"]), "NPV at 12%"),
        (f"Year {bid['payback_year']}", "Simple payback"),
    )
    b.table(
        ["Pre-tax equity", "Central", "Trial bid", "Less traffic"],
        [
            [
                "Cash through opening",
                *[money(x["through_opening"]) for x in (standard, bid, low)],
            ],
            [
                "Further cash needed",
                *[money(x["later_calls"]) for x in (standard, bid, low)],
            ],
            [
                "Annual paid trips",
                *[
                    f"{x['annual_paid_m']:.1f}m"
                    for x in (core, a, results["Diwaniyah", "bid downside"])
                ],
            ],
            [
                "Minimum debt cover",
                *[f"{x['min_dscr']:.2f}x" for x in (standard, bid, low)],
            ],
            [
                "Internal rate of return",
                "No gain",
                f"{bid['irr']:.1%}",
                f"{low['irr']:.1%}",
            ],
            ["Equity NPV", *[money(x["npv"]) for x in (standard, bid, low)]],
        ],
        [182, 109, 109, 109],
        26,
    )
    b.h("How much would investors put in with one loan?")
    b.p(
        f"By the end of construction year one investors supply {money(bid['first_year_including_seed'])} including formation. By opening, allow {money(bid['construction_equity'])} for construction and fees, {money(bid['debt_reserve'])} for debt service, {money(bid['working'])} for operations and the {money(SEED)} founding cap."
    )
    b.p(
        f"Across 35 years the trial generates {bid['moic']:.2f} times equity contributed in undiscounted positive cash. The IRR reflects timing. Neither measure represents a promised dividend. The calculation assumes no rental revenue, 7.5% borrowing and the proposed fare.",
        10.5,
    )
    b.call(
        "We assume 75% of the trips in the full planning estimate. If that falls to 50%, the railway cannot make its first loan payments on its own. Verify weekday and event travel separately before bidding."
    )
    page("A concession offer to Iraqi authorities")
    b.p(
        "Offer Diwaniyah a 61.7 km network for a 35-year term including five construction years. We propose to raise capital, train Iraqi staff, maintain the assets and return a working railway. The authority would retain tariff oversight and enforceable service rights."
    )
    b.h("One land grant for the whole railway")
    b.table(
        ["Sites to include at zero rent", "Pilot planning basis"],
        [
            [
                "Guideway, stations, access and utilities",
                "61.7 route-km, parcels to survey",
            ],
            ["Depot, maintenance and stabling", num(parcels["depot_m2"]) + " m²"],
            [
                "Vehicle factory and receiving floor",
                num(parcels["vehicle_floor_m2"]) + " m²",
            ],
            ["Precast yard and handling area", num(parcels["precast_yard_m2"]) + " m²"],
            ["Precast factory floor", num(parcels["precast_shop_m2"]) + " m²"],
            ["Temporary works and logistics", "Access plan before possession"],
        ],
        [267, 242],
        25,
    )
    b.p(
        "Survey each parcel, its title, occupants, access roads and utilities. Floor and yard areas may overlap. Agree compensation, relocation and remediation obligations, staged possession and early return of unused plots. Keep civil works and equipment in the price."
    )
    b.h("Public value in return for access")
    b.p(
        "Offer 18 hours of daily service, step-free access and one entry charge across transfers. The current plan allows for 44 operating positions per shift and 504 cars to assemble. Confirm workshop staffing against bids. Invite local shops and food businesses to compete for approved leases. Publish service delivery, equipment availability, complaints, local purchases and apprentice completions quarterly."
    )
    b.call(
        "Request permission to survey and negotiate a performance-based concession. Require independent safety approval, financial close and a funded handback plan before opening. No sovereign guarantee or land resale is assumed."
    )
    b.link(
        "Review depot, workshop and factory requirements by network",
        "cities/Iraq/Iraqi-Railway-Company/land-concession.csv",
    )
    page("An invitation to UK Export Finance")
    b.p(
        f"We ask UKEF to consider {REQUEST['guarantee_request']:.0%} guarantee cover for an eligible buyer loan of {money(a['loan'])}, and to work with banks on financing the entire {money(a['installed'])} installation. A UK exporter would coordinate machinery, components and engineering with Iraqi production."
    )
    b.kpis(
        (money(a["uk_target"]), "UK origin target"),
        (money(a["contract"] - a["uk_target"]), "Iraqi or other"),
        (money(a["contract"] - a["loan"]), "Buyer payment"),
    )
    b.h("Why start with a single city")
    b.p(
        "A pilot would create demand for UK protection electronics, traction converters, test equipment and engineering. Require supplier declarations, traceable UK value, acceptance tests and training for local technicians. Follow-on orders would depend on measured reliability and competitive prices."
    )
    b.table(
        ["Loan discussion", "Proposed position"],
        [
            ["Borrower", "Ring-fenced Iraqi operating company"],
            ["Export package", money(a["contract"]) + " subject to eligibility"],
            ["Buyer contribution", "15% from a separately approved source"],
            ["Indicative debt", "7.5% with 15 annual repayments"],
            ["Repayment protection", "Pledged receipts and funded reserves"],
            ["Conditions", "Origin, credit, integrity and impact review"],
        ],
        [179, 330],
        24,
    )
    b.p(
        "Published buyer credit permits up to 85% of the eligible contract. The requested guarantee relates to lender exposure. It would leave the borrower responsible for repayment. Confirm the premium, draw period, interest cover, security, foreign exchange and acceptable down-payment source in writing.",
        10.5,
    )
    b.call(
        "Request a preliminary eligibility review and a meeting with a lead bank. No letter of support, origin approval or offer of credit has been received."
    )
    b.link(
        "UKEF  /  Buyer Credit Facility and private borrower terms",
        "https://www.gov.uk/guidance/buyer-credit-facility",
    )
    page("Can lenders fund all construction?")
    b.p(
        f"Test a second lender alongside the {money(a['loan'])} buyer loan. Seek {money(deal['partner'])} over {REQUEST['partner_years']} operating years at {deal['rate']:.1%}, with payments aligned to cash generation. The partner would fund the buyer payment and works outside the package. Sponsors fund fees and liquidity."
    )
    b.table(
        ["Diwaniyah trial", "Export only", "Full flat debt", "Two lenders"],
        [
            [
                "Construction draws",
                money(bid["loan"]),
                money(full["loan"]),
                money(a["installed"]),
            ],
            [
                "Equity to opening",
                money(bid["through_opening"]),
                money(full["through_opening"]),
                money(deal["through_opening"]),
            ],
            [
                "Minimum coverage",
                f"{bid['min_dscr']:.2f}x",
                f"{full['min_dscr']:.2f}x",
                f"{deal['minimum']:.2f}x",
            ],
            ["Equity IRR", f"{bid['irr']:.1%}", "Fails cover", f"{deal['irr']:.1%}"],
            [
                "Simple payback",
                f"Year {bid['payback_year']}",
                "Fails cover",
                f"Year {deal['payback']}",
            ],
        ],
        [164, 111, 117, 117],
        24,
    )
    b.p(
        f"Outside the UKEF-backed loan, secure {money(deal['other_than_ukef'])} through opening. This includes the partner loan and equity for formation {money(SEED)}, fees {money(deal['fee'])}, debt reserve {money(deal['reserve'])} and working capital {money(deal['working'])}. Without any debt, opening needs {money(unlevered['through_opening'])}."
    )
    b.h("When would the second bank get paid?")
    b.p(
        f"Flat 15-year borrowing at 7.5% misses the first payment by {money(full['annual_payment']-full['first_cash_available'])}. Instead offer the partner {money(deal['payments'][0])} then {money(deal['payments'][1])} in the first two operating years. Unpaid interest increases its balance to {money(deal['peak_balance'])}. It receives {money(deal['payments'][2])} annually until the buyer loan ends and {money(deal['payments'][-1])} thereafter."
    )
    b.call(
        f"With a third fewer passengers, fixed terms leave {stress['minimum']:.2f}x cover and {money(stress['further_calls'])} in later cash calls. At {expensive['rate']:.1%} partner interest, reshaped payments still give only {expensive['minimum']:.2f}x. Both fail the 1.30x test."
    )
    b.p(
        f"With a third fewer passengers, equity IRR falls to {stress['irr']:.1%} even if investors meet every shortfall. The {deal['irr']:.1%} trial return depends on leverage, no default, deferred interest and lender agreement on collateral and payment priority. Decline without downside protection.",
        10,
    )
    b.link(
        "Pilot loan balances and annual equity cash",
        "cities/Iraq/Iraqi-Railway-Company/pilot-financing.json",
    )
