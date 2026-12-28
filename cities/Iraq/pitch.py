"""Investment mandate and discussions with the three founding counterparties."""

from .book import money, price, num
from .capital import REQUEST, SEED, land
from .finance import P


def pitch(b, results, offers):
    a = results["Baghdad", "independent"]

    def get(k):
        return offers["Baghdad", k, "buyer"]

    bid = get("independent")
    parcels = land("Baghdad", a)

    def page(t):
        b.page("Worked example   /   Baghdad", t)

    page("Found an Iraqi urban rail operator")
    b.p(
        "Invite an Iraqi lead investor to form the company and appoint its board. Survey the two eastern corridors first. The example here concerns the entire Baghdad network. Any extension would need new traffic evidence, a fresh mandate and its own financing."
    )
    b.kpis(
        (money(SEED), "Development cap"),
        ("90 days", "First board review"),
        ("8 lines", "Example network"),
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
    page("How much does a second bank change?")
    b.p(
        "Compare the same railway, fare, passenger volume and commercial sites. The export bank lends the same amount in both cases. A second bank could reduce the shareholders’ initial commitment."
    )
    one = get("matched buyer")
    b.table(
        ["Baghdad", "Export loan only", "Two loans"],
        [
            [k, *[money(row[v]) for row in (one, bid)]]
            for k, v in [
                ("Export loan", "export_loan"),
                ("Second loan", "bank_loan"),
                ("Investor construction cash", "construction_cash"),
                ("Investor cash by opening", "through_opening"),
                ("Peak annual repayments", "annual_payment"),
                ("Investor NPV at 12%", "npv"),
            ]
        ]
        + [
            ["Minimum loan cover", *[f"{row['min_dscr']:.2f}x" for row in (one, bid)]],
            ["Equity IRR", *[f"{row['irr']:.2%}" for row in (one, bid)]],
        ],
        [219, 145, 145],
        28,
    )
    b.h("Why the return changes")
    b.p(
        f"With the second loan investors pay in {money(one['through_opening']-bid['through_opening'])} less by opening. More revenue then goes to the banks. The return depends on how much investors contribute and when distributions arrive."
    )
    b.p(
        "The private bank would lend at 9% over 20 operating years. It would accept smaller payments for two years while passenger traffic builds. Any unpaid interest increases what the company owes."
    )
    b.call(
        "A higher equity return comes with greater risk. Confirm security, currency protection, default rights and the ability to meet missed payments before signing."
    )
    page("A concession offer to Iraqi authorities")
    b.p(
        f"Baghdad could seek a {a['km']:.1f} km network for a 35-year term including {a['build']} construction years. We propose to raise capital, train Iraqi staff, maintain the assets and return a working railway. The authority would retain tariff oversight and enforceable service rights."
    )
    b.h("One land grant for the whole railway")
    b.table(
        ["Sites to include at zero rent", "Example land needs"],
        [
            [
                "Guideway, stations, access and utilities",
                f"{a['km']:.1f} route-km, parcels to survey",
            ],
            ["Depot, maintenance and stabling", num(parcels["depot_m2"]) + " m²"],
            [
                "Vehicle factory and receiving floor",
                num(parcels["vehicle_floor_m2"]) + " m²",
            ],
            ["Precast yard and handling area", num(parcels["precast_yard_m2"]) + " m²"],
            [
                "Ground reservation, excluding ramps",
                num(parcels["ground_strip_m2"]) + " m²",
            ],
            ["Solar array and access", num(parcels["solar_m2"]) + " m²"],
            ["Depot leads, logistics and staging", "Survey before possession"],
        ],
        [267, 242],
        25,
    )
    b.p(
        "Survey each parcel, its title, occupants, access roads and utilities. Floor and yard areas may overlap. Agree compensation, relocation and remediation obligations, staged possession and early return of unused plots. Keep civil works and equipment in the price."
    )
    b.h("Public value in return for access")
    b.p(
        "Offer 18 hours of daily service, step-free access and one entry charge across transfers. For a 2036 opening, test driverless service, one security officer per station and automated shops. Keep trained controllers and mobile teams on duty. Validate staffing with emergency exercises. Publish service delivery, equipment availability, complaints, local purchases and apprentice completions quarterly."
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
        f"We ask UKEF to consider {REQUEST['guarantee_request']:.0%} guarantee cover for an eligible buyer loan of {money(a['buyer_loan'])}, and to work with banks on the debt portion of the {money(a['installed'])} installation. A UK exporter would coordinate machinery, components and engineering with Iraqi production."
    )
    b.kpis(
        (money(a["uk_target"]), "UK origin target"),
        (money(a["contract"] - a["uk_target"]), "Iraqi or other"),
        (money(a["contract"] - a["buyer_loan"]), "Buyer payment"),
    )
    b.h("Why start with a single city")
    b.p(
        "A concession would create demand for UK protection electronics, traction converters, test equipment and engineering. Require supplier declarations, traceable UK value, acceptance tests and training for local technicians. Follow-on orders would depend on measured reliability and competitive prices."
    )
    b.table(
        ["Loan discussion", "Proposed position"],
        [
            ["Borrower", "Ring-fenced Iraqi operating company"],
            ["Export package", money(a["contract"]) + " subject to eligibility"],
            ["Buyer contribution", "15% from the buyer’s own funds"],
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
    page("What must each lender agree?")
    b.p(
        f"Ask the export bank for {money(a['buyer_loan'])} and a commercial bank for {money(a['partner'])}. Shareholders fund the remaining construction cost, fees and reserves. The export guarantee request relates only to the eligible buyer loan."
    )
    b.h("The first years of operations")
    b.p(
        "For each $100 of its normal annual payment, the second bank receives $20 in year one and $60 in year two. The remaining 18 payments are equal. The calculation includes interest during construction and the cost of delaying repayment."
    )
    b.table(
        ["Baghdad", "US$ millions"],
        [
            [label, money(value)]
            for label, value in [
                (
                    "Buyer loan balance at opening",
                    a["opening_debt"] - a["partner_opening"],
                ),
                ("Second bank balance at opening", a["partner_opening"]),
                ("Total debt when service starts", a["opening_debt"]),
                ("Maximum annual loan payments", a["annual_payment"]),
                ("Reserve for six months of payments", bid["debt_reserve"]),
            ]
        ],
        [360, 149],
        26,
    )
    b.p(
        "The linked schedules show both balances, interest and payments in each year. A separate earlier trial of full borrowing remains in the supporting files as a comparison. No bank has offered these terms."
    )
    b.call(
        "Require both lenders to agree on repayment priority, funding during construction and the right to intervene if service fails. Confirm that the buyer contribution comes from an acceptable source."
    )
    b.link(
        "Annual debt balances and railway cash   /   choose independent",
        "cities/Iraq/Iraqi-Railway-Company/annual.csv",
    )
