"""Re-cost a standalone first service or two connected lines with no other traffic.

Lengths are measured twice, as complete connected routes and as sections of
the published city study. Volumes are tests after payment, never observations.
"""

from math import ceil, floor, isclose
import json
from .first_routes import OPEN, load_survey, ranked
from .capital import write_csv
from .inputs import study
from .survey import A
from .cartography import svg, stop_duties
from .inputs import PROFILE, budgets
from .construction import price, CONTROL, SYSTEM, CASES
from . import local_cost
from .finance import P
from .independent import commercial
from .capital import equity, footprint, present
from .mobility import D
from .estate import opportunities, C

O = OPEN["service"]
F = OPEN["finance"]
RISKS = OPEN["trials"]
LAND = OPEN["land"]
SCORE = OPEN["review"]
WORKSHOP = OPEN["workshop"]
MAIN = ("First", "Crossing", "Together")


def market(case):
    a = case["access"]
    residents = (
        a["short_walk"] + (a["long_walk"] - a["short_walk"]) * O["outer_walk_weight"]
    )
    return residents * D["journeys"]


def trips(cases, key):
    """Allocate direct trips across the pair. One transfer adds one boarding."""
    lines = cases[key]["net"]["lines"]
    both = key == "Together"
    if both:
        shared = market(cases["First"]) + market(cases["Crossing"]) - market(cases[key])
        if shared < 0 or len(cases[key]["net"]["transfers"]) != 1:
            raise ValueError("Check streets and interchange")
    change = O["linked_change_share"] if both else 0
    shares = {}
    stops = km = 0
    for i, (code, l) in enumerate(lines.items()):
        share = 1
        if both:
            single = cases[MAIN[i]]
            if (
                list(single["net"]["lines"]) != [code]
                or single["net"]["lines"][code] != l
            ):
                raise ValueError("Service differs in the joint opening")
            share = (market(single) - shared / 2) / market(cases[key])
        shares[code] = share * (1 - change) + change
        stops += shares[code] * max(
            1, O["boarding_fraction"] * (len(l["station_ids"]) - 1)
        )
        km += shares[code] * l["one_way_km"] * O["boarding_fraction"]
    if not isclose(sum(shares.values()), 1 + change):
        raise ValueError("Double-counted transfers")
    return dict(stops=stops, km=km, change=change, shares=shares)


def capacity(passengers, headway, journeys, peak):
    if min(passengers, headway, peak) <= 0:
        raise ValueError("Invalid load")
    available = passengers * O["usage"] * O["availability"] * 3600 / headway
    load = max(journeys["shares"].values()) * peak / PROFILE["collection_fraction"]
    return floor(available / load)


def engineering(case):
    net = case["net"]
    if O["places"] != SYSTEM["vehicle"]["normal_places_per_train"]:
        raise ValueError("Reprice the train")
    if O["headways_s"][0] != CONTROL["headway_s"]:
        raise ValueError("Recheck service comparison")
    for seconds in O["headways_s"]:
        peak = int(3600 / seconds)
        s = price(
            net,
            case["profile"],
            case["scale"],
            name=case["city"],
            headway_s=seconds,
            bands=[
                peak,
                max(10, ceil(peak * D["shoulder_load"])),
                max(10, ceil(peak * D["quiet_load"])),
            ],
        )
        if (
            s["candidate_id"] != net["candidate_id"]
            or s["service"]["directional_headway_s"] != seconds
        ):
            raise ValueError("Opening identity mismatch")
        yield s


def schedule(system):
    s = system["service"]
    peak = int(3600 / s["directional_headway_s"])
    minimum = int(3600 / CONTROL["headway_s"])
    shoulder = max(minimum, ceil(peak * D["shoulder_load"]))
    late = max(minimum, ceil(peak * D["quiet_load"]))
    hours = s["operating_hours_day"]
    runs = (
        peak * D["peak_hours"]
        + shoulder * D["shoulder_hours"]
        + late * (hours - D["peak_hours"] - D["shoulder_hours"])
    )
    ratio = runs / (hours * peak)
    return dict(
        peak=peak,
        shoulder=shoulder,
        late=late,
        runs_per_direction=runs,
        ratio=ratio,
        train_km=s["running_train_km_year"],
        grid_gwh=system["power"]["annual_grid_gwh"],
        solar_gwh=system["power"]["solar_used_gwh"],
    )


