"""Reconcile passenger sales and practical carrying capacity in full Baghdad."""

from math import floor, fsum, isclose
from . import capital, independent, mobility
from .feeder_finance import matched
from .feeders import COLLECT, DAYS, FARE, M, MARKET, O, P, PROFILE
from .inputs import study
from .finance import fare

D = P["mobility"]
LIMIT = D["baghdad_paid_daily"]
LOADS = D["baghdad_loads"]


def profiles(row, plan, bid, *, former=False):
    """Normalise flows to fixed linked sales. A transfer uses a second train.

    Peak inbound and homebound directions on either side of the centre swap
    between morning and evening. Ratios describe the busiest section, not
    all platforms. On a ring the split is between the two directions.
    """
    if row["name"] != "Baghdad" or row["evaluation"] != study("Baghdad")["study_id"]:
        raise ValueError("Passenger test requires the complete Baghdad concession")
    lines = study("Baghdad")["geography"]["cases"]["extended"]["net"]["lines"]
    train_km = total = 0
    for line, m in zip(plan["service"], plan["markets"], strict=True):
        code = line["line"]
        l = lines[code]
        role = l["service_role"]
        if not isclose(l["one_way_km"], line["route_km"]):
            raise ValueError("Mixed line lengths")
        shoulder, late, opposite, spread = mobility.baghdad_pattern(role)
        if not all(0 < x <= 1 for x in (shoulder, late, opposite, spread)):
            raise ValueError("Bad train occupancy fraction")
        before = fare(m["stops"])
        price = before + bid["km_rate"] * m["km"]
        linked = line["daily"] * (price / before) ** bid["elasticity"]
        total += linked * COLLECT
        bands = (
            ("morning", D["peak_hours"] / 2, 1),
            ("daytime", D["shoulder_hours"], shoulder),
            ("evening", D["peak_hours"] / 2, 1),
            ("quieter", 18 - D["peak_hours"] - D["shoulder_hours"], late),
        )
        weighted = sum(hours * mix for _, hours, mix in bands)
        path = line["route_km"]
        service = line["tph"]
        individual = line["places"] * O["usage"]
        trains = service * O["availability"]
        supported = (
            trains * weighted * (1 + opposite) * spread * individual * path / m["km"]
        )
        load = linked / supported
        if not former and load > 1 + 1e-9:
            raise ValueError("More passenger-km than planned on " + code)
        train_km += path * service * 2 * 18 * 365
        people = 0
        for band, hours, mix in bands:
            trips = linked * hours * mix / weighted
            people += trips
            busiest = individual * load * mix
            mean = busiest * (1 + opposite) * spread / 2
            if not isclose(trips * m["km"], mean * 2 * trains * hours * path):
                raise ValueError("Passenger km or transfer count mismatch")
            yield dict(
                timetable="Earlier" if former else "Midpoint",
                line=code,
                role=role,
                period=band,
                demand_direction=(
                    ("to centre" if band == "morning" else "from centre")
                    if role == "through" and band in ("morning", "evening")
                    else "busier direction"
                ),
                hours=hours,
                scheduled_tph=service,
                delivered_tph=trains,
                linked_km=m["km"],
                rail_boardings=trips * PROFILE["boardings_per_linked_trip"],
                linked_paid=trips * COLLECT,
                gross_linked=trips,
                peak_section_per_train=busiest,
                reverse_section_per_train=busiest * opposite,
                mean_on_board=mean,
                load_of_working_limit=busiest / individual,
                exceeds_limit=busiest > individual + 1e-7,
                paid_if_peak_full=supported * COLLECT * hours * mix / weighted,
                fare=price,
                route_km=path,
                passenger_km=trips * m["km"],
            )
        if not isclose(people, linked):
            raise ValueError("Unreconciled bands")
    if not isclose(train_km, plan["mobility"]["annual_train_km"]) or not isclose(
        total, bid["annual_paid_m"] * M / 365
    ):
        raise ValueError("Wrong fleet kilometres or ticket sales")


