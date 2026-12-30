"""Cross-check the commercial battery railway against its paid physical quantities."""

from collections import defaultdict
from copy import deepcopy
import csv
import json
from math import ceil, fsum
from pathlib import Path
import unittest

from . import factory, industrial, installation, parallel, reserve_system

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / "Baghdad-stages"
RESERVE = STAGE


def read_csv(name, folder=RESERVE):
    with (folder / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


def check_capital_workbook(test, path, model, order):
    """Compare saved XLSX formulas and results with the Phase 1 ledger."""
    import tomllib
    from xml.etree import ElementTree as ET
    from zipfile import ZipFile

    bid = order["programme_bid"]
    access = bid["depot_access"]
    lines = ("T03", "M09", "T01", "T02")
    network = model["guidance"]["network"]
    test.assertCountEqual(network["first"], lines)
    test.assertCountEqual(order["codes"], lines)
    test.assertCountEqual([r["line"] for r in bid["routes"]], lines)
    test.assertEqual(len(network["next"]), 4)
    test.assertEqual(len(set(lines).union(network["next"])), 8)
    orders = model["orders"][str(model["first"]["terms"]["interval"])]
    test.assertEqual(len(orders), 2)
    test.assertCountEqual(orders[1]["codes"], network["first"] + network["next"])
    test.assertEqual((order["transfers"], len(access["sites"])), (5, 3))
    tabs = {}
    with ZipFile(path) as book:
        strings = [
            "".join(s.itertext())
            for s in ET.fromstring(book.read("xl/sharedStrings.xml"))
        ]
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        parts = {r.get("Id"): r.get("Target") for r in rels}
        rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        for tab in ET.fromstring(book.read("xl/workbook.xml")).find("{*}sheets"):
            part = (Path("xl") / parts[tab.get(rid)]).as_posix().lstrip("/")
            sheet = ET.fromstring(book.read(part))
            tabs[tab.get("name")] = {c.get("r"): c for c in sheet.iterfind(".//{*}c")}
    fare = "Fare review"
    test.assertEqual(
        list(tabs), "Summary Funding Returns Forecast Basis".split() + [fare]
    )

    def text(sheet, ref):
        cell = tabs[sheet][ref]
        value = cell.findtext("{*}v")
        return strings[int(value)] if cell.get("t") == "s" else value

    def check(sheet, refs, *values):
        for ref, value in zip(refs.split(), values, strict=True):
            label = f"{sheet}!{ref}"
            cell = tabs[sheet][ref]
            test.assertEqual(cell.get("t", "n"), "n", label)
            if sheet != "Basis" and label != "Summary!C17":
                test.assertTrue(cell.findtext("{*}f"), label)
            got = float(cell.findtext("{*}v") or "nan")
            # Amounts use $m and the selected stake uses dollars.
            # The selected NPV compounds rounded balances and is displayed in dollars.
            tol = max(1e-5 if label == "Summary!F32" else 1e-8, abs(value) * 5e-13)
            test.assertAlmostEqual(got, value, delta=tol, msg=label)

    def row_values(sheet, i, columns, record, fields):
        for col, key in zip(columns, fields.split(), strict=True):
            check(sheet, f"{col}{i}", float(record[key]))

    case = model["first"]
    (f,) = case["facilities"]
    years, t, pool = case["annual"], case["terms"], case["investors"]["all"]
    test.assertEqual(f["subscriptions"], "pro_rata")
    test.assertEqual(f["order"], order["reserve_id"])
    test.assertEqual(f["start"], 0)
    n = f["opening"]
    test.assertEqual(n, 16)  # Fare review uses year 5 as the first full year.
    test.assertEqual(n * 3, bid["completion"])
    years_build = n // 4
    commit = 19 + years_build
    dividend = next(row for row in years if row["paid_out"] > 0)
    test.assertEqual(dividend["year"], years_build + 1)
    stake = 0.01  # The editable example in Summary.
    dollars = stake * 1e6
    q = [r for r in read_csv("quarterly") if r["case"] == "first only"]
    service = [float(r["service"]) for r in q]
    test.assertEqual([int(r["q"]) for r in q], list(range(1, 4 * len(years) + 1)))
    peak = max(map(fsum, zip(service, service[1:])))
    test.assertAlmostEqual(peak, fsum(service[n : n + 2]))
    check("Funding", f"C17 J{42 + 2*n}", peak, f["debt_reserve"])
    check("Forecast", "C106 D106 D107 G107", *service[n : n + 2], peak, peak)
    check(
        "Summary",
        "C10 C11 C14 F14",
        f["installed"],
        f["interest"],
        f["total"],
        f["total"],
    )
    check("Summary", "F10 F11 F13", f["buyer"], f["bank"], f["equity"])
    interim = max(q, key=lambda r: float(r["before_reimbursement"]))
    check("Summary", "C15 F15", t["temporary_shortfall"], int(interim["q"]))
    check(
        "Funding",
        "C16 C18 C19 C20",
        f["working"],
        f["fee"],
        f["undrawn_fee"],
        f["premium"],
    )
    check("Funding", "G20 K16 K21", f["seed"], f["cash_at_close"], f["later_calls"])
    check(
        "Funding",
        "E27 E28 E29 D31 E31",
        f["equity"],
        f["buyer"],
        f["bank"],
        0,
        f["total"],
    )
    paid, fresh = pool["paid"], f["fresh_at_close"]
    check("Summary", f"C17 C{commit} C{commit+1}", stake, paid, fresh)
    check("Summary", f"F{commit} F{commit+1}", paid * dollars, fresh * dollars)
    check("Summary", "F28 F31", pool["irr"], pool["payback_year"])
    check("Summary", "F32", pool["npv"] * dollars)
    check("Summary", "F29 F30", dividend["paid_out"], dividend["paid_out"] * dollars)
    check(
        "Returns", "D50 G50 E49 I49", stake, pool["irr"], pool["received"], pool["npv"]
    )
    test.assertIn("Summary!C17", tabs["Returns"]["C53"].findtext("{*}f"))
    step = model["guidance"]["subscriptions"]["local_loan_step_m"]
    policy = json.loads((ROOT / "data/accounts.json").read_bytes())["policy"]
    floor = policy["coverage"]
    shocks = {
        r["test"]: r
        for r in read_csv("finance-tests")
        if (r["network"], r["structure"]) == ("Order1", "proposed")
    }
    both = shocks["both"]
    first_year = years[years_build]
    loss = 1 - float(both["paid"]) / t["daily"]
    available = float(both["first_year_cfads_m"])
    power = first_year["cfads"] - loss * first_year["receipts"] - available
    margins = []
    for age, y in enumerate(years[years_build:]):
        if y["service"]:
            extra = (y["bank_interest"] + y["bank_principal"]) * step / f["bank"]
            cash = y["cfads"] - loss * y["receipts"] - power * (1 + t["costs"]) ** age
            margins.append(cash / (y["service"] + extra))
    test.assertAlmostEqual(f["stress_cover"], float(both["cover"]))
    check("Summary", "C28 C29", t["coverage"], float(shocks["lower demand"]["cover"]))
    check("Summary", "C30 C31 C32", f["stress_cover"], floor, min(margins))
    check(
        "Forecast",
        "K112 K113 K77",
        float(both["first_six_months_cover"]),
        available / first_year["service"],
        -float(both["second_payment_gap_m"]),
    )

    # Sale after the year 7 dividend, before any year 8 cash. Only sold shares count.
    test.assertIn("Returns row 79", text("Summary", "B46"))
    test.assertIn("Iraq Stock Exchange (ISX)", text("Returns", "B79"))
    test.assertIn("IRRs exclude any sale", text("Returns", "B94"))
    listing = tomllib.loads((ROOT / "raises.toml").read_text())["listing"]
    sale_year = listing["example_year"]
    test.assertEqual((sale_year, listing["stake"], listing["partial"]), (7, stake, 0.5))
    hurdle = policy["hurdle"]
    check("Returns", "C82 G82 K82 K90 K91", stake, sale_year, hurdle, 0, 0)
    for row, fraction in ((85, listing["partial"]), (86, 1.0)):
        test.assertEqual(float(text("Returns", f"C{row}")), fraction)
        sold = stake * fraction
        check("Returns", f"D{row} E{row}", sold, stake - sold)
        for columns, rate in (("FGH", 0), ("IJK", hurdle)):
            # Compound start-of-year calls one year longer than end-year dividends.
            calls = fsum(
                y["equity"] * (1 + rate) ** (sale_year + 1 - y["year"])
                for y in years[:sale_year]
            )
            payouts = fsum(
                y["paid_out"] * (1 + rate) ** (sale_year - y["year"])
                for y in years[:sale_year]
            )
            amounts = calls, payouts, max(0, calls - payouts)
            refs = " ".join(f"{col}{row}" for col in columns)
            check("Returns", refs, *(v * sold * 1e6 for v in amounts))

    # The four fares use the same paid journeys. Blank overrides restore the plan.
    test.assertIn(fare, text("Summary", "B25"))
    test.assertIn("29 December 2026", text(fare, "B93"))
    for cell in ("C34", "G34"):
        test.assertIsNone(text(fare, cell))
    opening = tomllib.loads((ROOT / "opening.toml").read_text())
    market = tomllib.loads((ROOT.parent / "Baghdad/iraq-market.toml").read_text())
    days, ramp = opening["service"]["equivalent_days"], policy["ramp"][0]
    rate = market["currency"]["iqd_per_usd"]
    keep = opening["finance"]["conversion_stress"]
    trips, debt = first_year["trips_m"], first_year["service"]
    principal = first_year["bank_principal"] + first_year["buyer_principal"]
    interest = first_year["bank_interest"] + first_year["buyer_interest"]
    fixed = first_year["operating"] + first_year["provision"]
    target = fixed + floor * debt
    minimum = target / trips
    check(fare, "C8 C9 C10 C11 C12", t["daily"], ramp, days, trips * 1e6 / days, trips)
    check(fare, "G10 G11 G12", principal, interest, debt)
    check(fare, "K8 K10 K11 K12", floor, target, minimum, ceil(100 * minimum) / 100)
    inputs = dict(C40=rate, G40=2, K40=22, C41=4, K41=keep)
    for ref, value in inputs.items():
        test.assertEqual(float(text(fare, ref)), value, ref)

    def review(row, columns, *values):
        check(fare, " ".join(f"{c}{row}" for c in columns), *values)

    for i, price in enumerate((t["ticket"], 1.8, 1.5, 1.0, t["ticket"])):
        test.assertEqual(float(text(fare, f"C{17+i}")), price)
        income = trips * price
        net = income - fixed
        need = target / price * 1e6 / days
        monthly = price * rate * 2 * 22
        fx_cover = (income * keep - fixed) / debt
        gap = max(0, service[n] - net / 4, peak - net / 2)
        review(17 + i, "EHJK", income, net, net - debt, net / debt)
        review(25 + i, "HIJ", ceil(need), ceil(need / ramp), target / income - 1)
        review(44 + i, "GJK", monthly, price * rate * 2 * 4, monthly * 4)
        review(53 + i, "IK", fx_cover, ceil(100 * minimum / keep) / 100)
        review(78 + i, "JK", gap, net / 2 / peak)
    carry = float(both["first_payment_surplus_m"])
    shortfall = float(both["second_payment_gap_m"])
    review(63, "BIJ", n + 1, service[n], carry)
    review(64, "BIJ", n + 2, service[n + 1], -shortfall)
    check(fare, "K65 K66", float(both["first_six_months_cover"]), available / debt)
    check(fare, "K69 C70", carry - shortfall, max(0, shortfall - carry))
    review(71, "CGK", peak, f["working"], float(both["working_m"]) - f["working"])
    review(72, "CG", f["total"], t["temporary_shortfall"])
    for row in range(86, 90):
        review(row, "CGK", 0, 0, 0)

    charges = "undrawn_fee build_interest working deposit_reserve uses"
    for i, row in enumerate(q[:n]):
        row_values("Funding", i + 43 + n, "GHIJK", row, charges)
        row_values("Basis", i + 153, "GHI", row, "receipts operating provision")
    for i, y in enumerate(years[:years_build]):
        r, call = i + 8, y["equity"]
        test.assertAlmostEqual(call, y["uses"] - y["buyer_draw"] - y["bank_draw"])
        check("Summary", f"C{i+19} F{i+19}", call, call * dollars)
        check(
            "Funding",
            f"B{r} E{r} F{r} G{r} I{r} J{r}",
            12 * i,
            call,
            y["buyer_draw"],
            y["bank_draw"],
            y["uses"],
            0,
        )
    for i in range(len(years) + 1):
        r = 8 + i
        paid = years[i]["equity"] if i < len(years) else 0
        dividend = years[i - 1]["paid_out"] if i else 0
        check("Returns", f"B{r} C{r} F{r} G{r}", i, paid, dividend, dividend - paid)
        check("Returns", f"I{r} J{r}", paid * dollars, dividend * dollars)
    cols = list("DEFGHIJKLMNOPQRSTUVWXYZ") + ["A" + c for c in "ABCDEFGHIJKL"]
    rows = {
        10: "receipts",
        13: "cfads",
        14: "service",
        23: "buyer_principal",
        30: "bank_principal",
        53: "paid_out",
        55: "cash",
        59: "equity",
        68: "residual",
    }
    for col, y in zip(cols, years, strict=True):
        for row, key in rows.items():
            check("Forecast", f"{col}{row}", y[key])
    routes = {r["line"]: r for r in bid["routes"]}
    for i, line in enumerate(lines, 35):
        test.assertEqual(text("Summary", f"B{i}").split()[0], line)
        check("Summary", f"C{i}", routes[line]["earn_month"])
    check("Summary", "C40 F40", order["transfers"], len(access["sites"]))
    test.assertIn("T02", text("Summary", "B6"))
    note = text("Summary", "B42")
    test.assertIn("on hold", note)
    test.assertIn("eight-service", note)
    for line in network["next"]:
        test.assertIn(line, note)
    check("Summary", "F35 F36 F37 F38", t["km"], f["sites"], order["fleet"], t["daily"])
    check("Summary", "C39 F39", t["ticket"], t["interval"] / 60)
    check("Basis", "C27 C93", n, len(access["sites"]))
    check("Basis", "C97 C98", access["links"], access["connection_points"])
    check("Basis", "C101 C104", access["approach_m"], access["land_m2"] / 1e4)
    check("Basis", "H113 G96", access["empty_km_year"], access["direct_m"])
    upkeep = order["rates"][t["pricing"]]["upkeep"]
    check("Basis", "G104", upkeep["depot_movements"])
    printed = [text("Basis", f"B{i}") for i in range(8, 12)]
    test.assertCountEqual(printed, lines)
    for i, line in enumerate(printed):
        r = routes[line]
        test.assertEqual(text("Basis", f"B{109+i}"), line)
        row_values("Basis", 8 + i, "HI", r, "earn_month first_fare_quarter")
        check("Basis", f"G{109+i}", access["empty_km_day"][line])
    start = 156 + n
    allocation = start + len(access["sites"]) + 6
    movements = allocation + len(access["sites"]) + 5
    for row, site in enumerate(access["sites"], start):
        test.assertEqual(text("Basis", f"B{row}"), site["id"])
        test.assertEqual(text("Basis", f"C{row}"), site["trunk"])
        pos = row - start + allocation
        row_values("Basis", pos, "DEFG", site, "working assigned bays required_m2")
        fields = "turnout_km centre_km length_m width_m latitude longitude"
        row_values("Basis", row, "DEFGHI", site, fields)
    for row, move in enumerate(access["movements"], movements):
        test.assertEqual(text("Basis", f"B{row}"), move["station"] or "Direct")
        test.assertEqual(text("Basis", f"C{row}"), move["line"])
        test.assertEqual(text("Basis", f"D{row}"), move["depot"])
        row_values("Basis", row, "EFG", move, "working assigned empty_km_day")
        if move["station"]:
            contact = access["contacts"][move["station"]]
            row_values("Basis", row, "HI", contact, "trunk_km branch_km")
    road = movements + len(access["movements"]) + 5
    for i, site in enumerate(access["sites"], road):
        test.assertEqual(text("Basis", f"C{i}"), site["trunk"])
        row_values(
            "Basis",
            i,
            "DEFGH",
            site,
            "road_gap_m road_m road_m2 road_usd_m road_cost_m",
        )
        test.assertEqual(str(site["road_way"]), text("Basis", f"I{i}"))
    end = road + len(access["sites"])
    build = order["rates"][t["pricing"]]["build"]
    check(
        "Basis",
        f"H{end} C{end+3} H{end+6}",
        access["road_cost_m"],
        build["parallel_delivery"],
        access["enquiry_m2"] / 1e4,
    )

    junction = end + 9
    junctions = len(access["sites"]) + 2 * len(access["contacts"])
    test.assertEqual(access["junctions"], junctions)
    test.assertEqual(access["crossovers"], junctions)
    test.assertEqual(access["connection_points"], junctions + 2 * access["crossovers"])
    check(
        "Basis",
        f"C{junction+1} H{junction+1} C{junction+2} H{junction+2}",
        len(access["contacts"]),
        junctions,
        access["crossovers"],
        2 * access["crossovers"],
    )
    check(
        "Basis",
        f"H{junction+5} H{junction+6} C{junction+7} G103",
        access["junction_usd"] / 1e6,
        access["direct_m"],
        build["depot_links"],
        access["maintenance_m"],
    )
    for cell in ("C97", "C98", "G95", "G103", f"H{junction+5}", f"H{end}"):
        test.assertTrue(tabs["Basis"][cell].findtext("{*}f"), cell)
    for site in access["sites"]:
        test.assertIn(site["trunk"], text("Summary", "E40"))

    features = json.loads((STAGE / "network.geojson").read_bytes())["features"]
    calls = {
        p["properties"]["line"]: p["properties"]["calls"]
        for p in features
        if p["geometry"]["type"] == "LineString"
    }
    points = {
        p["properties"]["id"]: p for p in features if p["geometry"]["type"] == "Point"
    }
    transfers = sorted(
        s
        for s, p in points.items()
        if len(set(p["properties"]["lines"]).intersection(lines)) > 1
    )
    test.assertEqual(len(transfers), order["transfers"])
    for i, station in enumerate(transfers, junction + 14):
        (other,) = (line for line in lines if line != "M09" and station in calls[line])
        test.assertEqual(text("Basis", f"B{i}"), station)
        test.assertEqual(text("Basis", f"C{i}"), other)
        lon, lat = points[station]["geometry"]["coordinates"]
        ring, branch = calls["M09"].index(station) + 1, calls[other].index(station) + 1
        first = max(routes[x]["first_fare_quarter"] for x in ("M09", other))
        check("Basis", f"D{i} E{i} F{i} G{i} H{i}", ring, branch, first, lat, lon)
        link = access["contacts"].get(station)
        test.assertEqual(
            text("Basis", f"I{i}"),
            "Yard " + link["depot"] if link else "Passenger transfer only",
        )

    vision = junction + 22
    issue = model["issue"]
    test.assertFalse(model["with_extension"]["terms"]["screen"])
    test.assertFalse(issue["possible"])
    test.assertGreater(issue["minimum"], issue["maximum"])
    (group,) = (x for x in issue["groups"] if x["stage"] == 1)
    check(
        "Basis",
        f"C{vision+2} H{vision+2} H{vision+3}",
        orders[1]["km"],
        orders[1]["sites"],
        orders[1]["transfers"],
    )
    check(
        "Basis",
        f"C{vision+6} H{vision+6} H{vision+7} H{vision+8}",
        issue["minimum"],
        issue["maximum"],
        group["gain"],
        group["irr"],
    )
    risk = vision + 13
    names = (
        "central",
        "lower demand",
        "weak sun",
        "both",
        "no interim fares",
        "after last train",
        "previous timing",
        "crew delay",
        "build inflation",
        "joint cost delay",
    )
    test.assertCountEqual(shocks, names)
    for row, key in enumerate(names, risk + 2):
        check("Basis", f"C{row}", float(shocks[key]["opening_quarter"]) / 4)
        row_values(
            "Basis",
            row,
            "DEFGHI",
            shocks[key],
            "first_cash_quarter funding_m equity_m cover irr npv_m",
        )
    for row, limit in enumerate((min, max), risk + 12):
        for col, field in zip("GHI", ("cover", "irr", "npv_m")):
            check(
                "Basis", f"{col}{row}", limit(float(x[field]) for x in shocks.values())
            )
    row_values(
        "Basis",
        risk + 16,
        "CH",
        shocks["joint cost delay"],
        "after_two_calls_irr after_two_calls_npv_m",
    )
    for row in range(82, 90):
        check("Basis", f"E{row}", 0)


class CommercialProgramme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((STAGE / "plan.json").read_bytes())
        cls.first, cls.both = cls.model["orders"]["300"]
        cls.records = json.loads((RESERVE / "basis.json").read_bytes())

    def test_stage_one_capital_workbook(self):
        path = ROOT / "Iraqi-Railway-Company" / "Baghdad-capital.xlsx"
        check_capital_workbook(self, path, self.model, self.first)

    def test_worker_receipts_and_net_new_cash(self):
        wages = {x["trade"]: x for x in installation.wage_terms()}
        skilled = wages["skilled"]
        self.assertEqual(skilled["basic_iqd"], 150000)
        self.assertEqual(skilled["worker_iqd"], 174375)
        self.assertAlmostEqual(skilled["price_usd"], 174375 * 1.35 / factory.FX)
        for o in (self.first, self.both):
            field = o["delivery"]["installation"]
            costs = o["rates"][factory.BASIS]
            rows = field["jobs"]
            self.assertEqual(len({v["job"] for v in rows}), 26)
            for v in rows:
                self.assertAlmostEqual(
                    v["loaded_m"],
                    v["raw_wages_m"] * 2 * (1 + 0.10 + 0.25 * 0.25) * 1.35,
                )
                self.assertAlmostEqual(
                    v["loaded_m"] + v["local_operated_plant_m"],
                    v["inside_rate_m"] + v["extra_m"],
                )
            self.assertAlmostEqual(
                fsum(v["extra_m"] for v in rows), costs["build"][installation.BILL]
            )
            self.assertAlmostEqual(fsum(costs["build"].values()), costs["installed"])
            self.assertGreater(field["transport_m"], 0)
            self.assertFalse(field["supplier_accepted"])

    def test_credit_night_premium_and_charge_split_casting_once(self):
        prior = 0
        for stage, order, extra in ((1, self.first, 0), (2, self.both, 152)):
            flow = order["delivery"]["workforce"]
            self.assertEqual(flow["split_casting_hours"], extra)
            jobs = order["programme_bid"]["fronts_detail"]
            self.assertAlmostEqual(
                fsum(v["method_hours"] for v in jobs),
                flow["paid_deck_and_casting_hours"] - prior,
            )
            prior = flow["paid_deck_and_casting_hours"]
            hours, credit = installation.launcher_credit(flow)
            self.assertAlmostEqual(credit, hours * 8 * 1.1)
            (launcher,) = [
                v
                for v in order["delivery"]["installation"]["jobs"]
                if v["job"] == "launcher"
            ]
            self.assertAlmostEqual(launcher["inside_rate_m"] * 1e6, credit)
            with self.assertRaises(ValueError):
                installation.launcher_credit(
                    dict(flow, paid_rail_fed_erection_hours=hours + 1)
                )
        with self.assertRaises(ValueError):
            parallel.install([deepcopy(self.first)])

    def test_production_after_resource_loss(self):
        for order in (self.first, self.both):
            shop = order["delivery"]["vehicle"]["works"]
            site, plan = shop["site"], shop["plan"]
            self.assertEqual(plan["capacity_sets"], ceil(order["fleet"] * 1.25))
            self.assertTrue(plan["passes_queue"])
            self.assertEqual(len(plan["set_days"]), plan["capacity_sets"])
            self.assertLessEqual(
                plan["final_day"] + industrial.T["days_handover"], plan["days"]
            )
            self.assertEqual(sum(site["areas"].values()), site["floor_m2"])
            self.assertGreaterEqual(
                site["remaining_kw"], 1.1 * site["estimated_peak_kw"]
            )
            self.assertGreaterEqual(
                site["land_m2"], site["track_strip_m2"] + site["plot_m2"]
            )
            self.assertGreaterEqual(
                site["areas"]["free_bays"], site["extra_storage_m2"]
            )
            self.assertGreaterEqual(
                site["shutdown_kw"], site["estimated_peak_kw"] * 0.25
            )
            self.assertAlmostEqual(
                fsum(x["addition_usd"] for x in shop["bill"]["items"]) / 1e6,
                shop["bill"]["add_m"],
            )
            self.assertAlmostEqual(
                fsum(x["additional_hire_usd"] for x in plan["lanes"]),
                plan["hire_reserve_usd"],
            )
            for lane in plan["lanes"]:
                self.assertLessEqual(lane["utilisation"], lane["max_share"] + 1e-8)
                self.assertGreaterEqual(
                    lane["extra_setup_h"] + lane["funded_setup_h"],
                    lane["setup_h"] * lane["ordered"],
                )
                if lane["resource"] not in (industrial.ROAD, industrial.CRANE):
                    self.assertEqual(lane["standby_shifts"], 0)

    def test_separate_test_strip_and_storage_before_full_depot(self):
        previous = 0
        for order in (self.first, self.both):
            bid = order["programme_bid"]
            self.assertGreaterEqual(bid["series_start"], previous)
            previous = bid["series_finish"]
            teams = defaultdict(float)
            end = 0
            for booking in bid["strip_bookings"]:
                k = booking["team"]
                self.assertGreaterEqual(
                    booking["inspection_start"],
                    max(teams[k], booking["factory_exit_month"]),
                )
                self.assertGreaterEqual(
                    booking["strip_start"], max(end, booking["inspection_start"])
                )
                end = teams[k] = booking["strip_end"]
                self.assertGreaterEqual(
                    booking["individual_test_month"], max(bid["stabling_ready"], end)
                )
            demand = max(
                sum(
                    t <= day < u
                    for t, u in zip(bid["deliveries"], bid["passes"], strict=True)
                )
                for day in bid["deliveries"]
            )
            self.assertEqual(demand, bid["max_dispatch"])
            self.assertLessEqual(
                demand, order["delivery"]["vehicle"]["works"]["site"]["storage_sets"]
            )
            with self.assertRaises(ValueError):
                parallel.acceptance(
                    bid["deliveries"],
                    {"storage_sets": demand - 1},
                    bid["series_start"],
                    1,
                )
        self.assertGreater(self.first["programme_bid"]["stabled_before_workshop"], 0)

    def test_use_complete_bays_and_thermal_cycle_allowance(self):
        for order in (self.first, self.both):
            p = order["programme_bid"]
            for r in p["routes"]:
                lots = [v for v in p["lots"] if v["line"] == r["line"]]
                self.assertAlmostEqual(
                    fsum(v["track_m"] for v in lots), r["km"] * 2000, places=2
                )
                for lot in lots:
                    self.assertGreaterEqual(
                        lot["available_track_m"] + 0.002, lot["installed_to_m"]
                    )
                    self.assertLessEqual(lot["release"], lot["start"])
                if r["line"] == "U01":
                    self.assertGreaterEqual(lots[0]["start"], r["deck"])
                self.assertGreaterEqual(
                    lots[0]["release"], p["start"] + 6 + 28 / parallel.d.MONTH
                )
                self.assertGreaterEqual(
                    r["integrated_start"],
                    max(
                        r[k]
                        for k in (
                            "rail",
                            "stock",
                            "power",
                            "platforms",
                            "depot",
                            "type_proof",
                        )
                    )
                    + 2,
                )
                self.assertEqual(r["earn_month"] - r["integrated_start"], 6)
                self.assertFalse(r["authorisation"])
        rotation = self.first["programme_bid"]["battery_rotation"]
        self.assertEqual({x["line"] for x in rotation}, {"M09", "T01", "T02", "T03"})
        for case in rotation:
            self.assertEqual(case["first_month"], 48 if case["line"] == "T02" else 45)
            self.assertEqual(case["first_renewal_month"], 84)
            self.assertLess(case["rotated_cycles"], case["fixed_cycles"])
            self.assertLess(case["rotated_cycles"], case["cycle_limit"])
            self.assertEqual(case["required_in_rotation"], case["working"])
        ring = next(x for x in rotation if x["line"] == "M09")
        self.assertEqual((ring["working"], ring["assigned"]), (42, 51))
        self.assertAlmostEqual(ring["fixed_cycles"], 5358.39406, 4)
        self.assertLess(ring["cycle_limit"] - ring["fixed_cycles"], 150)

    def test_sources_repayment_and_actual_first_sale(self):
        for label in ("first", "with_extension"):
            for cap, o in zip(self.model[label]["facilities"], (self.first, self.both)):
                self.assertEqual(cap["order"], o["reserve_id"])
                self.assertEqual(cap["parent_assembly"], o["assembly"])
                self.assertEqual(cap["reserve_evaluation"], o["reserve_evaluation"])
                self.assertNotEqual(cap["finance_evaluation"], cap["order"])
                self.assertAlmostEqual(cap["buyer"], 0.85 * cap["contract"])
                self.assertAlmostEqual(
                    cap["total"], cap["equity"] + cap["buyer"] + cap["bank"]
                )
                self.assertAlmostEqual(cap["equity"], cap["partner"] + cap["anchor"])
                self.assertGreater(cap["total"], 2000)
        q = [x for x in read_csv("quarterly", STAGE) if x["case"] == "first only"]
        self.assertEqual(len(q), 35 * 4)
        self.assertEqual(next(int(x["q"]) for x in q if float(x["receipts"]) > 0), 16)
        self.assertLess(max(abs(float(x["residual"])) for x in q), 0.000001)
        self.assertAlmostEqual(sum(float(x["equity"]) for x in q[:4]), 439.4, places=1)
        tests = {
            (x["structure"], x["test"], x["network"]): x
            for x in read_csv("finance-tests")
        }
        stress = tests["proposed", "crew delay", "Order1"]
        self.assertGreater(int(stress["opening_quarter"]), 16)
        self.assertEqual(float(stress["early_gross_m"]), 0)
        self.assertLess(
            float(tests["proposed", "central", "Order2"]["incremental_cover"]), 1
        )
        safe = tests["incremental cover", "both", "Order2"]
        self.assertGreaterEqual(float(safe["incremental_cover"]), 1.30)
        self.assertGreater(float(safe["equity_m"]), 1200)
        self.assertFalse(
            self.model["financial_close"] or self.model["construction_release"]
        )

    def test_depot_access_needs_connected_ground_sites_and_empty_running(self):
        site = self.first["programme_bid"]
        access = site["depot_access"]
        self.assertFalse(access["land_secured"] or access["train_path_proved"])
        dates = {r["line"]: r["earn_month"] for r in site["routes"]}
        self.assertEqual(dates, dict(T01=45, T03=45, M09=45, T02=48))
        self.assertEqual(
            {v["trunk"] for v in access["contacts"].values()}, {"T01", "T03"}
        )
        self.assertEqual(access["links"], 5)
        self.assertEqual(access["crossovers"], 7)
        self.assertEqual(access["connection_points"], 21)
        self.assertEqual(access["approach_m"], 3000)
        self.assertEqual(access["land_m2"], 186832)
        self.assertEqual(access["enquiry_m2"], 243100)
        self.assertAlmostEqual(access["direct_m"], 10.482)
        self.assertAlmostEqual(
            access["empty_km_year"], 365 * fsum(access["empty_km_day"].values())
        )
        self.assertAlmostEqual(access["grid_gwh"], 67.2392, 4)
        yards = {x["id"]: x for x in access["sites"]}
        self.assertEqual(
            [(x["assigned"], x["bays"], x["road_m"]) for x in yards.values()],
            [(75, 8, 50), (69, 7, 550), (80, 8, 250)],
        )
        self.assertAlmostEqual(
            access["road_cost_m"], 850 * yards["B"]["road_usd_m"] / 1e6
        )
        self.assertAlmostEqual(yards["B"]["turnout_km"], 71.15)
        for phase in (self.first, self.both):
            ac = phase["programme_bid"]["depot_access"]
            for s in ac["sites"]:
                self.assertLess(s["required_m2"], s["length_m"] * s["width_m"])
                self.assertGreaterEqual(s["road_m"], s["road_gap_m"] * 1.25)
                self.assertGreaterEqual(s["bays"], yards.get(s["id"], s)["bays"])
                self.assertEqual(
                    sum(
                        x["assigned"] for x in ac["movements"] if x["depot"] == s["id"]
                    ),
                    s["assigned"],
                )
            self.assertEqual(sum(s["assigned"] for s in ac["sites"]), phase["fleet"])
            self.assertEqual(
                sum(s["bays"] for s in ac["sites"]),
                phase["delivery"]["vehicle"]["maintenance_bays"],
            )
        duties = [m for m in access["movements"] if m["line"] == "M09"]
        self.assertEqual(
            [(m["outbound"], m["inbound"]) for m in duties], [(12, 12), (9, 9)]
        )
        km = 0
        for k, v in access["contacts"].items():
            self.assertEqual(k, v["station"])
            rail = abs(yards[v["depot"]]["turnout_km"] - v["trunk_km"])
            km += 2 * v["working"] * (rail + 1.2)
        self.assertAlmostEqual(access["empty_km_day"]["M09"], km)
        for route in site["routes"]:
            line = route["line"]
            if line != "M09":
                self.assertAlmostEqual(
                    access["empty_km_day"][line], route["working"] * (route["km"] + 1.2)
                )
        spec = parallel.T["depot_access"]
        base = dict(spec, leads=[s for s in spec["leads"] if s["stage"] == 1])
        case, full = parallel.stage_access.stages()
        parallel.check_depot_survey(case, base)
        parallel.check_depot_survey(full, dict(spec, candidate=spec["full_candidate"]))
        bad = deepcopy(base)
        bad["leads"][0]["longitude"] += 0.01
        with self.assertRaisesRegex(ValueError, "survey plot"):
            parallel.check_depot_survey(case, bad)
        badcase = deepcopy(case)
        ref = next(iter(access["contacts"]))
        badcase["net"]["stations"][ref]["coordinates"] = [0, 0]
        with self.assertRaisesRegex(ValueError, "mapped interchange"):
            parallel.check_depot_survey(badcase, base)

    def test_depot_capacity_and_one_way_empty_train_paths(self):
        lengths = {}
        for phase, expected in (
            (self.first, dict(T01=19 + 24, T02=29, T03=24 + 18)),
            (
                self.both,
                dict(T01=19 + 24, T02=29 + 8, T03=24 + 18 + 22 + 44, T04=27 + 4 + 10),
            ),
        ):
            bid = phase["programme_bid"]
            lengths.update((x["line"], x["km"]) for x in bid["routes"])
            ac = bid["depot_access"]
            loads = parallel.dispatch_loads(
                ac["sites"], ac["contacts"], ac["movements"], lengths
            )
            self.assertEqual(loads, ac["dispatch_loads"])
            self.assertEqual({k: v["trains"] for k, v in loads.items()}, expected)
            self.assertAlmostEqual(loads["T03"]["from_km"], 58.96)
        self.assertAlmostEqual(loads["T03"]["to_km"], 48.27225, 5)
        with self.assertRaisesRegex(ValueError, "outside the route"):
            parallel.dispatch_loads(
                ac["sites"], ac["contacts"], ac["movements"], dict(lengths, T02=60)
            )
        first = self.first["programme_bid"]["depot_access"]
        yard = next(s for s in first["sites"] if s["trunk"] == "T02")
        self.assertEqual(yard["assigned"] - yard["working"], 11)
        self.assertTrue(all(x["trunk"] != "T02" for x in first["contacts"].values()))

    def test_extension_keeps_paid_workshop_bays_and_tracks_price_separately(self):
        old = dict(A=dict(bays=7), B=dict(bays=7), C=dict(bays=8))
        n = dict(A=72, B=74, C=76, D=76, E=77)
        bays = parallel.workshop_allocation(n, 38, old)
        self.assertEqual(sum(bays.values()), 38)
        self.assertEqual(bays["C"], 8)
        with self.assertRaises(ValueError):
            parallel.workshop_allocation(n, 22, old)
        ac = self.first["programme_bid"]["depot_access"]
        changed = deepcopy(ac)
        changed["sites"][0]["road_cost_m"] += 1
        self.assertEqual(parallel.access_id("a", ac), parallel.access_id("a", changed))
        changed["sites"][0]["road_m"] += 50
        self.assertNotEqual(
            parallel.access_id("a", ac), parallel.access_id("a", changed)
        )

    def test_subscription_follows_invoices_after_loans(self):
        case = self.model["first"]
        (f,) = case["facilities"]
        self.assertEqual(f, self.model["with_extension"]["facilities"][0])
        self.assertNotIn("historical", self.model["guidance"])
        self.assertEqual(f["subscriptions"], "pro_rata")
        self.assertEqual(set(case["investors"]), {"all", "start_investor"})
        self.assertAlmostEqual(case["investors"]["all"]["paid"], f["equity"])
        self.assertAlmostEqual(f["equity"], f["total"] - f["buyer"] - f["bank"])
        self.assertAlmostEqual(f["fresh_at_close"], f["first_year_cash"] - f["seed"])
        payins = case["annual"]
        self.assertAlmostEqual(f["first_year_cash"], payins[0]["equity"])
        self.assertAlmostEqual(f["later_calls"], fsum(r["equity"] for r in payins[1:]))
        # A different percentage changes dollars, never yield or schedule.
        for fraction in (0.01, 0.245, 1.0):
            balance = 0
            for x in payins:
                need = x["uses"] - x["buyer_draw"] - x["bank_draw"]
                self.assertAlmostEqual(x["equity"], need)
                balance = (balance + fraction * need) * (
                    1 + case["terms"]["irr"]
                ) - fraction * x["paid_out"]
            self.assertAlmostEqual(balance, 0, delta=0.00001)
        self.assertEqual(next(x["year"] for x in payins if x["paid_out"] > 0), 5)
        self.assertTrue(all(x["receipts"] == 0 for x in payins[:3]))

    def test_buyer_credit_is_on_exports_and_a_whole_railway_loan_fails(self):
        from . import reserve_funding, raises

        case = self.model["first"]
        (f,) = case["facilities"]
        stress = next(
            r
            for r in read_csv("finance-tests")
            if (r["network"], r["structure"], r["test"])
            == ("Order1", "proposed", "both")
        )
        enquiry = reserve_funding.export_request(self.first, case, stress)
        self.assertEqual(len(enquiry["items"]), 7)
        self.assertAlmostEqual(
            f["contract"], fsum(v["included"] for v in enquiry["items"]) * 1.02
        )
        self.assertAlmostEqual(f["buyer"], 0.85 * f["contract"])
        self.assertAlmostEqual(f["deposit"], 0.15 * f["contract"])
        self.assertAlmostEqual(enquiry["local_limit"], 0.5 * f["contract"])
        self.assertAlmostEqual(f["equity"] + f["buyer"] + f["bank"], f["total"])
        # Independently price two equal-principal instalments with reducing interest.
        amount = 0.85 * f["installed"]
        instalment = amount / (2 * f["export_term"])
        payment = 2 * instalment + (2 * amount - instalment) * raises.RATE / 2
        self.assertAlmostEqual(enquiry["principal"], amount)
        self.assertAlmostEqual(enquiry["service"], payment)
        self.assertLess(enquiry["downside"], enquiry["available"])
        self.assertLess(enquiry["available"], payment)
        self.assertAlmostEqual(
            enquiry["downside"] / float(stress["first_year_service_m"]),
            float(stress["cover"]),
            places=7,
        )
        with self.assertRaisesRegex(ValueError, "purchase schedule"):
            reserve_funding.export_request(
                self.first, dict(case, facilities=[dict(f, buyer=amount)]), stress
            )
        with self.assertRaisesRegex(ValueError, "same first year"):
            reserve_funding.export_request(
                self.first, case, dict(stress, opening_quarter=12)
            )

    def test_combined_downside_binds_loan_before_any_equity_is_assumed(self):
        from . import raises, reserve_funding

        case = self.model["first"]
        (f,) = case["facilities"]
        stress = next(
            x
            for x in read_csv("finance-tests")
            if (x["network"], x["structure"], x["test"])
            == ("Order1", "proposed", "both")
        )
        self.assertAlmostEqual(f["stress_cover"], float(stress["cover"]))
        self.assertGreaterEqual(f["stress_cover"], raises.MIN_COVER)
        # The local loan has a level quarterly payment. Calculate its limit
        # independently from the binding year's joint downside.
        x = case["annual"][case["terms"]["low_year"] - 1]
        unit = (x["bank_interest"] + x["bank_principal"]) / f["bank"]
        cfads = x["service"] * float(stress["cover"])
        step = self.model["guidance"]["subscriptions"]["local_loan_step_m"]
        self.assertLess(cfads / (x["service"] + unit * step), raises.MIN_COVER)
        self.assertEqual(f["bank"] % step, 0)
        orders = [self.first, self.both]
        weak = reserve_funding.weak_sun(orders)
        with self.assertRaisesRegex(ValueError, "already charged"):
            reserve_funding.weak_sun(weak)
        self.assertFalse(any(x.get("sun_loss_priced") for x in orders))

    def test_opening_coverage_does_not_skip_a_quarter_with_no_instalment(self):
        from .reserve_funding import opening_coverage

        q = [
            dict(q=i + 1, cfads=30 + i, service=v) for i, v in enumerate((0, 40, 0, 45))
        ]
        window = opening_coverage(q, 0)
        self.assertEqual(window["first_six_months_service_m"], 40)
        self.assertEqual(window["first_six_months_cover"], 61 / 40)
        self.assertEqual(window["first_payment_quarter"], 2)
        self.assertEqual(window["second_payment_quarter"], 4)
        self.assertEqual(window["second_payment_gap_m"], 12)
        with self.assertRaisesRegex(ValueError, "consecutive"):
            opening_coverage(q[1:], 0)
        q[1]["service"] = 0
        self.assertIsNone(opening_coverage(q, 0)["first_six_months_cover"])
        self.assertIsNone(opening_coverage(q, 0)["second_payment_gap_m"])

    def test_reserve_and_delayed_investor_timing(self):
        from . import raises, reserve_funding

        q = [r for r in read_csv("quarterly") if r["case"] == "first only"]
        (f,) = self.model["first"]["facilities"]
        counts = raises.REQUEST["debt_reserve_months"] // 3
        need = max(
            fsum(float(row["service"]) for row in q[i : i + counts])
            for i in range(len(q))
        )
        self.assertAlmostEqual(need, f["debt_reserve"])
        self.assertGreater(need, self.model["first"]["annual"][4]["service"] / 2)
        rows = {
            r["test"]: r
            for r in read_csv("finance-tests")
            if (r["network"], r["structure"]) == ("Order1", "proposed")
        }
        joint = rows["both"]
        self.assertGreaterEqual(float(joint["cover"]), raises.MIN_COVER)
        self.assertLess(float(joint["first_six_months_cover"]), raises.MIN_COVER)
        self.assertGreater(float(joint["second_payment_gap_m"]), 0)
        self.assertGreater(
            float(joint["first_payment_surplus_m"]),
            float(joint["second_payment_gap_m"]),
        )
        delayed = rows["joint cost delay"]
        calls = [float(x) for x in delayed["after_two_calls_m"].split("|")]
        self.assertEqual(len(calls), 6)
        self.assertAlmostEqual(fsum(calls), float(delayed["equity_m"]))
        for year, amount in zip(
            self.model["first"]["annual"][:2], calls[:2], strict=True
        ):
            self.assertAlmostEqual(amount, year["equity"])
        self.assertLess(float(delayed["after_two_calls_irr"]), raises.HURDLE)
        self.assertLess(float(delayed["after_two_calls_npv_m"]), 0)
        self.assertLess(float(delayed["irr"]), raises.HURDLE)
        self.assertLess(float(delayed["after_two_calls_irr"]), float(delayed["irr"]))
        self.assertGreater(self.model["first"]["terms"]["irr"], raises.HURDLE)
        # No delay means no change to the dated investor cash.
        case = self.model["first"]
        self.assertAlmostEqual(
            reserve_funding.paid_before_delay(case, case)["irr"], case["terms"]["irr"]
        )

    def test_hourly_balance_and_same_candidate(self):
        groups = self.records["cases"]
        self.assertEqual(len(groups), 23)
        for alternatives in groups.values():
            self.assertEqual(set(alternatives), {"minimum", "resilient", "expansion"})
            self.assertEqual(len({v["candidate"] for v in alternatives.values()}), 1)
            for v in alternatives.values():
                self.assertFalse(v["physical_acceptance"])
                self.assertEqual(v["fleet"], v["active"] + v["spare"])
        case = groups["Order1"][reserve_system.PREFERRED]
        self.assertEqual(case["physical_order"], self.first["reserve_id"])
        h = read_csv("hourly")
        self.assertEqual(len(h), 8760)
        for x in h:
            self.assertAlmostEqual(
                float(x["pv_kwh"]) * 0.75, float(x["degraded_pv_kwh"]), places=4
            )
            self.assertAlmostEqual(
                float(x["load_kwh"]),
                fsum(
                    float(x[k])
                    for k in ("railway_direct_kwh", "discharge_kwh", "grid_kwh")
                ),
                places=4,
            )
        for group, name in (
            ("grid_kwh", "normal_share"),
            ("degraded_grid_kwh", "degraded_share"),
        ):
            self.assertAlmostEqual(
                1
                - fsum(float(v[group]) for v in h)
                / fsum(float(v["load_kwh"]) for v in h),
                case[name],
                places=6,
            )
        self.assertLess(case["degraded_share"], case["normal_share"])
        self.assertFalse(case["land_covers_ultimate"])
        self.assertGreater(case["worst_shortfall_mwh"], 0)