def opening_renewals(row, years):
    """Repeat annualised equipment intervals through the last operating year.

    The engineering comparison stops after 30 years. A four-year build
    makes 31 operating years, requiring e.g. a second inverter renewal.
    The expiry payment is accounted for separately by budgets().
    """
    h = local_cost.SYSTEM["comparison_years"]
    events = list(row["renewals"])
    if years <= h:
        return [r for r in events if r["year"] < years]
    intervals = {}
    for r in sorted(events, key=lambda item: item["year"]):
        if not 0 < r["year"] < h:
            raise ValueError("Engineering renewal outside comparison")
        intervals.setdefault(r["scope"], r)
    for r in intervals.values():
        for yr in range(r["year"], years, r["year"]):
            if yr >= h:
                events.append(dict(r, year=yr))
    return events


def preparation(key, case, plan, system, base, level, *, constant=False):
    """Keep the whole base depot, control centre and initial tooling in each bid."""
    years = F["construction_years"]
    q = system["quantities"]
    service = system["service"]
    if years != local_cost.K["first_build_years"]:
        raise ValueError("Rephase rolling stock and workshop schedule")
    if system["programme"]["last_standard_deck_day"] > 365 * (years - 0.5):
        raise ValueError("Revise opening period")
    direct = system["cost_cases"][level]["direct_scope_usd_m"]
    cost = budgets(system, years)[level]
    life = P["years"] - years
    cost["events"].extend(
        [e["year"], e["usd_m"]]
        for e in opening_renewals(system["cost_cases"][level], life)
        if e["year"] >= local_cost.SYSTEM["comparison_years"]
    )
    factor = 1 if constant else schedule(system)["ratio"]
    ratio = CONTROL["headway_s"] / service["directional_headway_s"] - 1
    add = local_cost.increased_service(direct, ratio, CASES.index(level))
    # All trains and each kilometre of service have already been priced. Allow
    # incremental circulation, traction, control, depot and station gate works.
    usable = O["places"] * O["usage"] * O["availability"]
    additional = (
        usable
        * 3600
        * (1 / service["directional_headway_s"] - 1 / CONTROL["headway_s"])
    )
    add += (
        ceil(2 * len(plan["shares"]) * additional / D["gate_per_hour"])
        * D["gate_usd_m"]
    )
    uplift = add * D["installation_factor"]
    cost["capital"] += uplift
    cost["opex"] += add * D["gate_upkeep"]
    cost["events"].extend([t, add * D["renewal_fraction"]] for t in range(15, life, 15))
    cost["events"].append([life, P["handback_share"] * uplift])
    works = F["works_fraction"] * (direct["elevated_civil"] + direct["stations_access"])
    net = case["net"]
    _, strips = opportunities(key, case, service)
    blocks = int(sum(x["blocks"] for x in strips) * C["usable_share"])
    data = dict(
        name=key,
        km=q["service_route_km"],
        lines=len(net["lines"]),
        fleet=service["fleet_trainsets"],
        build=years,
        sites=q["station_sites"],
        elevated_sites=q["station_sites"] - q["ground_sites"],
        ad_km=q["elevated_m"] / 1000,
        blocks=blocks,
        trip_km=plan["km"],
        bid=cost,
        capacity=factor
        * sum(len(v["station_ids"]) - 1 for v in net["lines"].values())
        * 2
        * O["places"]
        * O["usage"]
        * O["availability"]
        * service["operating_hours_day"]
        * 365
        * 3600
        / service["directional_headway_s"],
    )
    land = footprint(key, data, system)
    return data, works, uplift, land