def compare(row, primary, outer):
    if (
        primary["name"] != "Baghdad"
        or outer["network"] != "Baghdad"
        or outer["plan"] != "Outer"
    ):
        raise ValueError("Expected the suburbs-first allocation")
    plan = mobility.plan(row)
    former = mobility.plan(row, 1, directional=False)
    old, _ = independent.commercial(
        former, "Previous spread", primary["km_rate"], minibus_m=0
    )
    bands = list(profiles(row, plan, primary))
    before = list(profiles(row, former, old, former=True))
    paid = fsum(a["linked_paid"] for a in bands)
    if (
        not isclose(paid, LIMIT)
        or primary["fleet"] != plan["fleet"]
        or not isclose(primary["minibus_m"], outer["bus_cost_m"])
    ):
        raise ValueError("A feeder has been counted twice or the midpoint has changed")
    # Retain the full timetable, gate provision and prices. Use only the
    # passenger volumes already implicit after distance fare response.
    markets = [
        dict(
            m,
            trips=m["trips"]
            * (1 + primary["km_rate"] * m["km"] / fare(m["stops"]))
            ** primary["elasticity"],
        )
        for m in plan["markets"]
    ]
    service = dict(
        plan,
        markets=markets,
        trips=fsum(m["trips"] for m in markets),
        intervals=fsum(m["trips"] * m["stops"] for m in markets),
    )
    only, cash = independent.commercial(
        matched(service, paid),
        "Same riders, fare only",
        0,
        blocks=0,
        leases=False,
        operate=False,
        fixed_ticket=FARE,
        elasticity=0,
    )
    e = capital.equity(only, cash)
    if (
        not isclose(only["annual_paid_m"] * M / DAYS, paid)
        or only["commercial"]
        or only["availability"]
    ):
        raise ValueError("Wrong fare-only stress")
    walk_potential = outer["walk_paid"] / outer["walk_share"]

    def role(kind):
        return fsum(a["linked_paid"] for a in bands if a["role"] == kind)

    london = (
        sum(
            LOADS[k]
            for k in ("london_underground_m", "london_rail_m", "london_elizabeth_m")
        )
        * M
        / 365
    )
    return (
        dict(
            paid=round(paid),
            trips=paid / COLLECT,
            boardings=paid / COLLECT * PROFILE["boardings_per_linked_trip"],
            orbital=role("orbital"),
            through=role("through"),
            urban=role("urban-gap"),
            prior_fleet=former["fleet"],
            prior_paid=old["annual_paid_m"] * M / 365,
            busy_limit=fsum(a["paid_if_peak_full"] for a in bands),
            earlier_busy_limit=fsum(a["paid_if_peak_full"] for a in before),
            share_of_travel=paid / (primary["opening_population"] * MARKET.journeys),
            gap_paid=paid - outer["paid_total"],
            required_walk_share=(paid - outer["new_paid"]) / walk_potential,
            annual_tfl_rate_per_day=london,
            commercial=dict(
                cover=primary["min_dscr"],
                ticket=primary["ticket"],
                minibus=primary["minibus_m"],
                fleet=primary["fleet"],
                active=primary["active_trains"],
                installed=primary["installed"],
                minimum=primary["investor_minimum_daily"],
            ),
            fare_only=dict(
                cover=e["min_dscr"],
                irr=e["irr"],
                minimum=only["investor_minimum_daily"],
                calls=e["total_equity_calls"],
                npv=e["npv"],
                installed=only["installed"],
                annual_fares_m=only["fares"],
                working_m=e["working"],
                bus_cost_m=only["minibus_m"],
            ),
        ),
        bands + before,
    )


