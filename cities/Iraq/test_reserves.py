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
    """Compare saved XLSX formulas and results with the Stage 1 ledger."""
    import tomllib
    from xml.etree import ElementTree as ET
    from zipfile import ZipFile

    tabs = {}
    with ZipFile(path) as book:
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        parts = {r.get("Id"): r.get("Target") for r in rels}
        rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        for tab in ET.fromstring(book.read("xl/workbook.xml")).find("{*}sheets"):
            part = (Path("xl") / parts[tab.get(rid)]).as_posix().lstrip("/")
            sheet = ET.fromstring(book.read(part))
            tabs[tab.get("name")] = {c.get("r"): c for c in sheet.iterfind(".//{*}c")}
    test.assertEqual(list(tabs), "Summary Funding Returns Forecast Basis".split())

    def check(sheet, refs, *values):
        for ref, value in zip(refs.split(), values, strict=True):
            label = f"{sheet}!{ref}"
            cell = tabs[sheet][ref]
            test.assertEqual(cell.get("t", "n"), "n", label)
            if sheet != "Basis" and label != "Summary!C17":
                test.assertTrue(cell.findtext("{*}f"), label)
            got = float(cell.findtext("{*}v") or "nan")
            # Amounts use $m and the selected stake uses dollars.
            tol = max(1e-8, abs(value) * 5e-13)
            test.assertAlmostEqual(got, value, delta=tol, msg=label)

    case = model["first"]
    (f,) = case["facilities"]
    years, t, pool = case["annual"], case["terms"], case["investors"]["all"]
    test.assertEqual(f["subscriptions"], "pro_rata")
    stake = 0.01  # The editable example in Summary.
    dollars = stake * 1e6
    q = [r for r in read_csv("quarterly") if r["case"] == "first only"]
    service = [float(r["service"]) for r in q]
    peak = max(map(fsum, zip(service, service[1:])))
    check("Funding", "C17 J74", peak, f["debt_reserve"])
    check("Forecast", "C106 D106 D107 G107", *service[16:18], peak, peak)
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
    check("Summary", "C17 C23 C24", stake, pool["paid"], f["fresh_at_close"])
    check("Summary", "F23 F24", pool["paid"] * dollars, f["fresh_at_close"] * dollars)
    check(
        "Summary",
        "F28 F31 F32",
        pool["irr"],
        pool["payback_year"],
        pool["npv"] * dollars,
    )
    check("Summary", "F29 F30", years[4]["paid_out"], years[4]["paid_out"] * dollars)
    check(
        "Returns", "D50 G50 E49 I49", stake, pool["irr"], pool["received"], pool["npv"]
    )
    test.assertIn("Summary!C17", tabs["Returns"]["C53"].findtext("{*}f"))
    low = years[t["low_year"] - 1]
    step = model["guidance"]["subscriptions"]["local_loan_step_m"]
    extra = (low["bank_interest"] + low["bank_principal"]) * step / f["bank"]
    cash = f["stress_cover"] * low["service"]
    floor = tomllib.loads((ROOT / "plan.toml").read_text())["coverage"]
    shocks = {
        r["test"]: r
        for r in read_csv("finance-tests")
        if (r["network"], r["structure"]) == ("Order1", "proposed")
    }
    both = shocks["both"]
    check("Summary", "C28 C29", t["coverage"], float(shocks["lower demand"]["cover"]))
    check(
        "Summary",
        "C30 C31 C32",
        f["stress_cover"],
        floor,
        cash / (low["service"] + extra),
    )
    check(
        "Forecast",
        "K112 K113 K77",
        float(both["first_six_months_cover"]),
        float(both["cover"]),
        -float(both["second_payment_gap_m"]),
    )

    for i, y in enumerate(years[:4]):
        r, call = i + 8, y["equity"]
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
    bid = order["programme_bid"]
    access = bid["depot_access"]
    dates = {r["line"]: r["earn_month"] for r in bid["routes"]}
    check("Summary", "C35 C36 C37", dates["T03"], dates["M09"], dates["M15"])
    check("Basis", "C97 C98", access["links"], access["connection_points"])
    for i, route in enumerate(bid["routes"]):
        line = route["line"]
        test.assertEqual(tabs["Basis"][f"B{8+i}"].findtext("{*}v"), line)
        check(
            "Basis", f"H{8+i} I{8+i}", route["earn_month"], route["first_fare_quarter"]
        )
        site = access["sites"][1 if line == access["trunk"] else 0]
        check(
            "Basis",
            f"D{109+i} G{109+i}",
            site["turnout_km"],
            access["empty_km_day"][line],
        )
        if line in access["contacts"]:
            check("Basis", f"E{109+i}", access["contacts"][line]["trunk_km"])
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
        case = self.first["programme_bid"]["battery_rotation"][0]
        self.assertEqual(
            (case["line"], case["first_month"], case["first_renewal_month"]),
            ("M09", 42, 84),
        )
        self.assertGreater(case["fixed_cycles"], case["cycle_limit"])
        self.assertEqual(case["required_in_rotation"], 44)
        self.assertLess(case["rotated_cycles"], case["cycle_limit"])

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
        self.assertEqual(next(int(x["q"]) for x in q if float(x["receipts"]) > 0), 15)
        self.assertLess(max(abs(float(x["residual"])) for x in q), 0.000001)
        self.assertAlmostEqual(sum(float(x["equity"]) for x in q[:4]), 289.9, places=1)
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
        self.assertEqual(min(dates.values()), dates[access["trunk"]])
        self.assertEqual(set(access["contacts"]), {"M09", "M15"})
        self.assertEqual(access["links"], 4)
        self.assertEqual(access["connection_points"], 6)
        self.assertEqual(access["approach_m"], 2400)
        self.assertAlmostEqual(access["land_m2"], 118692, places=1)
        self.assertAlmostEqual(
            access["empty_km_year"], 365 * fsum(access["empty_km_day"].values())
        )
        self.assertGreater(access["grid_gwh"], 32)
        duty = {"M09": 42, "M15": 22}
        for k, v in access["contacts"].items():
            rail = access["sites"][0]["turnout_km"] - v["trunk_km"]
            self.assertAlmostEqual(
                access["empty_km_day"][k], 2 * duty[k] * (rail + 1.2)
            )
        base = parallel.T["depot_access"]
        case = next(parallel.stage_access.stages())
        parallel.check_depot_survey(case, base)
        bad = deepcopy(base)
        bad["leads"][0]["longitude"] += 0.01
        with self.assertRaisesRegex(ValueError, "survey plot"):
            parallel.check_depot_survey(case, bad)
        badcase = deepcopy(case)
        ref = access["contacts"]["M09"]["station"]
        badcase["net"]["stations"][ref]["coordinates"] = [0, 0]
        with self.assertRaisesRegex(ValueError, "mapped interchange"):
            parallel.check_depot_survey(badcase, base)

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
        self.assertGreater(float(delayed["irr"]), raises.HURDLE)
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