def run(
    inputs,
    journey,
    label,
    paid,
    *,
    flat=None,
    shops=False,
    public=False,
    debt=None,
    site=False,
    freeze=False,
    km_price=None,
    overrun=0,
    support=0,
    pay_interest=False,
):
    data, works, uplift, land = inputs
    budget = data["bid"].copy()
    if site:
        # Explicit sensitivity for reserved facilities and ground strip only.
        area = sum(
            land[k]
            for k in (
                "depot_m2",
                "approach_m2",
                "vehicle_floor_m2",
                "precast_yard_m2",
                "ground_strip_m2",
                "solar_m2",
            )
        )
        budget["opex"] += area * LAND["site_rent_stress_usd_m2_year"] / 1e6
    grant = works if public else 0
    budget["capital"] -= grant
    days = O["equivalent_days"]
    volume = paid * days / PROFILE["collection_fraction"]
    stops = journey["stops"]
    r = dict(
        data,
        bid=budget,
        trips=volume,
        intervals=volume * stops,
        sales_days=days,
        markets=[dict(trips=volume, stops=stops, km=journey["km"])],
    )
    a, c = commercial(
        r,
        label,
        (
            (km_price if km_price is not None else O["distance_rate"])
            if flat is None
            else 0
        ),
        elasticity=0,
        leases=shops,
        operate=shops,
        blocks=r["blocks"] if shops else 0,
        debt_share=debt if debt is not None else F["debt_share"],
        fixed_ticket=flat,
        freeze=freeze,
        overrun=overrun,
        fee=support,
        pay_interest=pay_interest,
    )
    if not isclose(a["annual_paid_m"] * 1e6, paid * days):
        raise ValueError("Collection or transfers duplicated")
    return a, c, equity(a, c), grant


def estimate(case, journey, rate, capture=None):
    if capture is None:
        capture = O["illustrative_capture"]
    return round(capture * market(case) * fare_response(journey, rate))


def fare_response(journey, rate):
    fare = P["entry"] + P["stop"] * journey["stops"]
    ratio = (fare + rate * journey["km"]) / (fare + O["distance_rate"] * journey["km"])
    return ratio ** C["elasticity"]


def payment(a, c, e):
    """Level USD service payment covering the most restrictive year and the NPV.
    Only for a fare test with no retail, no capital grant and no existing payment."""
    if a["availability"] or a["commercial"]:
        raise ValueError("Stacked payment")
    short = max(
        P["coverage"] * x["debt_service"] - x["available"]
        for x in c
        if x["debt_service"]
    )
    annuity = present([0] + [int(x["year"] > a["build"]) for x in c], P["hurdle"])
    return max(0, short, -e["npv"] / annuity)


