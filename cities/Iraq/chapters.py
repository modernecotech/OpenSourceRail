"""Local physical and commercial due diligence for each bid."""

from .book import money, num, price
from .visuals import context
from .basemap import contexts
from .regional import CITIES
from .finance import fare

QUESTIONS = {
    "Amarah": "Compare the busiest proposed interchange with a direct bus connection. Survey bridge approaches and check whether transfers add a second walking barrier.",
    "Baghdad": "Measure airport shift changes, central transfers and suburban demand from Basmaya, Nahrawan and Tajiyat separately. Check the Tigris crossings and approaches before offering a construction date.",
    "Baqubah": "Compare trips concentrated on the longest line against journeys changing at the central transfer points. Test whether short feeders can attract enough paying riders.",
    "Basra": "Test phased opening around the longest high-mileage corridors. Obtain utility relocation and bridge quotations before committing to a citywide construction schedule.",
    "Diwaniyah": "Validate the daily passenger count implied by the trial price. Ask local factories for a complete five-line bid that preserves the full fleet and all safety provisions.",
    "Duhok": "Survey grades and foundation access on the longest route before choosing a propulsion system. Compare the compact network with an accessible feeder service.",
    "Erbil": "Test ordinary commuting demand separately from event trips. Check whether transfer stations can support late trading and safe pedestrian access after the last train.",
    "Fallujah": "Check the proposed bridge approaches and turnbacks against actual peak crossings. Count passengers who would transfer from a shared taxi for a short rail journey.",
    "Hillah": "Protect an accessible interchange with the regional service to Al Hindiyah and Al Kifl. Separate local travel from journeys continuing to the airports.",
    "Karbala": "Separate ordinary demand from pilgrimage peaks. Reserve a route for crowd management and check the walk from the proposed airport interchange to the terminal.",
    "Kirkuk": "Identify the two strongest transfer markets by time of day. Compare the cost of keeping every line open at full frequency against a separately priced staged service.",
    "Kut": "Measure willingness to pay the entry charge on short trips. Test access to both ends of proposed bridge sections before fixing the station catchments.",
    "Mosul": "Prioritise crossing surveys and utility conflicts. Test the cost of each major structure independently before combining the corridors into a single financing request.",
    "Najaf": "Survey airport workers and visitors separately from local riders. Compare through ticketing from Karbala with a timed interchange at the city hub.",
    "Nasiriyah": "Test how much of the passenger market can walk to the railway in summer. Price shade and accessible transfer paths before fixing retail frontage.",
    "Ramadi": "Identify the corridor where rail saves the most door-to-door time. Compare station forecourt space for passenger pick-up with sites proposed for commercial leases.",
    "Samawah": "Measure short-trip demand and the walking penalty at every planned interchange. Verify power availability and depot access before reserving a production site.",
    "Sulaymaniyah": "Survey the steepest approaches and confirm drainage and recovery access. Price any changes to traction duty and braking before selecting the fleet.",
    "Mid-Euphrates": "Offer one linked ticket across three urban systems and two regional lines. Verify terminal access, pilgrimage crowd management and interchange times before fixing either route.",
}


