"""Local plans, one service account and a like-for-like civil comparison."""

from .book import money, num
from .basemap import contexts
from .capital import land
from .survey import REGION
from .evaluation import folder
from .inputs import ROOT
from .visuals import bar_rows


def engineering_pages(b, i, r, a, lines, points, d, results, files, plan):
    n = r["name"]
    mid = n == REGION
    title = "Central Euphrates" if mid else n
    g = d["geography"]
    case = g["cases"]["extended"]
    s = d["systems"]
    q = s["quantities"]
    access = case["access"]
    net = case["net"]
    base = d["costs"]["extended"]
    other = d["costs"]["raised"]
    p = s["programme"]
    power = s["power"]

    def page(t):
        b.page(title, t)

    def link(text, path):
        b.link(text, str((folder(n) / path).relative_to(ROOT)))

    def km(m):
        return f"{m/1000:,.1f} km"

    page(
        "Three cities and their villages"
        if mid
        else title + "   /   Where the trains would run"
    )
    b.kpis(
        (f"{r['km']:,.1f} km", "Route length"),
        (str(r["sites"]), "Station sites"),
        (str(a["fleet"]), "Trains incl. spares"),
        (money(a["installed"]), "Cost to build"),
    )
    b.map(d, list(contexts(n, files)))
    b.p(
        "Circles show stops. Larger circles mark transfers. Grey areas show development. Map data © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.5,
    )
    b.h(
        "A direct train between every pair of centres"
        if mid
        else "Which journeys would this make easier?"
    )
    if mid:
        b.p(
            "E1 runs through Karbala, Al Hindiyah and Abu Gharaq to Hillah. E2 continues from Hillah through Al Kifl and Kufa to Najaf. E3 serves both airport approaches between Karbala and Najaf. These local trains serve the villages along the way. One ticket covers changes.",
            11,
        )
    elif n == "Baghdad":
        b.p(
            "Four cross-river trunks meet three orbital lines. Keep the airport and neighbourhood service, then extend six ends towards towns such as Abu Ghraib, Sab al Bor, Husseinia and Al Iskandariyah. Check river approaches and the revised airport forecourt first.",
            11,
        )
    else:
        names = [
            s["name"]
            for k, s in net["stations"].items()
            if k.startswith(("n", "w")) and s["name"].isascii()
        ]
        direct = ", ".join(dict.fromkeys(names[:4]))
        b.p(
            f"One service can take a passenger from the outer districts into {title}. Test direct station access around {direct or 'the outer terminals'}. Arrange feeder buses and safe crossings where the main roads separate homes from the railway.",
            11,
        )
    b.p(
        f"The 1,300 m street walk reaches about {num(access['people'])} residents and {num(access['near'])} mapped destinations. Within 800 m it reaches {num(access['people_800m'])} residents. Confirm entrances on foot.",
        10,
    )
    link("Open the larger annotated plan and the station register", "README.md")

    page("Where the tracks can come down to ground")
    b.map(d, civil=True)
    b.p(
        "Green shows exclusive fenced track. Blue includes river crossings and congested approaches. Orange marks the ramps. Map data © OpenStreetMap contributors.",
        9.5,
    )
    b.kpis(
        (km(q["ground_m"]), "Ground level"),
        (km(q["ramp_m"]), "Ramps"),
        (km(q["elevated_m"]), "Viaduct"),
    )
    b.p(
        f"Of {km(q['suburban_m'])} outside the urban boundary, the study brings {km(q['ground_m'])} to ground. It allows {q['ramps']} slopes, each 500 m long, and keeps the platforms clear of them. The remaining stretches retain structures where streets, water or buildings restrict access.",
        10.8,
    )
    b.p(
        f"Survey {q['mapped_crossings']} groups of crossings. Protect every public route with a bridge, underpass or agreed diversion. Include fencing, flood drainage, electronic intrusion warnings and rescue gates. No public level crossings are proposed.",
        10.8,
    )
    link("Review each change in level by line and distance", "guideway.csv")

    page("Routes, journey times and fleet")
    b.p(
        "Times include stops from end to end or around a loop. Allow 180 seconds to reverse at terminals. The gap between trains in each direction depends on the busiest section. The charge test allows 70% power and six lost seconds per connection.",
        11,
    )
    b.table(
        [
            "Line",
            "Calls",
            "km",
            "Stop (s)",
            "Minutes",
            "Gap (s)",
            "Active trains",
            "m km / yr",
        ],
        [
            [
                l["code"],
                str(l["calls"]),
                f"{l['km']:.1f}",
                str(power["lines"][l["code"]]["dwell_s"]),
                f"{l['minutes']:.0f}",
                f"{l['seconds']:.0f}",
                str(l["active"]),
                f"{l['km_year']/1e6:.2f}",
            ]
            for l in lines
        ],
        [51, 52, 54, 62, 69, 62, 84, 75],
        21,
        9.5,
        True,
    )
    b.p(
        f"Plan {a['active_trains']} trains in service and {a['fleet']-a['active_trains']} for reserve and maintenance. Annual running totals {a['annual_train_km']/1e6:.1f} million train-km. Test all-day running, terminal reversals, rescue and step-free passenger connections before promising these times.",
        10.5,
    )
    if mid:
        b.h("A local journey on a through train")
        link(
            "Follow E1, E2 and E3 in travel order and see every interchange",
            "through-services.svg",
        )
        b.p(
            "Board E2 in Nahi al Bandar for Kufa or Hillah. A passenger can stay aboard to reach either city centre. At Najaf, change to E3 for the airport without paying the entry fee again. The plan includes the three urban networks once and replaces their separate bids.",
            10.7,
        )
        b.p(
            "Budget 581 m of new access at Raghliyah and 199 m at Nahi al Bandar. The Karbala Airport approach needs about 1.5 km of accessible path to Terminal A. Najaf needs about 173 m to the departure hall. Confirm all four with local authorities.",
            10.4,
        )
    else:
        core = d["costs"]["core"]
        b.h("What the outer services add")
        b.p(
            f"Keeping the shorter core would serve {core['stations']} stations over {core['route_km']:.1f} km. Extending the services adds {r['km']-core['route_km']:.1f} km and reaches about {num(access['people']-core['people'])} additional residents on the street model. At six-minute intervals the fleet changes from {core['fleet']} to {base['fleet']} trains.",
            11,
        )
        b.p(
            f"Compared with the earlier city plan, {len(g['detail']['added_walks'])} named places gain walking access and {len(g['detail']['lost_walks'])} lose it. Verify displaced walks and bus alternatives before committing to a route.",
            10.7,
        )
    b.p(
        f"The busiest line needs {a['max_tph']:.0f} trains an hour. When more people travel to clusters of shops and services, the peak is {results[n,'matched concentrated']['max_tph']:.0f}. Above 30, revisit the service plan.",
        10.3,
    )
    link(
        "See which stations a passenger can reach and how many changes are needed",
        "settlements.csv",
    )

    page("How much does ground-level track save?")
    saving = d["savings"]["optimised"]
    cap = base["installed"]["optimised"]
    b.p(
        "First compare the same routes, stations and six-minute service. Both prices include trains, depots, grid connections, control systems, design, tests and risk allowances. All figures are in millions of 2026 US dollars.",
        11,
    )
    b.table(
        [
            "Cost basis",
            "All elevated",
            "Mixed levels",
            "Saving",
            "30-year saving",
        ],
        [
            [
                k.title(),
                money(other["installed"][k]),
                money(base["installed"][k]),
                money(row["installed_usd_m"]),
                money(row["present_usd_m"]),
            ]
            for k, row in d["savings"].items()
        ],
        [130, 98, 95, 86, 100],
        25,
        10,
    )
    b.p(
        f"The estimated saving is {money(saving['per_ground_km_usd_m'])} per kilometre brought to ground, or {saving['installed_usd_m']/other['installed']['optimised']:.1%} of the complete elevated railway. The 30-year column includes maintenance and renewals at a 4% real discount rate. Negative savings mean an extra cost.",
        10.5,
    )
    b.h("What the engineering estimate buys")
    c = s["cost_cases"]["optimised"]
    direct = c["direct_scope_usd_m"]
    civil = sum(
        v
        for k, v in direct.items()
        if k
        in (
            "elevated_civil",
            "special_bridge_increment",
            "special_beam_increment",
            "interline_grade_separation",
            "minor_water_supports",
            "transitions",
            "formation_earth",
            "ground_slab",
            "fence_drain",
            "intrusion_rescue",
            "grade_separation",
            "culverts",
            "common_retained",
            "village_airport_paths",
        )
    )
    fixed = direct["stations_access"]
    rolling = direct["vehicles"]
    bar_rows(
        b,
        [
            ("Structures, surface and paths", civil),
            ("Stations and public access", fixed),
            ("Trains", rolling),
            (
                "Track, power and other works",
                c["direct_total_usd_m"] - civil - fixed - rolling,
            ),
            ("Design, testing and risk", cap - c["direct_total_usd_m"]),
        ],
        step=22,
    )
    b.p(
        f"Retain equipment, exits and accessible entrances at {q['ground_sites']} surface stations. With full station rates, the saving is {money(saving['no_station_credit_usd_m'])}. With common civil costs also unchanged it is {money(saving['full_common_and_stations_usd_m'])}.",
        10.5,
    )
    stock = plan["series"]
    if stock["configuration"] != a["stock_configuration"]:
        raise ValueError("Bid and factory configuration differ")
    bid = plan["installed"]["optimised"]["direct_scope_usd_m"]
    b.h("Direct orders at the proposed timetable")
    b.table(
        ["Before shared costs", "Order", "Included in works"],
        [
            [
                "Stations with access",
                f"{r['sites']} sites",
                money(bid["stations_access"]),
            ],
            [
                "Trains with spares",
                f"{a['fleet']} six-car sets",
                money(bid["vehicles"]),
            ],
            [
                "Depots and control",
                f"{stock['maintenance_bays']} repair bays",
                money(bid["depots_control"]),
            ],
            [
                "Factory, tools and rescue",
                f"{num(stock['vehicle_floor_m2'])} m² hall",
                money(bid["tooling_recovery"] + bid["factory_completion"]),
            ],
        ],
        [208, 147, 154],
        18.5,
        9.8,
    )
    b.call(
        f"At the costed six-minute service the whole line averages {money(cap/r['km'])} per route-km. The investor case then changes the timetable, prices and commercial scope. Obtain comparable contractor quotations."
    )
    link("Inspect the full register of streets and railway crossings", "crossings.csv")

    page("Land, production and power")
    parcels = land(n, a)
    b.p(
        f"Ask the authority for the right of way, station access and production sites under the same 35-year land grant. Retain funding for site works, utilities, relocation and environmental remedies. Industrial land cannot be sold under this proposal.",
        11,
    )
    b.table(
        ["Land to secure", "Indicative quantity", "How to check it"],
        [
            [
                "Ground corridor",
                num(parcels["ground_strip_m2"]) + " m²",
                "18 m strip plus local access",
            ],
            [
                f"Depots and workshops ({parcels['depots']})",
                num(parcels["depot_m2"]) + " m²",
                "Stabling, bays and circulation",
            ],
            [
                "Future depot envelope",
                num(parcels["reserved_depot_m2"]) + " m²",
                "Hold land for twice the fleet",
            ],
            [
                "Solar generation",
                f"{parcels['solar_m2']/10000:,.1f} ha",
                "Roof and grant areas, shade",
            ],
            [
                "Train works with growth",
                num(parcels["factory_plot_m2"]) + " m²",
                str(parcels["assembly_bays"]) + " parallel assembly bays",
            ],
            [
                "Precast and handling yards",
                num(parcels["precast_yard_m2"]) + " m²",
                str(p["concurrent_yard_sites"]) + " concurrent sites",
            ],
            [
                "Station and shop access",
                str(q["station_sites"]) + " sites",
                "Plot limits and fire access",
            ],
        ],
        [166, 125, 218],
        22,
        10,
    )
    site = stock["works"]["site"]
    b.h("How Iraqi suppliers could deliver")
    b.p(
        f"Allow {q['budget_girders']:,} girders and {q['bearings']:,} bearings. Use common moulds and gauges. Check {q['special_bays']:,} short or curved spans and {q['reserved_bays']:,} provisional pairs before placing orders. The trial allows {p['concurrent_moulds']} moulds and {s['workforce']['paid_deck_and_casting_hours']:,.0f} paid hours for erection and casting. The last deck is scheduled for day {base['stock_days']:,.0f}.",
        10.8,
    )
    b.p(
        f"Size {num(stock['vehicle_floor_m2'])} m² indoors for {stock['capacity_sets']} sets. Reserve {site['storage_cars']} car kits, {site['storage_sets']} dispatch spaces and a {site['installed_mva']:.0f} MVA feed. Allow {money(a['factory_m'])} for the works. Prove car handling and a transformer outage at {site['estimated_peak_kw']/1000:.1f} MW.",
        10.8,
    )
    b.p(
        f"The financing plan allows {a['build']} years including at least six months for fit-out and trials after the standard deck. Allow {num(stock['direct_hours'])} hours for train assembly and up to {p['haul_vehicles']} haul vehicles for beams. Quote drivers, lifts, plant hire and standby inside each package. Test earlier openings against access, commissioning and cash calls.",
        10.5,
    )
    b.h("Power and service changes")
    b.p(
        f"Charge 2.4 MWh batteries at {power['nominal_supply_sites']} stops. At bid frequency, {a['pv_mwp']:,.1f} MWp solar and {a['stationary_mwh']:,.1f} MWh of storage meet {a['solar_fraction']:.1%} of {a['electricity_gwh']:,.1f} GWh per year. Buy {a['imported_gwh']:,.1f} GWh. Renew packs every {a['battery_replacement']} years. Prove hot-weather duty and loss of supply.",
        10.6,
    )
    b.p(
        f"Build civil works, trains, stations and power together. Budget double basic construction pay plus 10% retention. After credits, add {money(a['field_pay_m'])} labour and {money(a['vehicle_transfer_m'])} for car delivery. Fund station minibuses at {money(a['minibus_m'])} annually.",
        10.5,
    )
    link("See service, equipment and construction quantities", "README.md")