def spares(row, bid):
    """Hold passenger service and commercial demand constant across orders."""
    from . import factory

    for frac in (D["spares"], D["baghdad_spares"], D["baghdad_spares_trial"]):
        service = mobility.plan(row, reserve=frac)
        a, cash = independent.commercial(service, "Reserve test", bid["km_rate"])
        e = capital.equity(a, cash)
        if any(
            not isclose(a[k], bid[k])
            for k in (
                "annual_paid_m",
                "active_trains",
                "annual_train_km",
                "ticket",
                "commercial",
            )
        ):
            raise ValueError("Reserve comparison changed service or sales")
        plant = service["series"]
        power = service["supply"]
        equipment = plant["prices"]["optimised"]["direct_usd_m"]
        yield dict(
            target=frac,
            active=a["active_trains"],
            fleet=a["fleet"],
            spares=a["spare_trains"],
            cars=plant["cars"],
            depots=plant["depots"],
            depot_ha=plant["depot_m2"] / 10000,
            workshop_m2=plant["workshop_m2"],
            storage_m=plant["storage_m"],
            assembly_bays=plant["assembly_bays"],
            maintenance_bays=plant["maintenance_bays"],
            turnouts=plant["turnouts"],
            # Stress one train per maintenance bay at the same time.
            spare_outside_bays=a["spare_trains"] - plant["maintenance_bays"],
            spare_per_depot=(a["spare_trains"] - plant["maintenance_bays"])
            // plant["depots"],
            traction_mwh=factory.BAT["per_car_kwh"] * plant["cars"] / 1000,
            renewal_years=power["traction_years"],
            rotated_cycles=power["rotated_pack_cycles"],
            traction_gwh=power["traction_gwh"],
            annual_gwh=power["annual_load_gwh"],
            paid_daily=a["annual_paid_m"] * M / 365,
            annual_train_km=a["annual_train_km"],
            direct_vehicles_m=equipment["vehicles"],
            direct_depots_m=equipment["depots_control"],
            installed_m=a["installed"],
            opex_m=a["opex"],
            reserve_m=a["reserve"],
            working_m=e["working"],
            cash_calls_m=e["total_equity_calls"],
            irr=e["irr"],
            npv_m=e["npv"],
            cover=e["min_dscr"],
        )


def rotations(row, primary):
    """Construct an 18-hour departure diagram with no simultaneous stock use.

    Rings have independent directions. Open lines depart at opposite terminals
    half a rounded cycle apart. Numbering continues across the start boundary.
    Start and end positioning, crew access, conflict-free movement and the
    useful service window at each stop require a detailed timetable.
    """
    source = study("Baghdad")
    control = source["systems"]["service"]
    net = source["geography"]["cases"]["extended"]["net"]
    service = mobility.plan(row)
    assigned = set()
    distance = 0
    if primary["fleet"] != service["fleet"]:
        raise ValueError("Mixed fleet")
    for l in service["service"]:
        key = l["line"]
        circular = net["lines"][key]["loop"]
        route = net["lines"][key]["station_ids"]
        s = control["rolling_stock_lines"][key]
        drive = s["one_direction_running_and_dwell_s"]
        turn = 0 if circular else control["terminal_turnback_s"]
        circuits = 2 if circular else 1
        count = l["active"] // circuits
        half = 1 if circular else 2
        head = l["seconds"]
        if not (
            count * circuits == l["active"]
            and isclose(s["circulation_s"], half * (drive + turn))
            and isclose(
                count * head,
                s["circulation_s"] + service["supply"]["idle_seconds"][key][0],
                abs_tol=1e-5,
            )
        ):
            raise ValueError("Cycle does not match energy and active sets on " + key)
        pad = count * head / half - drive - turn
        if pad < -1e-6:
            raise ValueError("Insufficient time to turn a train")
        line = []
        for direction in (0, 1):
            offset = 0 if circular else direction * count / 2
            for slot in range(round(control["operating_hours_day"] * l["tph"])):
                start = (slot + offset % 1) * head
                index = (slot - floor(offset)) % count + (
                    direction * count if circular else 0
                )
                line.append(
                    dict(
                        line=key,
                        direction=("reverse" if direction else "forward"),
                        pattern="circuit" if circular else "one way",
                        train=f"{key}-{index+1:03}",
                        origin=route[0] if circular or not direction else route[-1],
                        destination=route[0] if circular or direction else route[-1],
                        start_s=start,
                        end_s=start + drive,
                        minimum_turn_s=turn,
                        recovery_s=pad,
                        next_ready_s=start + count * head / half,
                        km=l["route_km"],
                    )
                )
        last = {}
        for x in sorted(line, key=lambda x: (x["start_s"], x["direction"])):
            code = x["train"]
            prev = last.get(code)
            if prev and (
                not isclose(prev["next_ready_s"], x["start_s"], abs_tol=1e-6)
                or prev["destination"] != x["origin"]
                or (not circular and prev["direction"] == x["direction"])
            ):
                raise ValueError("Train overlap or position change on " + key)
            last[code] = x
            assigned.add(code)
            distance += x["km"]
            yield x
    if len(assigned) != primary["active_trains"] or not isclose(
        distance * 365, primary["annual_train_km"]
    ):
        raise ValueError("Train diagram does not reconcile")