def evaluate_case(key, case, journey, systems):
    """Reprice every service interval. Publish failures alongside the conditional case."""
    base = systems[0]
    target = O["offer_rate"]
    portion = F["lower_debt_share"]
    paid = estimate(case, journey, target)
    risk = RISKS
    costs = []
    scenarios = []
    annual = []
    sized = {}
    for s in systems:
        service = s["service"]
        seconds = service["directional_headway_s"]
        scope = preparation(key, case, journey, s, base, "optimised")
        data, _, uplift, land = scope
        level = s["cost_cases"]["optimised"]
        direct = level["direct_scope_usd_m"]
        tt = schedule(s)
        caps = {
            f"cap_{round(100*x)}": capacity(O["places"], seconds, journey, x)
            for x in O["peak_fractions"]
        }
        cap = capacity(O["places"], seconds, journey, O["offer_peak"])
        reference = capacity(O["control_places"], seconds, journey, O["offer_peak"])
        tag = dict(
            name=key,
            city=case["city"],
            lines=" + ".join(journey["shares"]),
            headway_s=seconds,
            candidate=s["candidate_id"],
            evaluation=s["evaluation_id"],
        )

        def trial(
            label,
            volume=paid,
            *,
            record=False,
            inputs=scope,
            km=target,
            share=portion,
            **options,
        ):
            a, c, e, grant = run(
                inputs, journey, label, volume, km_price=km, debt=share, **options
            )
            need = a["investor_minimum_daily"]
            check = (
                e["npv"] >= -1e-7
                and e["min_dscr"] >= P["coverage"] - 1e-9
                and e["later_calls"] < 1e-7
                and a["deposit_shortfall"] < 1e-7
            )
            within = volume <= cap
            if check and volume < need - 1:
                raise ValueError("Revenue and threshold disagree")
            row = dict(
                tag,
                trial=label,
                paid=volume,
                ticket=a["ticket"],
                debt_share=share,
                minimum=need,
                peak_limit=cap,
                **caps,
                control_limit=reference,
                finance_pass=check,
                deposit_shortfall=a["deposit_shortfall"],
                peak_pass=within,
                clear=within and check,
                required_paid_share=need / market(case),
                required_reference_capture=(
                    need / (market(case) * fare_response(journey, km))
                    if "flat" not in options
                    else None
                ),
                installed=a["installed"] + grant,
                government_works=grant,
                service_payment=a["availability"],
                buyer=a["buyer_loan"],
                partner=a["partner"],
                through_opening=e["through_opening"],
                later_calls=e["later_calls"],
                invested=e["total_equity_calls"],
                cover=e["min_dscr"],
                irr=e["irr"],
                npv=e["npv"],
                opex=a["opex"],
                reserve=a["reserve"],
                fares=a["fares"],
                other=a["commercial"],
                net_other=a["commercial"] - a["shop_fixed"] - a["upkeep"],
                opening_interest=c[a["build"]]["interest"],
                first_available=e["first_cash_available"],
                first_service_payment=c[a["build"]]["debt_service"],
            )
            scenarios.append(row)
            if record:
                for i, x in enumerate([dict.fromkeys(c[0], 0), *c]):
                    x = dict(
                        x,
                        name=key,
                        scenario=label,
                        sponsor_flow=e["flows"][i],
                        public_works=grant / a["build"] if 0 < i <= a["build"] else 0,
                    )
                    annual.append(x)
            return a, c, e, row

        trial(
            "concession terms",
            estimate(case, journey, O["distance_rate"]),
            km=O["distance_rate"],
            share=F["debt_share"],
        )
        chosen = seconds == O["offer_interval_s"]
        a, c, e, item = trial("field test", record=chosen)
        # Every component in this bridge is additive, from installed railway
        # through the frequency and origin allowances to the operating systems.
        bridge = dict(
            direct=level["direct_total_usd_m"],
            design=level["design_usd_m"],
            testing=level["testing_usd_m"],
            allowance=level["allowance_usd_m"],
            frequency=uplift,
            sourcing=data["bid"]["package"] * P["uk_share"] * P["uk_uplift"],
            automation=a["automation_capex"],
        )
        if not isclose(sum(direct.values()), bridge["direct"]) or not isclose(
            sum(bridge.values()), a["installed"]
        ):
            raise ValueError("Installation bridge")
        costs.append(
            dict(
                tag,
                km=data["km"],
                sites=data["sites"],
                trains=data["fleet"],
                active=service["active_trainsets"],
                cars=service["cars"],
                ground_km=s["quantities"].get("ground_m", 0) / 1000,
                **tt,
                **direct,
                **bridge,
                installed=a["installed"],
                usd_m_per_km=a["installed"] / data["km"],
                contract=a["contract"],
                uk_target=a["uk_target"],
                **caps,
                control_limit=reference,
            )
        )
        sized[seconds] = dict(
            terms=a, annual=c, supply=s["power"], assembly=s["assembly_id"]
        )
        if not chosen:
            trial("lower volume", round(paid * risk["demand_down"]))
            continue
        choice = dict(
            cost=costs[-1],
            terms=a,
            investor=e,
            annual=c,
            land=land,
            service=service,
            assembly_id=s["assembly_id"],
            power=s["power"],
            factory=s["factory"],
            station_items=s["cost_cases"]["optimised"]["station_items_usd"],
            station_templates=s["station_templates"],
            programme=s["programme"],
            workforce=s["workforce"],
            plant=s["cost_cases"]["optimised"]["plant_usd_m"],
            annual_cost=s["cost_cases"]["optimised"]["annual_operations_usd_m"],
            quantities=s["quantities"],
            orders=s["elevated_orders"],
            renewals=opening_renewals(
                s["cost_cases"]["optimised"], P["years"] - F["construction_years"]
            ),
            access=case["access"],
            itinerary=journey,
            market=market(case),
            field=item,
            peak_costs={"optimised": uplift},
            alternative_accounts={},
            components=s["cost_cases"],
        )
        trial(
            "constant peak",
            inputs=preparation(
                key,
                case,
                journey,
                price(
                    case["net"],
                    case["profile"],
                    case["scale"],
                    name=case["city"],
                    headway_s=seconds,
                ),
                base,
                "optimised",
                constant=True,
            ),
        )
        trial("site rent", site=True)
        trial("interest paid", pay_interest=True, record=True)
        trial(
            "interest and lower volume",
            round(paid * risk["demand_down"]),
            pay_interest=True,
            record=True,
        )
        trial("freeze fares", freeze=True, record=True)
        a0, c0, _, _ = trial("shops", shops=True, record=True)
        choice["alternative_accounts"]["shops"] = dict(terms=a0, annual=c0)
        a0, c0, _, _ = trial(
            "distance fare",
            estimate(case, journey, O["distance_rate"]),
            km=O["distance_rate"],
        )
        choice["alternative_accounts"]["distance fare"] = dict(terms=a0, annual=c0)
        trial("lower volume", round(paid * risk["demand_down"]), record=True)
        trial("overrun", overrun=risk["cost_overrun"])
        trial("unhedged", flat=a["ticket"] * F["conversion_stress"])
        trial("public works", public=True, record=True)
        for rate in O["test_rates"]:
            for share in F["debt_trials"]:
                trial(
                    f"{rate:.2f}/km {share:.0%} debt",
                    estimate(case, journey, rate),
                    km=rate,
                    share=share,
                )
        for capture in O["capture_trials"]:
            trial(f"{capture:.0%} capture", estimate(case, journey, target, capture))
        for flat in O["flat_prices"]:
            x, y, z, _ = trial(f"flat {flat:.2f}", flat=flat)
            if flat == risk["public_ticket"]:
                support = ceil(payment(x, y, z) * 1000) / 1000
                trial("public service", flat=flat, support=support, record=True)
    return dict(choice, scenarios=scenarios, costs=costs, sized_accounts=sized), annual