def engineering_pages(b, i, r, a, lines, points, d, results, files):
    n = r["name"]
    from .mobility import plan as service_plan

    schedule = service_plan(r, a["capital_weight"])["service"]
    fleet_by_group = {x["group"]: x["group_fleet"] for x in schedule}
    bag = n == "Baghdad"
    mid = n == "Mid-Euphrates"

    def page(t):
        b.page(n, t)

    b.page(
        n,
        n + "  /  " + ("Regional concession" if mid else "City concession"),
    )
    b.kpis(
        (f"{r['km']:,.1f} km", "Service routes"),
        (str(r["sites"]), "Station sites"),
        (str(a["fleet"]), "Trains incl. spares"),
        (money(a["installed"]), "Cost to build"),
    )
    b.map(lines, points, list(contexts(n, files)), mid)
    b.p(
        (
            "Street detail is limited to Karbala, Hillah and Najaf. Blank areas lack map coverage. Lines are schematic."
            if mid
            else "Coloured lines show proposed routes. Circles mark stops. Grey areas show development."
        )
        + " © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.5,
    )
    b.h("What changes at the proposed demand?")
    b.p(
        f"The bid needs {a['fleet']} trains including spares against {r['fleet']} originally. Allow {money(a['extra_stock'])} for extra trains and {money(a['extra_infrastructure'])} for works and installation. Extra annual cost is {money(a['extra_operations'])}. Verify the allowance for {a['extra_gates']} extra gates.",
        10,
    )

    b.p(QUESTIONS[n])
    b.link(
        "Open the mapped proposal and supporting data",
        (
            "cities/Iraq/Mid-Euphrates/README.md"
            if mid
            else (
                "cities/Baghdad/METROPOLITAN-NETWORK.md"
                if bag
                else f"cities/catalogue/west-asia/Iraq/{n}/README.md"
            )
        ),
    )
    context(b, n, d, files)
    page("Routes, journey times and fleet")
    active = sum(x["active"] for x in lines)
    fleet = fleet_by_group["Connectors"] if mid else a["fleet"]
    km = sum(x["km_year"] for x in lines)
    b.kpis(
        (str(active), "Trains in service"),
        (str(fleet - active), "Reserves"),
        (f"{km/1e6:.2f}m", "Train-km / year"),
    )
    b.table(
        ["Line", "km", "Stops", "Min", "Gap (sec)", "Trains", "Drive"],
        [
            [
                x["code"],
                f"{x['km']:.1f}",
                x["calls"],
                f"{x['minutes']:.1f}",
                num(x["seconds"]),
                x["active"],
                x["drive"],
            ]
            for x in lines
        ],
        [77, 62, 59, 65, 81, 58, 107],
        23,
        10,
        True,
    )
    if mid:
        for x in d["routes"]:
            b.h(x["line"].title() + " line")
            b.p(
                " to ".join(x["stops"])
                + f". End fare {price(fare(len(x['legs_km']))+x['km']*a['km_rate'])}. Distances between stops in kilometres are "
                + ", ".join(f"{k:.1f}" for k in x["legs_km"])
                + "."
            )
        b.p(
            "This page covers the additional regional trains only. The overall budget also includes the three city fleets. Allow eight minutes to turn at each terminal, 55 km/h including stops, 15% reserve and 18 service hours per day."
        )
        b.call(
            f"Allow {fleet} connector trains including spares. Test luggage, transfer walks, power and recovery at these service intervals. Regional travel is drawn from the same pool of journeys as the urban routes."
        )
    else:
        longest = max(lines, key=lambda l: l["km"])
        b.p(
            "Minutes cover one trip or one circuit. The gap is the time between departures. The table counts trains in service. Spare trains appear separately above.",
            10,
        )
        b.h(f"Service review   /   {longest['code']}")
        b.p(
            f"The longest route accounts for {longest['km']/r['km']:.1%} of route length and {longest['km_year']/km:.1%} of annual train-km. A full trip takes {longest['minutes']:.1f} minutes. Check turnback, depot movements and the ability to restore service following a failure."
        )
        if bag:
            b.p(
                "M09, M15 and M16 are the middle, central and outer rings. Four T services cross the city. U01 serves an urban coverage gap. Each train has 700 nominal places. Verify every shorter interval, traction supply, bridge approach and station exit."
            )
        else:
            axle = ", ".join(x["code"] for x in lines if x["drive"] == "Axle")
            b.p(
                f"On {axle}, motors would drive the wheels. On lines marked Launch, equipment at stations would push trains up to speed. Check what each type needs for maintenance, spare parts and rescue."
            )
            b.p(
                f"At {lines[0]['seconds']:.0f} seconds the first line offers {schedule[0]['usable']:,.0f} usable places per hour per direction. The outline assumes 276 places per train.",
                10,
            )
    page("Civil works and station access")
    if bag:
        q = d["civil"]["quantities"]
        b.p(
            "Retain 350.25 km of elevated guideway, with no tunnels. Keep the orbital tracks separate where lines meet. Check the transfer walk and vertical circulation at each shared station."
        )
        b.table(
            ["Construction measure", "Planning quantity"],
            [
                [t, num(q[k])]
                for t, k in [
                    ("Station sites", "station_sites"),
                    ("Line platform packages", "station_line_platform_packages"),
                    ("Shared station sites", "transfer_sites"),
                    ("Standard stock bays", "standard_bays"),
                    ("Standard girder units", "standard_girders"),
                    ("Standard support positions", "standard_support_positions"),
                    ("Standard bearings", "standard_bearings"),
                    ("Loaded beam trips", "loaded_beam_trips"),
                    ("Road delivery comparison trips", "road_day_loaded_beam_trips"),
                ]
            ],
            [320, 189],
        )
        b.h("Which bridges need special designs?")
        b.p(
            "Replace straight stock with the curved and closure families on the actual alignment. About 34.68 km remains subject to geometry or interface holds. River crossings, turnouts and station transitions need individually priced designs."
        )
        b.call(
            "Seek the same rent-free grant for three depots, factories and 28.3 ha of casting yards. Keep the combined land and utility allowance pending separation."
        )
    elif mid:
        b.p(
            "Replace the three city proposals with one concession. Keep their access networks and add two regional services, sharing passenger hubs at Karbala and Najaf. Hilla provides the eastern urban connection."
        )
        b.table(
            ["Component", "Route km", "Bid scope", "Fleet"],
            [
                [
                    k,
                    f"{results[k,'central']['km']:.1f}",
                    "Urban",
                    fleet_by_group[k],
                ]
                for k in CITIES
            ]
            + [
                [
                    "Connectors",
                    f"{d['km']:.1f}",
                    "Regional",
                    fleet_by_group["Connectors"],
                ]
            ],
            [159, 100, 165, 85],
        )
        b.h("Where do the regional trains stop?")
        b.p(
            "Allow twin elevated track, nine line platform packages at seven locations, station transfer works and one depot. Three existing hubs leave four additional commercial sites. Airport access depends on terminal agreements and secure pedestrian routes."
        )
        b.p(
            "Geometry uses city centroids, two town points and two airport search areas. Each straight-line distance carries 20% extra for alignment. Terrain, canals, bridges and land parcels remain unverified."
        )
        b.call(
            "Protect the Karbala airport approach and the connection to the existing Najaf airport. Resolve the terminal doors and a walking route for each before setting journey times."
        )
        b.link(
            "Iraq National Investment Commission  /  Airport corridor",
            "https://investpromo.gov.iq/wp-content/uploads/2024/03/1.-Najaf-Karbala-Rev.-8.2.2024.pdf",
        )
    else:
        q = d["delivery"]["civil_quantities"]
        res = d["delivery"]["resources"]
        b.kpis(
            (num(q["span_count"]), "Spans"),
            (num(q["independent_supports"]), "Supports"),
            (num(res["boarding_edges"]), "Boarding edges"),
        )
        b.table(
            ["Construction class", "Route km", "Share"],
            [
                [k.replace("-", " ").title(), f"{v/1000:.2f}", f"{v/q['route_m']:.1%}"]
                for k, v in q["class_route_m"].items()
            ],
            [229, 140, 140],
        )
        b.table(
            ["Site or track item", "Quantity"],
            [
                ["Running and station track", f"{q['track_m']/1000:,.1f} km"],
                ["Rail stock", f"{q['rail_kg']/1000:,.0f} tonnes"],
                ["Fastener sets", num(q["fastener_sets"])],
                [
                    "Bridge runs / grade crossings",
                    f"{q['bridge_runs']} / {q['at_grade_crossing_packages']}",
                ],
                [
                    "Line platform groups / access sites",
                    f"{res['line_stop_records']} / {r['sites']}",
                ],
                ["Interchange records", res["interchanges"]],
            ],
            [320, 189],
            23,
        )
        longest = max(q["runs"], key=lambda x: x["length_m"])
        b.h("First field checks")
        b.p(
            f"Walk the longest continuous civil segment on {longest['line_id']}. Its {longest['class']} section covers {longest['length_m']/1000:.2f} km. Record support access, utilities, ground conditions and emergency routes before accepting the span schedule."
        )
        b.call(
            f"At central prices, free land use reduces costs by {money(r['base']['land_saved'])} including indirect effects. Cover depots, workshops, factories and yards in the same grant. Confirm access and utility obligations."
        )
    page("Manufacture, staffing and power")
    if mid:
        x = d["increment"]
        b.h("Additional regional assets")
        b.p(
            "Request rent-free factory sites, yards and the regional depot in the same grant as the three city networks. The original allowance covers 40 six-car trains. Reprice the revised fleet with luggage provision and step-free interchange. Confirm propulsion, depot access and train rescue before ordering."
        )
        b.table(
            ["Original connector cost", "Low", "Central", "High"],
            [
                [label, *[money(x[k][v]) for k in ("low", "base", "high")]]
                for label, v in [
                    ("Capital before UK uplift", "capital"),
                    ("Equipment and advice", "package"),
                    ("Annual operations", "opex"),
                ]
            ],
            [197, 104, 104, 104],
        )
        b.p(
            "The base allows $18m/km, $18m per line platform package, $9m per train and $100m for the depot. Add 10% design and 20% risk on direct costs. Test the power and signalling scope within these rates."
        )
        b.h("Operating responsibility")
        b.p(
            f"The regional allowance prices {km/1e6:.2f} million train-km at $9 each plus 1.5% of infrastructure annually. Energy and crew costs stay bundled. Obtain a separate traction profile, electricity tariff and maintenance roster before tender."
        )
        b.call(
            "Reserve 10% of infrastructure for year 15, a fleet replacement for year 25 and a 3% exit provision in operating year 30. The urban systems retain their own renewal events."
        )
    elif bag:
        p = d["cost"]["power"]
        b.kpis(
            (num(6 * a["fleet"]), "Cars"),
            (str(p["nominal_supply_sites"]), "Original grid sites"),
            (f"{p['annual_grid_gwh']:.1f}", "Original GWh"),
        )
        b.table(
            ["Original low estimate before automation", "USD millions"],
            [
                [k.replace("_", " ").title(), money(v)]
                for k, v in d["cost"]["cost_cases"]["low"][
                    "annual_operations_usd_m"
                ].items()
            ],
            [340, 169],
        )
        b.h("How to organise construction")
        b.p(
            "Plan eight concurrent casting yards, 128 mould positions and three active paired launcher crews in the standard-stock case. Obtain cycle records for release strength, survey, handling and closure work. Keep road options for sections without continuous launch access."
        )
        b.p(
            "The standard deck comparison reaches handover day 2,612. The concession model allows nine construction years. Confirm special structures and integrated testing before relying on that date."
        )
        b.call(
            f"Original energy averages {p['operating_mean_grid_mw']:.1f} MW over operating hours. The model transfers {p['grid_kwh_per_train_km_allowance']:.2f} kWh/train-km from a protected-conductor comparison. Check hourly peaks and failed feeds separately."
        )
    else:
        f = d["delivery"]["factory_quantities"]
        w = {v["domain"]: v for v in d["workforce"] if v["case"] == "base"}
        e = d["energy"]["priced_supply_scenarios"]["cases"]["base"]
        b.kpis(
            (num(6 * a["fleet"]), "Cars"),
            (num(f["committed_spans"]), "Span programme"),
            (num(f["assembly_bays"][1]), "Original bays"),
        )
        b.table(
            ["Original factory plan", "Central allowance"],
            [
                ["Vehicle floor", num(f["vehicle_floor_m2"][1]) + " m²"],
                [
                    "Precast shop / yard",
                    f"{num(f['precast_floor_m2'][1])} / {num(f['precast_yard_m2'][1])} m²",
                ],
                [
                    "Depot area",
                    num(d["delivery"]["resources"]["depot_area_m2"]) + " m²",
                ],
                [
                    "Vehicle workshop staff floor, two shifts",
                    num(f["two_shift_employee_floor"][1]),
                ],
                ["Civil field hours", num(w["civil-field"]["paid_person_hours"])],
                [
                    "Earlier central staffing per shift (comparison)",
                    num(w["operations"]["positions_per_shift"]),
                ],
            ],
            [330, 179],
            23,
        )
        b.h("Electricity at the original planning assumptions")
        b.table(
            ["Supply account", "GWh / year"],
            [
                [label, f"{e[k]/1e6:,.2f}"]
                for label, k in [
                    ("Traction", "traction_grid_kwh"),
                    ("Active vehicle auxiliaries", "active_vehicle_aux_grid_kwh"),
                    ("Spare vehicle auxiliaries", "reserve_vehicle_aux_grid_kwh"),
                    ("Station and depot", "station_and_depot_kwh"),
                    ("Total", "total_grid_kwh"),
                ]
            ],
            [330, 179],
            22,
        )
        b.p(
            f"At ${e['electricity_usd_per_kwh']:.3f}/kWh the electricity allowance is {money(e['annual_cost_usd']/1e6)} a year, in the central operating estimate. Reprice power for the bid. Verify utility capacity at the busiest station and the reserve fleet charging plan."
        )
        b.call(
            f"Test the {f['production_years']}-year production assumption with mould release, shifts and supplier lead times. Staff figures cover declared positions only."
        )
