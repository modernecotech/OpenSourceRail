"""Technical interfaces, candidate boundaries and supporting drawings."""

from io import BytesIO
from reportlab.lib.utils import ImageReader
from cairosvg import svg2png
from .inputs import ROOT, study
from .finance import P


def annex(b, files, first):
    from .handbook import charging, electricity

    pair = first["candidate"]["Together"]
    train = pair["power"]["train"]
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
            ["Development reference", "276 places", "Seated capacity control"],
            ["18 city concessions", "700 places", "Baghdad planning case"],
            ["Central Euphrates", "700 places", "Same train through villages"],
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
        "The earlier 350.25 km Baghdad study provides the engineering control. The new concessions start with six-minute trains, extend services beyond the urban boundary and price fenced ground track where space permits. Higher demand adds trains and infrastructure."
    )
    b.call(
        "A costed outline, a simulation and a verified manufacturing drawing answer different questions. No chapter authorises fabrication, passenger operation or a safety release."
    )
    link("A  /  Development baseline and passive interface", ref)
    link(
        "B  /  City service, station and cost calculation methods",
        "docs/design-engine/outline-completion/README.md",
    )
    link(
        "C  /  Concession network, routes and level changes",
        city + "concession/README.md",
    )
    link("D  /  Baghdad delivery account and remaining holds", delivery)
    page("Civil design and alignment")
    b.p(
        "Divide the alignment at changes of construction class, traffic access, curvature and support conditions. Survey both tracks and the station approaches together. Reserve a continuous passenger evacuation path and safe maintenance access."
    )
    b.h("Baghdad paired girder geometry")
    drawing(mech + "civil/curved-beam-families.svg", 300)
    b.p(
        "The metropolitan study uses a 20 m reference pair and 4.5 m track pitch. Aim for a 400 m route radius and check the 120 m inside minimum and 200 mm chord sweep. Time both tracks on these same curves. Set speed by the tighter inside radius."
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
    b.h("Delivering the Baghdad concession")
    order = study("Baghdad")["systems"]
    q = order["quantities"]
    fleet = order["programme"]
    check = next(
        r["rail_feed_screen"] for r in order["elevated_orders"] if r["rail_feed_screen"]
    )
    b.p(
        f"Allow {q['budget_girders']:,} girders, {q['bearings']:,} bearings and {q['loaded_beam_trips']:,} loaded road trips. Reserve crane delivery on {q['held_bays']:,} unresolved spans. Confirm street access, crane loads and a way to resume work beyond every gap."
    )
    b.p(
        f"Up to {fleet['concurrent_yard_sites']} yards and {fleet['haul_vehicles']} haul vehicles could work at once. Allow two drivers and two vehicles per active road front. Cover afternoon shifts on the long rings separately."
    )
    b.call(
        f"Hold rail delivery. The loaded flatbed averages {check['mean_axle_t']:.2f} t per axle against {check['operating_max_axle_t']:.2f} t for the heaviest operating axle. A {check['girder_width_m']:.1f} m girder needs a cradle above a {check['clear_channel_m']:.1f} m channel. Verify axle groups, clearance and deck strength."
    )
    b.link(
        "Check every section, road shift and delivery hold",
        "cities/Iraq/Iraqi-Railway-Company/deck-orders.csv",
    )
    page("Stations, access and commercial space")
    drawing(city + "station-interface.svg", 172)
    b.p(
        "Use the earlier drawing for street access and a 125 m island. The concession prices a 125 by 8 m platform. Replace the old conductor interface with protected stationary chargers where needed. Prove door alignment and the usable width around lifts, equipment and escape paths."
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
        "The 700-place Baghdad comparison has six 17 m cars with a 2.7 m outside width. Test a layout of 20 seats, two wheelchair places and up to 95 standees per car within the train cap. Four 1.3 m openings on each side give 48 openings per train."
    )
    b.h("Battery train for the Iraqi concessions")
    b.table(
        ["Design item", train["revision"]],
        [
            ["Wheel and rail", "24 driven axles on 60E1 rail"],
            [
                "Mass added to steel train",
                f"{train['installed_increment_kg']/1000:.3f} t including cooling and mounts",
            ],
            ["Loaded / heavy case", "222 / 270 tonnes including batteries"],
            ["Mean axle load, heavy case", "11.25 t before unequal loading"],
            [
                "Peak duty on 2% climb",
                f"{train['shaft_kw']/1000:.2f} MW shaft, {train['discharge_kw']/1000:.2f} MW from cells",
            ],
        ],
        [218, 291],
        24,
    )
    b.p(
        "Carry passengers at both ends and retain rescue couplers. Test unattended operation. Check the 24 drives, cooling and wiring on the actual frame. Only 47 kg remains between the estimated installation and the central mass case. Reweigh and repeat the axle and civil checks."
    )
    b.call(
        f"Reserve 96 kWh for emergencies, separate from traction. The ageing and discharge limits leave {train['emergency_aged']:.1f} kWh against {train['emergency_required']:.1f} kWh required. Prove transfer under fault."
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
    charging(b, pair, first["cost_basis"]["recovery_trial"], "Technical annex")
    electricity(b, pair, "Technical annex")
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
            ["Charge status", "Prove all six couplings clear before release"],
            ["Dispatch", "Local train-specific platform release request"],
            ["Power and harnesses", "Trace branches, connectors and common faults"],
        ],
        [168, 341],
        27,
    )
    b.p(
        "Use industrial embedded boards for monitoring and local control. Isolate protection channels, fit tested connectors and enclosures, and cost software, verification, spares and repairs. Reconcile the new charger interlocks with the train harness and brake circuit."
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
    b.h("A battery train on a 2% descent")
    b.table(
        ["From 72 km/h", "Level", "Downhill"],
        [
            ["Loaded train in degraded braking test*", "270 t", "270 t"],
            ["Speed after two seconds of coast", "20.00 m/s", "20.39 m/s"],
            [
                "Stop with 0.6 m/s² net after coast",
                f"{train['stop_m']:.1f} m",
                "386.9 m",
            ],
            [
                "Each of 11 active brake modules",
                "14.73 kN",
                f"{train['rail_brake_kn_each']:.2f} kN",
            ],
        ],
        [265, 122, 122],
        28,
    )
    b.p(
        "*Assume no wheel braking or regeneration and one of twelve rail brakes unavailable. The earlier Airport trial at 14.6 kN per module falls short even on the level at this mass. Obtain guaranteed hot and wet curves, thermal capacity and recovery times. Restrict speed if needed."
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
            "Observe all locks, directed starting effort, hold release, actual brake-force decay and first motion on one time base. Check rollback, reversed effort and brake drag. If release is interrupted, restart timing and hold the trace for review.",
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
    link(
        "Supplementary test for interrupted brake release",
        controls + "BRAKE-RELEASE.md",
    )
    page("Service planning and maintenance")
    b.p(
        "All proposals target unattended GoA4 trains for 18 hours a day. Demonstrate safe stopping, rescue, evacuation and remote assistance under power or radio failure. Test gate release and staff response at peak load. Reprice any extra coverage before award."
    )
    b.h("Passenger throughput")
    b.p(
        "Places per train multiplied by departures per hour gives nominal directional capacity. The 276-place reference at 120 seconds gives 8,280 places per hour. The Iraqi studies cost 700 places at 360 seconds, then resize service for demand. Never sum line capacities as unique passenger trips."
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
        "Grow catalogue population 2% annually from 2026 to opening. Test 2.4 journeys daily per person, 80% reach adjusted for destinations, 5% induced travel and 3% visitors (10% regionally). Apply rail share, fare response and 95% collection. No event surge is included."
    )
    b.p(
        "Use 1.25 boardings per journey. Size trains before price losses for four peak hours, eight at 65% and six at 30%. Assume 80% reverse flow. Mean load is 60% of peak, or 100% on a single section. Keep existing service. Check headways, station flows and power."
    )
    b.h("Financial model")
    b.p(
        "For the full networks test 80% works debt, capitalised construction interest, a 15-year buyer annuity and a 20-year second loan with two smaller payments. The starter lines pay interest during construction and start both loans in full at opening. See the separate finance book."
    )
    b.p(
        f"After opening, raise fares, trading income, costs and renewals by {P['inflation']:.0%} annually. Keep trips unchanged. Size rising deposits to cover every indexed bill. Release unused funds at expiry. Discount at 12% nominal and require 1.30 times loan cover."
    )
    b.p(
        "Calculate cost once from the local order. Require delivered bids, preservation of the safety scope and the same replacement schedule. Check fewer trips, full repayments, tax, currency, insurance and delays before bidding."
    )
    b.call(
        "Measure returns on cash investors supply. Include formation, fees, three months of costs, shop stock, six months of peak loan payments and any later calls. Release remaining reserves at expiry. No land sale is assumed."
    )
    b.link(
        "Annual financial records and model documentation",
        "cities/Iraq/Iraqi-Railway-Company/README.md",
    )
    b.link("Planning demand profile", "engineering/city_reports/planning-policy.json")
