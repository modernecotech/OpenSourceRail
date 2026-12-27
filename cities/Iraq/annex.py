"""Technical interfaces, candidate boundaries and supporting drawings."""

from io import BytesIO
from reportlab.lib.utils import ImageReader
from cairosvg import svg2png
from .inputs import ROOT
from .finance import P


def annex(b, files):
    ref = "docs/design-engine/current/README.md"
    city = "cities/Baghdad/"
    controls = city + "engineering/controls/"
    mech = city + "engineering/mechanical/"
    delivery = city + "METROPOLITAN-DELIVERY.md"

    def page(title):
        b.page("Technical annex", title)

    def link(title, path):
        files.add(ROOT / path)
        b.link(title, path)

    def drawing(path, height):
        files.add(ROOT / path)
        b.image(
            ImageReader(
                BytesIO(
                    svg2png(
                        url=str(ROOT / path),
                        output_width=1600,
                        background_color="white",
                    )
                )
            ),
            height,
        )

    b.page("Technical annex", "System boundaries and evidence", "chapter19", True)
    b.p(
        "The same platform can support different railway designs. Start with the candidate named in the city proposal. Keep the geometry, service, equipment, operating duties and cost ledger together through design changes."
    )
    b.table(
        ["Planning scope", "Passenger basis", "Traction basis"],
        [
            ["Seventeen city outlines", "276 places", "Line-specific studies"],
            ["Baghdad metropolitan", "700 places", "Powered comparison"],
            ["Regional connectors", "276 places", "Selection open"],
            ["Airport test case", "Separate load cases", "Test comparator only"],
        ],
        [196, 133, 180],
        29,
    )
    b.h("How to read the annex")
    b.p(
        "Civil drawings define planning dimensions. The mechanical studies show parts that can be priced or tested. Electronic interfaces describe the intended handover between equipment. Operational calculations describe the service and the evidence still needed before anyone can run it."
    )
    b.p(
        "Baghdad uses eight services, 350.25 route-km and a six-minute costing interval. Earlier component work supplies design questions and planning allowances. Its construction totals, service interval and hardware cannot be applied wholesale to this network."
    )
    b.call(
        "A costed outline, a simulation and a verified manufacturing drawing answer different questions. No chapter authorises fabrication, passenger operation or a safety release."
    )
    link("A  /  Development baseline and passive interface", ref)
    link(
        "B  /  City service, station and cost calculation methods",
        "docs/design-engine/outline-completion/README.md",
    )
    link("C  /  Active Baghdad metropolitan design", city + "METROPOLITAN-NETWORK.md")
    link("D  /  Baghdad delivery account and remaining holds", delivery)
    page("Civil design and alignment")
    b.p(
        "Divide the alignment at changes of construction class, traffic access, curvature and support conditions. Survey both tracks and the station approaches together. Reserve a continuous passenger evacuation path and safe maintenance access."
    )
    b.h("Baghdad paired girder geometry")
    drawing(mech + "civil/curved-beam-families.svg", 300)
    b.p(
        "The metropolitan study uses a 20 m reference pair and 4.5 m track pitch. Its fit exercise uses a 120 m minimum inside radius, a preferred 400 m route radius and a maximum 200 mm chord sweep. Inside and outside pieces have distinct lengths and moulds."
    )
    b.call(
        "Keep short closures, river crossings, turnout zones and unresolved curves in the register. Check passenger comfort, wheel and rail forces, drainage and support rotations against the final geometry."
    )
    link(
        "Girder families, quantities and editable drawings",
        mech + "civil/CURVED-BEAM-PROGRAMME.md",
    )
    page("Foundations, erection and temporary works")
    b.p(
        "Select the foundation and bearing scheme for the actual structure, soil and water conditions. Assign a chainage and inspection identity to each support. Load combinations must cover construction as well as running trains."
    )
    b.table(
        ["Interface", "Evidence for design review"],
        [
            ["Ground and water", "Boreholes, settlement, flood and scour studies"],
            ["Pier and cap", "Eccentric loads, impact, fatigue and seismic checks"],
            ["Bearing seats", "Rotation, restraint, tolerances and jacking access"],
            ["Track and deck", "Gauge, thermal travel and derailment containment"],
            ["Yard release", "Concrete strength, curing, survey and traceability"],
            ["Transport", "Loaded axle weights, clearances and turning route"],
            ["Lift", "Rigging, radius, load chart and ground pressure"],
            ["Temporary stability", "Launcher reactions, bracing and wind envelope"],
        ],
        [162, 347],
        28,
    )
    b.h("Field programme for the metropolitan case")
    b.p(
        "Standard-stock delivery compares 16,028 loaded trips under rail-fed erection with 35,034 using road delivery. The model allows 64,432 erection lane-hours in the former case. Verify the starter works, night windows, traffic diversions and return journey of the transporter."
    )
    b.p(
        "The eight concurrent yards need mould cycles, stores, plant, crews, road access and buffer space. A mould count alone cannot establish throughput. Match every fabricated part to a delivery slot and a surveyed bearing seat."
    )
    b.call(
        "Price road fallback where launching continuity is unavailable. Reconcile curved work orders with the standard-stock account before adding labour or plant."
    )
    link("Metropolitan works programme and alternative delivery methods", delivery)
    page("Stations, access and commercial space")
    drawing(city + "station-interface.svg", 172)
    b.p(
        "The Baghdad straight island station drawing is a protected-conductor interface study. It reserves 125 m clear platform length. The other city outlines use a 120 m planning platform. Check usable boarding length after curves, door locations, stopping tolerance and equipment clearances."
    )
    b.h("From street to train")
    b.table(
        ["Location", "Verification task"],
        [
            ["Street approach", "Crossings, lighting, shade and accessible paths"],
            ["Entry and fare gates", "Clear widths, cash access and failure release"],
            ["Vertical circulation", "Lifts, stairs, queueing and loss of one route"],
            ["Boarding edge", "Horizontal gap, step, sight line and platform side"],
            ["Interchange", "Walk time, level changes and event crowd loads"],
            ["Commercial frontage", "Egress width, fire loading and inspection routes"],
        ],
        [160, 349],
        25,
    )
    b.p(
        "Protect accessible boarding on the actual train under wheel wear and suspension travel. Test the journey with mobility aids and luggage, including service disruption and evacuation. Demonstrate emergency access when shops are closed."
    )
    link("Baghdad train and platform interface drawings", city + "VEHICLE.md")
    page("Mechanical design of the comfort train")
    drawing("docs/design-engine/current/vehicle-overview.svg", 220)
    b.p(
        "The v0.6 development reference has six 17 m cars and a coupled length of 104.5 m. Each car has 44 fixed seats, two wheelchair places and two doors on one side. It provides 276 normal places with no planned standing."
    )
    b.table(
        ["Reference item", "Accounted value"],
        [
            ["Running gear per train", "12 bogies, 24 axles, 48 wheels"],
            ["Reference floor", "1.0 m above rail"],
            ["Tare / normal load per car", "19.222 / 22.672 tonnes"],
            ["Located material per car", "9.132 tonnes"],
            ["Remaining reference accounts", "10.090 tonnes per car"],
        ],
        [251, 258],
        24,
    )
    b.p(
        "The passive bogies carry a lightweight aluminium and GFRP body. Retain the passive aluminium secondary interface without selecting an installed drive. Check floor loads, joints, lifting, fire performance, equipment mounts and crash and rescue interfaces."
    )
    b.call(
        "Installed mass, centre of gravity, unequal axle loads and inertia remain open. Preserve the 120-person comparison and 160-person structural control separately from normal seating."
    )
    link("Mass accounts, reference drawings and verification holds", ref)
    page("Mechanical design of the Baghdad train")
    drawing(city + "vehicle-layout.svg", 162)
    b.p(
        "The 700-place Baghdad comparison has six 17 m cars with a 2.7 m outside width. Each car has 20 seats, two wheelchair places and provision for up to 95 standees within the train cap. Four 1.3 m openings on each side give 48 openings per train."
    )
    b.h("Train and guideway interfaces")
    b.table(
        ["Design item", "Protected-conductor comparison"],
        [
            ["Wheel and rail", "24 driven axles on 60E1 rail"],
            ["Crowd mass with contact gear", "201.092 tonnes per train"],
            ["Average before unequal loading", "8.379 tonnes per axle"],
            ["Cooling allocation per car", "45 kW installed, 25 kW average summer"],
            ["Rail brake provision", "12 modules per train"],
        ],
        [218, 291],
        26,
    )
    b.p(
        "The active Baghdad brief assumes unattended GoA4 operation, passenger use at both outer ends and separate rescue coupling interfaces. Provide inspection and replacement access without permanently occupying passenger space with a driver cab."
    )
    b.call(
        "These hardware allowances come from the protected-conductor train study. The earlier ten-metre support option and 150-second service are outside the metropolitan cost case."
    )
    link("Baghdad vehicle loads and equipment", city + "VEHICLE.md")
    link("Passenger ends and unattended operation", city + "train-operation.toml")
    page("How the wheel frames support the car")
    drawing(mech + "bogie-interface.svg", 287)
    b.p(
        "The Baghdad mechanical first article belongs to the earlier seven-line study. It places pivots at 6.40 m either side of the car midpoint. Use the drawing for a jig quotation. Recalculate swept volume under yaw, suspension travel, roll, wear and track tolerances."
    )
    b.h("Evidence to request with the first article")
    b.p(
        "Inspect wheel profiles, axle and bearing seats, welds, suspension mounts and cable paths. Supply fatigue loads and inspection intervals. Demonstrate that the shop can disconnect a powered bogie and remove it without damaging brake lines or connectors."
    )
    b.p(
        "Record clamping and distortion on a representative door sidewall. Verify the bolster load path, door clearances and platform fit under operating load. Update installed mass with hardware, wiring, joints, coatings and service access."
    )
    link("First-article quotation schedule and mechanical drawings", mech + "README.md")
    page("Propulsion and service energy")
    b.p(
        "The passive reference has no onboard traction motor, traction battery or permanent magnet. A powered-axle line requires a separate equipment configuration. Reserve the mass, power, cooling, protection and maintenance consequences on every affected car."
    )
    drawing("docs/design-engine/current/service-profile.svg", 189)
    b.p(
        "In the named 2 km reference calculation, a 72 km/h cap and 0.4 m/s² acceleration require 11.103 kN and 222.1 kW peak mechanical duty per car. Required duty alone does not establish available thrust. Check measured force versus speed, temperature and air gap."
    )
    b.h("Independent service supply")
    b.p(
        "The reference design allows 82.8 kWh and 1,345 kg per car for batteries that power onboard services. The prototype balance assumes a 200 kW charging target and 35 kW for lights, cooling and other onboard services. An adverse 50 kW load needs more charge. Verify enclosure temperature, ageing and hot-weather duty."
    )
    b.call(
        "For a station launch, price the complete contact length, guide hardware and loss of launch. For powered axles, verify collector gaps, current return, power loss and disabled-train recovery."
    )
    link("Reference motion and charging evidence", ref)
    page("Power distribution and protection")
    b.p(
        "The metropolitan planning allowance is 978.3 GWh/year across 104 nominal supply sites. It transfers an energy intensity of 21.256 kWh per train-km. Ask the electricity supplier where trains can draw power and how demand changes through the day."
    )
    b.kpis(
        ("5.004 MW", "Train sizing duty"),
        ("1.5 kV", "Voltage sensitivity"),
        ("3.707 kA", "At 90% voltage"),
    )
    b.p(
        "The protected-conductor comparison uses the input duty above on a 2% grade and 0.6 m/s² acceleration. The current is a study point. Size sections from coincident trains, failed feeds, temperatures, voltage drop and actual fault interruption requirements."
    )
    b.table(
        ["Power path", "Evidence before design freeze"],
        [
            ["Grid and substation", "Capacity, harmonics, faults and alternate feeds"],
            ["Section switchgear", "Selectivity, isolation and discharge evidence"],
            ["Conductor and return", "Bonding, stray current and train backfeed"],
            ["Four shoe assemblies", "Current sharing, gaps, wear and guarding"],
            ["Two inverter groups", "Heat rejection and verified torque withdrawal"],
            [
                "Essential service supply",
                "Transfer integrity and low-voltage protection",
            ],
        ],
        [183, 326],
        27,
    )
    b.p(
        "The Baghdad service battery study allows 65 kWh per train. Its 52 kWh usable when new compares with 50.4 kWh required. At 80% retained capacity only 41.6 kWh remains. Obtain a qualified end-of-life design."
    )
    link("Electrical architecture and load allocations", controls + "README.md")
    link(
        "Battery and vehicle audit sensitivity",
        city + "engineering/simulation/vehicle-audit-guide.md",
    )
    page("Which systems can move a train?")
    b.p(
        "Bind every command to the train identity, orientation, station visit, direction, opening and time. Carry the approved configuration from cabinet terminals through software, event logs and maintenance drawings."
    )
    b.h("Baghdad train and station controllers")
    b.table(
        ["Assembly", "Proposed allocation"],
        [
            ["Train ends", "Two protection channels and two radios in total"],
            ["Car input and output", "Six nodes, each serving eight door controllers"],
            ["Braking", "Two bogie brake controllers per car"],
            ["Contact status", "Four monitored shoe sets"],
            ["Dispatch", "Local train-specific platform release request"],
            ["Power and harnesses", "Trace branches, connectors and common faults"],
        ],
        [168, 341],
        27,
    )
    b.p(
        "The preliminary train control inventory is 299 kg and 3.68 kW including a 45 kg common harness and enclosure allowance. Reconcile converter controls, terminations, grounding, cooling and mounts to their parent accounts."
    )
    b.h("Separate protection from supervision")
    b.p(
        "The protection equipment must independently enforce the movement limit. The gateway and FUXA provide supervisory information. ERPNext and Frappe HR organise parts, inspection work, staffing and training. A dashboard state or completed business record cannot give movement authority."
    )
    b.call(
        "Require time synchronisation, channel separation, command expiry, verified safe outputs, local isolation and controlled recovery after loss of communication or power."
    )
    link(
        "Circuit groups, train identifiers and dispatch interfaces",
        controls + "README.md",
    )
    page("Stopping safely when equipment fails")
    b.p(
        "Determine stopping margin from the surveyed train-front position to the protected limit. Withhold the required overlap. Carry response time, gradient, adhesion, speed and localisation uncertainty through the full degraded stop."
    )
    b.h("Airport steel-train comparator only")
    b.table(
        ["72 km/h, 2% descent", "Central steel case", "High steel case"],
        [
            ["Loaded train mass", "198.636 t", "246.036 t"],
            ["Required per active module", "14.38 kN", "17.81 kN"],
            ["Rail and shoe energy", "1.384 kWh", "1.714 kWh"],
            ["Stop at 14.6 kN per module", "379.9 m", "495.7 m"],
        ],
        [207, 151, 151],
        29,
    )
    b.p(
        "This sensitivity removes wheel braking and regeneration, loses one rail-brake module and includes two seconds of coast. The high-load result exceeds the 386.9 m target. Keep the failure visible when considering faster approaches or closer spacing."
    )
    b.h("Automatic train protection replay")
    b.p(
        "The Airport desktop replay requests emergency braking with the next section occupied at 409.607 m remaining after coast. A further 5 m position uncertainty reduces available distance to 404.607 m. Expired, misaddressed and unlocated authority cases also request emergency braking."
    )
    b.call(
        "Neither this replay nor the train comparator proves stopping performance on the metropolitan lines. Obtain physical brake curves, surveyed gradients and independently reviewed overlaps."
    )
    link(
        "Airport brake data and vehicle loads",
        city + "engineering/simulation/vehicle-audit-guide.md",
    )
    link(
        "Automatic protection replay and unresolved tests", controls + "AIRPORT-ATP.md"
    )
    page("Station operation and fault testing")
    b.p(
        "The Baghdad station bench proposal uses one real door and 47 simulated openings. The test team must identify each physical article and record the independent measurements separately from software indications."
    )
    for head, body in [
        (
            "01    Arrival and boarding",
            "Measure speed, berth position, brake force and torque inhibit. Verify commanded platform side and the opposite door locks for both train orientations. Retain the hold while boarding.",
        ),
        (
            "02    Departure",
            "Observe all locks, directed starting effort, hold release, actual brake-force decay and first motion on one time base. Check rollback, wrong-sign torque, drag and lost effort.",
        ),
        (
            "03    Failed feedback",
            "Exercise stale visits, missing brake feedback, reversed train identity and communications loss. Confirm dispatch withdrawal, the retained safe state and a new authorised cycle after reset.",
        ),
        (
            "04    Evacuation",
            "Check the specific opening, secured standstill and independently verified egress path. Record assisted evacuation, blocked paths and loss of power separately.",
        ),
    ]:
        b.h(head)
        b.p(body)
    b.call(
        "Require approved acceptance criteria, calibrated instrumentation, article serials, software hashes, fault times, measured output and reviewer disposition for every trial."
    )
    link("Bench plan and independent observations", controls + "STATION-BENCH.md")
    page("Service planning and maintenance")
    b.p(
        "All proposals target unattended GoA4 trains for 18 hours a day. Demonstrate safe stopping, rescue, evacuation and remote assistance under power or radio failure. Test gate release and staff response at peak load. Reprice any extra coverage before award."
    )
    b.h("Passenger throughput")
    b.p(
        "Places per train multiplied by departures per hour gives nominal directional capacity. The 276-place reference at 120 seconds gives 8,280 places per hour. The city outline uses its own headway and planning discounts. Baghdad costs 700 places at 360 seconds. Never sum line capacities as unique passenger trips."
    )
    b.table(
        ["Operating decision", "Evidence required from the operator"],
        [
            ["Timetable", "Dwell distribution, crossings, turnbacks and reserve"],
            ["Control centre", "Staff relief, degraded coverage and response time"],
            ["Station management", "Queues, accessible transfers and crowd release"],
            ["Depot and rescue", "Tow routes, access limits and failed-train drills"],
            ["Service interruption", "Replacement transport and passenger information"],
            ["Planned renewal", "Possession time, spares, testing and re-entry"],
        ],
        [163, 346],
        28,
    )
    b.h("Asset handover")
    b.p(
        "Maintain serial and revision history from factory inspection through installation, repair and return to service. Track rail wear, bearing condition, brake performance, door faults and battery health. Reconcile renewal dates to possession capacity and parts lead times."
    )
    b.call(
        "Agree end-of-term condition measures with the authority. Verify remaining service life, spare stocks, training records and data transfer before releasing the final reserve."
    )
    link("Service assumptions and resource boundaries", delivery)
    page("Factory system and acceptance records")
    b.p(
        "Use one configuration from geometry to installation. Reconcile the bill of materials with the drawings, stock, tooling, assembly sequence, labour, inspection and installed mass. Record substitutions as new revisions with an explicit engineering review."
    )
    b.h("Machine and process qualification")
    b.p(
        "Specify machine travel, load, fixture datums, controller, postprocessor, cutters and inspection gauges. Require collision checks, first-article measurement and repeatability evidence. Track mould occupancy, cure, reject rates and rework before promising local production rates."
    )
    b.table(
        ["Register entry", "Review responsibility"],
        [
            ["CIV-01", "Civil design and construction evidence"],
            ["RAMS-01 / SIG-01", "System safety and signalling assurance"],
            ["ACCESS-01", "Accessible boarding and evacuation"],
            ["POWER-01", "Traction supply, return and isolation"],
            ["QMS-01 / LAB-01", "Quality, inspection and test evidence"],
            ["ASSET-01 / BIM-01", "Asset and information handover"],
        ],
        [174, 335],
        25,
    )
    b.p(
        "The project crosswalk organises evidence for review. Confirm the local statutory basis, standards editions, applicable clauses, responsible assessors and acceptance thresholds for each concession."
    )
    b.call(
        "Keep simulation, factory inspection, site proving, operational approval and passenger release as separate decisions. Record open hazards and unresolved failures with their owners."
    )
    link("Standards and evidence crosswalk", "docs/certification/compliance-matrix.md")
    link("Standards register and evidence graph", "docs/certification/README.md")
    page("Demand, valuation and calculation notes")
    b.h("Paid journeys")
    b.p(
        "Except for the priority trials on pages 41 and 296, apply four hours at peak flow, eight hours at 45% and six hours at 15%. Add reverse flow at 60% of peak and a mean section load of 50%. Multiply by service days and station intervals. Divide the resulting passenger intervals by 35% of each line length in intervals, with a one-interval minimum."
    )
    b.p(
        "Divide boardings by 1.25 for linked journeys. Scale the resulting trips by the demand case and 95% collection. Add the stop charges and distance charge to one entry. Estimate passenger-km using each line’s mean distance between stops. This is a service-based sensitivity. A measured origin and destination matrix is still needed."
    )
    b.h("Financial model")
    b.p(
        "Use nominal pre-tax cash. Add 10% on one fifth of the preliminary procurement package. Assume an 85% loan on the adjusted package, a 2% fee on draws, equal year-end construction draws and a 15-year level payment after capitalised interest."
    )
    b.p(
        f"After opening, raise fares, trading income, costs and renewals by {P['inflation']:.0%} annually. Keep trips unchanged. Size rising deposits to cover every indexed bill. Release unused funds at expiry. Discount at 12% nominal and require 1.30 times loan cover."
    )
    b.p(
        "At 7.5% with no rents, move capital, operating and renewal costs together from low to central until a test fails. Use 80% of the distance to that ceiling or the low estimate if none passes. Add commercial works, then test the fares and loans. No probability attaches to the trial. Price tax, insurance, foreign exchange, working capital and delays separately."
    )
    b.call(
        "Investor IRR includes the founding cap at year zero. At opening lock three months of operating costs, opening stock and six months of peak debt service. Release both at expiry without interest. Project tables exclude these adjustments."
    )
    b.link(
        "Annual financial records and model documentation",
        "cities/Iraq/Iraqi-Railway-Company/README.md",
    )
    b.link("Planning demand profile", "engineering/city_reports/planning-policy.json")
