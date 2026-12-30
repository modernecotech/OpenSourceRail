"""Publish journey, construction and comparison registers for each candidate."""

import csv, io, json, os
from pathlib import Path
from .survey import ROOT, HERE, WORK, REGION, NAMES, PARAM
from .evaluation import folder, source
from .cartography import segments, svg, passenger_svg, stop_duties

COMPANY = HERE / "Iraqi-Railway-Company"
HUBS = {"K": "Karbala", "H": "Hillah", "N": "Najaf"}


def csv_data(rows, fields=None):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue()


def register(d):
    e = d["geography"]["cases"]["extended"]
    net = e["net"]
    duty = stop_duties(d)
    stops = []
    crossings = []
    junctions = []
    roads = []
    features = []
    for k, run, xy in segments(d):
        row = dict(
            line=k,
            kind=run["kind"],
            from_m=round(run["start_m"], 3),
            to_m=round(run["end_m"], 3),
        )
        roads.append(row)
        features.append(
            dict(
                type="Feature",
                properties=row,
                geometry=dict(
                    type="LineString",
                    coordinates=[[round(x, 8), round(y, 8)] for x, y in xy],
                ),
            )
        )
    for code, line in net["lines"].items():
        p = e["profile"][code]
        for j, key in enumerate(line["station_ids"]):
            s = net["stations"][key]
            stops.append(
                dict(
                    line=code,
                    sequence=j + 1,
                    id=key,
                    name=s["name"],
                    km=round(line["station_chainage_km"][key], 6),
                    longitude=round(s["coordinates"][0], 8),
                    latitude=round(s["coordinates"][1], 8),
                    level="ground" if key in p["ground_sites"] else "elevated",
                    services=" ".join(s["lines"]),
                    **duty[key][code],
                )
            )
        for x in p["flyovers"]:
            junctions.append(
                dict(
                    line=code,
                    at_m=round(x["at_m"], 3),
                    other_line=x["other"],
                    counted=int(x["charge"]),
                )
            )
        for c in p["crossings"]:
            crossings.append(
                dict(
                    line=code,
                    at_m=round(c["at_m"], 3),
                    packages=c["packages"],
                    type=" ".join(c["tags"]),
                    sources=" ".join(map(str, c["features"])),
                )
            )
    for key, s in net["stations"].items():
        features.append(
            dict(
                type="Feature",
                properties=dict(
                    id=key, name=s["name"], lines=s["lines"], operations=duty[key]
                ),
                geometry=dict(type="Point", coordinates=s["coordinates"]),
            )
        )
    settlements = []
    for item in e["access"]["settlements"]:
        x = {k: item[k] for k in ("osm", "name", "local", "kind", "walk_m")}
        for k, changes in item["changes"].items():
            x["changes_to_" + HUBS.get(k, k)] = changes if changes is not None else ">2"
        settlements.append(
            dict(
                x,
                longitude=item["coordinates"][0],
                latitude=item["coordinates"][1],
                lines=" ".join(item["direct"]),
            )
        )
    return {
        "stations.csv": csv_data(stops),
        "settlements.csv": csv_data(settlements),
        "crossings.csv": csv_data(
            crossings, ("line", "at_m", "packages", "type", "sources")
        ),
        "interline.csv": csv_data(junctions, ("line", "at_m", "other_line", "counted")),
        "guideway.csv": csv_data(roads),
        "network.geojson": json.dumps(
            dict(type="FeatureCollection", name=d["name"], features=features),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
    }


def summary(d):
    s = d["systems"]
    q = s["quantities"]
    c = d["costs"]
    e = c["extended"]
    a = d["geography"]["cases"]["extended"]["access"]
    p = s["programme"]
    return dict(
        network=d["name"],
        candidate=s["candidate_id"],
        study_id=d["study_id"],
        services=e["lines"],
        stations=e["stations"],
        route_km=e["route_km"],
        suburban_km=q["suburban_m"] / 1000,
        ground_km=q["ground_m"] / 1000,
        ramp_km=q["ramp_m"] / 1000,
        elevated_km=q["elevated_m"] / 1000,
        ground_stations=q["ground_sites"],
        crossing_groups=q["mapped_crossings"],
        crossing_packages=q["access_packages"],
        bridges=q["major_bridges"],
        flyovers=q["flyovers"],
        budget_girders=q["budget_girders"],
        bearings=q["bearings"],
        support_positions=q["support_positions"],
        held_bays=q["held_bays"],
        reserved_bays=q["reserved_bays"],
        fleet=e["fleet"],
        cars=e["cars"],
        train_km=e["train_km"],
        supply_sites=e["supply"],
        gwh=s["power"]["annual_grid_gwh"],
        electricity_gwh=s["power"]["annual_load_gwh"],
        solar_fraction=s["power"]["solar_fraction"],
        solar_mwp=s["power"]["pv_mwp"],
        buffer_mwh=s["power"]["stationary_mwh"],
        pv_land_m2=s["power"]["area_m2"],
        cycle_renewal_years=s["power"]["traction_years"],
        battery_train=s["power"]["train"]["revision"],
        special_bays=q["special_bays"],
        yard_ha=p["concurrent_yard_area_ha"],
        deck_days=e["stock_days"],
        walk_people=a["people"],
        walk_800m=a["people_800m"],
        places=len(a["settlements"]),
        destinations=a["near"],
        mixed_optimised_usd_m=e["installed"]["optimised"],
        raised_optimised_usd_m=c["raised"]["installed"]["optimised"],
        mixed_usd_m_per_route_km=e["installed"]["optimised"] / e["route_km"],
        **{
            "saving_" + k + "_usd_m": x["installed_usd_m"]
            for k, x in d["savings"].items()
        },
        **{
            "whole_life_" + k + "_saving_usd_m": x["present_usd_m"]
            for k, x in d["savings"].items()
        },
        uncut_optimised_saving_usd_m=d["savings"]["optimised"][
            "full_common_and_stations_usd_m"
        ],
    )


def note(d):
    n = d["name"]
    row = summary(d)
    g = d["geography"]
    e = g["cases"]["extended"]
    a = e["access"]
    s = d["systems"]
    q = s["quantities"]
    title = "Central Euphrates" if n == REGION else n

    def rel(p):
        return Path(os.path.relpath(p, folder(n))).as_posix()

    from .book import FIRST_CITY_PAGE, CITY_PAGES

    start = FIRST_CITY_PAGE + CITY_PAGES * NAMES.index(n)
    ref = rel(HERE / "METROPOLITAN.md")
    planning = rel(ROOT / "docs/workbench/planning/index.html")
    compare = (
        "Compare the three city outlines in the planning workspace. "
        + " · ".join(f"[{c}]({planning}?city={c.lower()})" for c in HUBS.values())
        if n == REGION
        else f"[Planning workspace]({planning}?city={n.lower()}) for the reference city outline. The map below shows the enlarged concession."
    )
    out = [
        f"# {title} railway proposal",
        "",
        f"[Independent study, pages {start}–{start+CITY_PAGES-1}]({rel(COMPANY/'Investment-plan.pdf')}#page={start}) · [How the estimates work]({ref}) · [Iraq plans]({rel(HERE/'README.md')})",
        "",
        compare,
        "",
        f"Study {row['services']} services with {row['stations']} stations on {row['route_km']:.1f} km of double track. The proposed railway uses {row['ground_km']:.1f} km of fenced ground-level track, {row['ramp_km']:.1f} km of approaches and {row['elevated_km']:.1f} km of viaduct. There are no tunnels or public level crossings in the proposal.",
        "",
    ]
    if n == REGION:
        out.extend(
            [
                "## One ticket from the neighbourhood to the next city",
                "",
                "Karbala, Hillah (Hilla) and Najaf would share one concession, fare system, fleet and control plan. Three pairs of local services join end to end. A passenger boarding in a village can stay on the same train into either city centre. The orbital lines and neighbourhood services meet the through trains at shared stations. One entry fee covers a linked journey, including changes.",
                "",
                "![Regional through trains and changes](through-services.svg)",
                "",
                "| Through service | Where it runs | City services joined |",
                "| --- | --- | --- |",
                "| E1 | West Karbala, Karbala centre, Al Hindiyah, Rashwah, Sadah al Qazawinah, Raghliyah, Abu Gharaq, Hillah centre and Al Midhatiya | K1 and H1 |",
                "| E2 | Al Mahawil, Hillah centre, As Sinaah, An Najmah, Al Kifl, Nahi al Bandar, Dabun, Kufa, Najaf centre and Najaf West | H2 and N1 |",
                "| E3 | Northwest Karbala, Karbala centre, Karbala South, the airport approach, Ghadeer Village, Najaf centre and Najaf Airport | K2 and N2 |",
                "",
                "This option replaces the three city bids. It includes every station in each of those networks. The regional price comes from the continuous railway, without adding the separate concessions. [Routes and calls](network.json) · [Through services and stations for GIS](connections.geojson) · [Planning inputs](design.toml)",
                "",
            ]
        )
    if n == REGION:
        other = d["costs"]
        active = other["extended"]
        villages = other["villages"]
        delta = active["installed"]["optimised"] - villages["installed"]["optimised"]
        out += [
            "### Choosing stops along the connecting sections",
            "",
            f"Moving three intermediate platforms and adding E1-W01 on the Hindiyah approach and E2-W06 on the Dabun approach brings {active['people']-villages['people']:,.0f} more residents within walking distance than the first village layout. At six-minute intervals the estimated extra cost is USD {delta:.1f}m with {active['fleet']} trainsets. End-to-end time increases by {(active['one_way_s']['E1']-villages['one_way_s']['E1'])/60:.1f} minute on E1 and {(active['one_way_s']['E2']-villages['one_way_s']['E2'])/60:.1f} minute on E2.",
            "",
            f"The alternative with six extra stops reaches {other['infill']['people']:,.0f} residents. Its E2 trace has a sampled minimum radius of {other['infill']['radius_m']['E2']:.1f} m, below the preliminary {PARAM['alignment']['target_radius_m']} m target. Check the alternatives below before selecting sites. Some residents reached by the direct links lose walking access where the railway diverts towards villages. Test feeder services on these sections.",
            "",
        ]
    if n == "Baghdad":
        out += [
            "[Phase 1 investment decision](../../Iraq/Iraqi-Railway-Company/Investor-brief.pdf) · [M09 and T03 survey sections](../../Iraq/First-lines/README.md)",
            "",
            "Keep all eight lines. [Phase 1](../../Iraq/Baghdad-stages/README.md) connects the airport forecourt and Nahrawan on T01, Basmaya on T02 and Abu Ghraib on T03 via M09. Protect M15, M16, T04 and U01 for the full network. The city figures here include the four opening lines. Compare the same urban core with six longer ends on three routes. Some platforms move to reach streets or clear mapped restrictions. Survey the revised airport forecourt and every shared station.",
            "",
        ]
    out += [
        f"![{title} route and civil plan](network.svg)",
        "",
        "[Zoomable plan](network.svg) · [GIS lines and stations](network.geojson) · [Stops and charging times](stations.csv) · [Settlements and changes](settlements.csv) · [Guideway lengths](guideway.csv) · [Protection at crossings](crossings.csv) · [Rail crossings](interline.csv)",
        "",
        "## Where passengers can board",
        "",
        f"The street model places approximately {a['people']:,.0f} residents, {a['near']:,} mapped destinations and {len(a['settlements'])} named places within a {PARAM['access']['walk_m']:,} m walk. The shorter 800 m test reaches {a['people_800m']:,.0f} residents. These are potential origins and destinations. Daily sales depend on fares, journey times, competing modes and safe access to platforms.",
        "",
    ]
    if g["source"]:
        prior = g["source"]
        added = g["detail"]["added_walks"]
        lost = g["detail"]["lost_walks"]
        out += [
            f"The comparison layout covers {prior['route_km']:.1f} km and reaches {prior['reach']['people']:,.0f} people on the same streets. The new plan adds {len(added)} named places to walking coverage and loses {len(lost)}. Review lost walks with local bus operators before choosing a route.",
            "",
        ]
    missing = g["targets"].keys() - a["settlement_walk_m"].keys()
    if missing:
        out += [
            "Target places without a verified map walk include "
            + ", ".join(g["targets"][k] for k in sorted(missing))
            + ". Survey new paths, alternative entrances and feeder services before relying on this traffic.",
            "",
        ]
    for r in g["detail"].get("extends", []):
        reason = r.get("hold")
        out.append(
            f"- {r['line']} towards {', '.join(r['places'])} ({reason.lower() if reason else format(r['km'],'.1f')+' additional km'})."
        )
    if g["detail"].get("extends"):
        out.append("")
    paths = [x for p in e["profile"].values() for x in p.get("paths", [])]
    if paths:
        out.extend(
            [
                "Allow the following additional step-free paths. The distances budget for a detour beyond the straight-line gap. Airport stops are on the public approach. Confirm the route to each terminal with the airport operator.",
                "",
            ]
        )
        out.extend(
            f"- From {x['label']} station to {x['destination']} the plan shows a {x['gap_m']:,.0f} m gap with {x['budget_m']:,} m in the budget."
            for x in paths
        )
        out.append("")
    out += [
        "## Service and cost comparison",
        "",
        "All costs use the same optimised production rates in 2026 USD. Every row uses a six-minute service in each direction for 18 hours a day. Trains have six cars and a provisional capacity of 700 people. Each loop runs both ways. The investor proposal separately prices higher frequencies, additional trains and the costs of opening the business.",
        "",
        "| Route | Calls | One way or loop (km) | Ground (km) | Stop (s) | Minutes | Trains in use |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for k, x in s["service"]["rolling_stock_lines"].items():
        ground = sum(
            r["end_m"] - r["start_m"]
            for r in e["profile"][k]["runs"]
            if r["kind"] == "ground"
        )
        out.append(
            f"| {k} | {x['station_calls']} | {x['route_km']:.2f} | {ground/1000:.2f} | {x['dwell_s']} | {x['one_direction_running_and_dwell_s']/60:.1f} | {x['active_trainsets']} |"
        )
    out += [
        "",
        "| Layout | Routes | km | Sites | Residents in reach | Trains incl. spares | Installed ($m) | 30-year present cost ($m) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, c in d["costs"].items():
        title = {
            "extended": "Proposed",
            "raised": "Same railway elevated",
            "through": "Direct links without village waypoints",
            "villages": "Named village stops",
            "relocated": "Three platforms moved",
            "infill": "Six extra stops, curve review",
            "core": "Shorter core",
        }.get(key, key.replace("-", " ").title())
        out.append(
            f"| {title} | {c['lines']} | {c['route_km']:.1f} | {c['stations']} | {c['people']:,.0f} | {c['fleet']} | {c['installed']['optimised']:,.1f} | {c['whole_life']['optimised']:,.1f} |"
        )
    out += [
        "",
        "Compare the proposed railway with the same railway elevated to isolate the effect of elevation. Other layouts serve different places. A positive saving is a reduction against the elevated control. Negative values mean the ground option costs more. All figures are 2026 USD millions.",
        "",
        "| Cost basis | Proposed | Elevated | Saving | Saving with full station rates | 30-year saving |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for k, v in d["savings"].items():
        out.append(
            f"| {k.title()} | {d['costs']['extended']['installed'][k]:,.1f} | {d['costs']['raised']['installed'][k]:,.1f} | {v['installed_usd_m']:,.1f} | {v['no_station_credit_usd_m']:,.1f} | {v['present_usd_m']:,.1f} |"
        )
    out += [
        "",
        f"Keeping the full station and unsplit common civil allowances changes the estimated saving to USD {row['uncut_optimised_saving_usd_m']:,.1f}m. Verify each item with priced quantities.",
        "",
        "## Making the railway in Iraq",
        "",
        f"Budget for {q['budget_girders']:,} girders in {q['budget_bays']:,} spans on both tracks. These include {q['special_bays']:,} short or curved spans and {q['reserved_bays']:,} provisional pairs at unresolved interfaces. Check {q['held_bays']:,} spans in total including the boundaries of surface work. Allow {q['bearings']:,} bearings and {row['yard_ha']:.1f} ha of casting yards. The deck schedule reaches day {row['deck_days']:,.0f}. Station works, special spans and trials could extend the programme.",
        "",
        f"Fit out {row['cars']:,} steel cars in Iraqi workshops. Each six-car driverless train carries a 2.4 MWh traction battery and independent emergency supply. The train recharges through isolated contacts while stopped. There are {row['supply_sites']} proposed charging sites, no pantographs and no continuous traction rail. Keep the doors, brakes and train protection subject to rail assurance even when using volume-made electronics and bus components.",
        "",
        f"At six-minute intervals, estimate {row['electricity_gwh']:,.1f} GWh a year, including station and depot loads. An hourly model of {row['solar_mwp']:,.1f} MWp of solar panels and {row['buffer_mwh']:,.1f} MWh of fixed storage supplies {row['solar_fraction']:.1%} of use. Buy {row['gwh']:,.1f} GWh from the grid. Reserve {row['pv_land_m2']/1e4:,.1f} ha of equivalent unshaded panel sites, allowing for roofs and other land in the concession. Budget traction pack replacement every {row['cycle_renewal_years']} operating years.",
        "",
        f"Allow 180 seconds to reverse at terminals. Elsewhere use the stops in the table. Each route allows six minutes of extra onboard loads per cycle and tests 70% charging power with six seconds lost per connection. The smallest energy margin is {min(t['slower_margin_kwh'] for t in s['power']['lines'].values()):.1f} kWh per cycle. Check station details on the zoomable map or in the stop register. Prove heat rejection, battery life and grid backup. The investment plan reprices the service at its proposed frequency.",
        "",
        "## Checks before commitment",
        "",
        f"Survey {q['mapped_crossings']} mapped crossing groups, {q['ground_culverts']} surface drainage conflicts, {q['major_bridges']} potential bridge zones and {q['flyovers']} railway crossings away from interchanges. The budget carries {q['access_packages']} protection units. A crossing group can need several units. The rail crossing register lists both approaches and charges each separation once. Review every passage, gradient, transition, platform, curve, power section and emergency exit before relying on the quantities.",
        "",
    ]
    gaps = e["checks"]["stop_gaps"]
    if gaps:
        out += [
            "Stop spacing needs review on "
            + ", ".join(sorted({x["line"] for x in gaps}))
            + ". Survey entrances and compare feeders with additional platforms before freezing the timetable.",
            "",
        ]
    out += [
        f"Study `{d['study_id']}`. The [calculation record](study.json.gz) preserves layouts, walks, costs, holds and delivery orders. It authorises no construction, procurement or operation.",
        "",
        "Map and street data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). See the [sources and limits]("
        + ref
        + ") before reuse.",
        "",
    ]
    return "\n".join(out)


def publish(load, *, check, reuse_studies=False):
    """Rebuild readers from retained inputs when alignments and quantities match."""

    def emit(path, data):
        if isinstance(data, str):
            data = data.encode()
        if path.is_file() and path.read_bytes() == data:
            return
        if check:
            raise ValueError("Outdated reader " + str(path))
        path.parent.mkdir(exist_ok=True, parents=True)
        tmp = WORK / ("out-" + path.name)
        tmp.write_bytes(data)
        tmp.replace(path)

    table = []
    for n in NAMES:
        d = load(n)
        if d["name"] != n:
            raise ValueError("City identity changed")
        if not check and not reuse_studies:
            emit(source(n), (WORK / "priced" / (n + ".gz")).read_bytes())
        for name, content in register(d).items():
            emit(folder(n) / name, content)
        emit(folder(n) / "network.svg", svg(d))
        if n == REGION:
            emit(folder(n) / "through-services.svg", passenger_svg(d))
        emit(folder(n) / "README.md", note(d))
        table.append(summary(d))
        print(n, d["study_id"][:12], flush=True)
    emit(HERE / "data" / "guideway.csv", csv_data(table))