def opening_map(pair):
    g = study(pair["city"])["geography"]
    core = g["cases"]["extended"]
    if pair["parent"] != study(pair["city"])["study_id"] or pair["scale"] != g["scale"]:
        raise ValueError("Map identity")
    return dict(
        name=pair["city"],
        opening=True,
        geography=dict(g, cases=dict(extended=dict(pair, access=core["access"]))),
    )


def station_rows(pair):
    for code, line in pair["net"]["lines"].items():
        for i, site in enumerate(line["station_ids"], 1):
            d = pair["locations"][site].copy()
            lon, lat = d.pop("coordinates")
            at = line["station_chainage_km"][site] * 1000
            hits = [
                str(osm)
                for a, b, tag, osm, kind in pair["profile"][code]["observations"]
                if tag == "B" and a - 0.001 <= at <= b + 0.001
            ]
            yield dict(
                line=code,
                call=i,
                station=site,
                km=line["station_chainage_km"][site],
                lon=lon,
                lat=lat,
                interchange=len(pair["net"]["stations"][site]["lines"]) > 1,
                building_check=" ".join(sorted(set(hits))),
                **d,
            )


def features(pair, duties):
    for code, line in pair["net"]["lines"].items():
        yield dict(
            type="Feature",
            geometry=dict(type="LineString", coordinates=line["geometry"]),
            properties=dict(
                line=code, route_km=line["one_way_km"], calls=len(line["station_ids"])
            ),
        )
    for site, item in pair["locations"].items():
        yield dict(
            type="Feature",
            geometry=dict(type="Point", coordinates=item["coordinates"]),
            properties=dict(
                station=site,
                operations=duties[site],
                lines=pair["net"]["stations"][site]["lines"],
                nearest_label=item["near"],
                offset_m=item["offset_m"],
                nearby_arabic=item["nearby_arabic"],
            ),
        )


def sized_account(candidate, seconds):
    """Accept in-memory integer keys and their JSON representation exactly once."""
    rows = candidate["sized_accounts"]
    matches = [v for k, v in rows.items() if str(k) == str(seconds)]
    if len(matches) != 1:
        raise ValueError(f"Missing or ambiguous opening headway {seconds}")
    return matches[0]


def typical_day(c):
    """Independently meter grid, direct PV and buffered PV by local hour."""
    from .energy import BAT, DAY, DRIVE, SUN, sun

    p = c["power"]
    maximum = p["stationary_mwh"] * 1000 * BAT["stationary_usable_share"]
    eta = SUN["roundtrip"] ** 0.5
    limit = p["storage_kw"]
    load = (p["auxiliary_gwh"] * 1e6 / 365 - (24 - len(DAY)) * p["standby_kw"]) / len(
        DAY
    )
    buffer = 0.0
    totals = [[0.0] * 5 for _ in range(24)]
    for i, power in enumerate(sun(p["name"]) * p["pv_mwp"] * 1000):
        h = i % 24
        band = 0 if h in SUN["peak_hours"] else 1 if h in SUN["shoulder_hours"] else 2
        demand = p["standby_kw"]
        if h in DAY:
            demand = load
            for k, r in p["lines"].items():
                delay = p["idle_seconds"][k][band] * r["circuits"]
                cool = (
                    BAT["auxiliary_kw"]
                    * delay
                    / 3600
                    / DRIVE["battery_discharge_efficiency"]
                )
                demand += p["frequencies"][k][band] * (
                    r["input_kwh_pair"] + cool / BAT["charger_efficiency"]
                )
        direct = min(power, demand)
        charge = min(power - direct, limit, max(0, maximum - buffer) / eta)
        release = min(demand - direct, limit, buffer * eta)
        buffer = max(0, buffer + charge * eta - release / eta)
        grid = demand - direct - release
        for col, value in enumerate(
            (direct, release, grid, power - direct - charge, charge)
        ):
            totals[h][col] += value / 365 / 1000
    for j, k in enumerate(
        ("buffer_out_gwh", "annual_grid_gwh", "spill_gwh", "buffer_in_gwh"), 1
    ):
        if not isclose(sum(row[j] for row in totals) * 0.365, p[k], abs_tol=1e-6):
            raise ValueError("Hourly energy drift " + k)
    return [
        dict(
            hour=i,
            direct_mw=x[0],
            stored_solar_mw=x[1],
            grid_mw=x[2],
            unused_mw=x[3],
            into_store_mw=x[4],
            demand_mw=sum(x[:3]),
        )
        for i, x in enumerate(totals)
    ]


def publish(folder):
    folder.mkdir(exist_ok=True)
    survey = load_survey()
    if sum(SCORE.values()) != 100:
        raise ValueError("Selection weights")
    cases = survey["cases"]
    rows = []
    options = {}
    for key, case in cases.items():
        options[key], ledger = evaluate_case(
            key, case, trips(cases, key), list(engineering(case))
        )
        rows.extend(ledger)
    from . import procurement

    procurement.publish(folder, options)
    pair = cases["Together"]
    view = dict(opening_map(pair), systems=options["Together"])
    duties = stop_duties(view)
    pairs = sorted(
        (r for r in survey["windows"] if "combined_short" in r),
        key=lambda r: (-r["combined_short"], -r["short_destinations"], r["route_km"]),
    )
    if pairs[0]["combined_short"] != pair["access"]["short_walk"]:
        raise ValueError("Ranking changed")
    result = dict(
        eligible=sum(bool(ranked([r])) for r in survey["windows"]),
        comparisons=len(pairs),
        next_pair=pairs[1]["combined_short"],
        survey=survey["survey_id"],
        scope=OPEN,
        workshop_break_even_cars=ceil(
            max(0, WORKSHOP["fixed_m_per_year"] - WORKSHOP["approved_service_margin_m"])
            / WORKSHOP["contribution_m_per_car"]
        ),
        walk_m=A["walk_m"],
        candidate=options,
        windows=len(survey["windows"]),
        commercial_approval=False,
        physical_acceptance=False,
    )
    write_csv(
        folder / "pairs.csv", [dict(r, stops=" ".join(r["stops"])) for r in pairs]
    )
    for k in ["shortlist", "windows"]:
        write_csv(
            folder / (k + ".csv"),
            [
                {
                    a: (" ".join(v) if a == "stops" else v)
                    for a, v in row.items()
                    if a in survey["windows"][0] and a != "combined_short"
                }
                for row in survey[k]
            ],
        )
    for k in ("costs", "scenarios"):
        write_csv(folder / (k + ".csv"), [r for v in options.values() for r in v[k]])
    write_csv(
        folder / "site-checks.csv",
        [
            dict(line=k, from_m=a, to_m=b, layer=tag, reference=osm, kind=kind)
            for k, line in pair["profile"].items()
            for a, b, tag, osm, kind in line["observations"]
        ],
    )
    write_csv(folder / "annual.csv", rows)
    write_csv(folder / "land.csv", [v["land"] for v in options.values()])
    write_csv(
        folder / "stations.csv",
        [dict(r, **duties[r["station"]][r["line"]]) for r in station_rows(pair)],
    )
    for name, data in (
        ("summary.json", result),
        (
            "network.geojson",
            dict(type="FeatureCollection", features=list(features(pair, duties))),
        ),
    ):
        (folder / name).write_text(
            json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )
    (folder / "network.svg").write_text(svg(view))
    write_csv(folder / "hourly-power.csv", typical_day(result["candidate"]["Together"]))
    return result, view
