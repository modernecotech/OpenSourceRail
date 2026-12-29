"""Founder decision, overlaying one company launch on one standalone opportunity."""

from itertools import accumulate
import json, tomllib, csv
from .finance import P, lender_charges
from math import ceil
from .inputs import HERE, ROOT, study
from .construction import CONTROL, SYSTEM
from .survey import PARAM

BENCHMARK = ROOT / "campaigns/line30-affordable-benchmark.toml"
SOURCE = HERE / "mandate.toml"
REQUEST = tomllib.loads(SOURCE.read_text())
SEED = sum(REQUEST["development"].values())


def present(flows, rate):
    return sum(c / (1 + rate) ** t for t, c in enumerate(flows))


def irr(flows):
    # Only quote a nonnegative, single-crossing return.
    if sum(flows) < 0 or any(
        x < -1e-8
        for x in flows[next((i for i, v in enumerate(flows) if v > 1e-8), len(flows)) :]
    ):
        return None
    lo, hi = 0.0, 10.0
    if present(flows, hi) > 0:
        return None
    for _ in range(70):
        rate = (lo + hi) / 2
        if present(flows, rate) > 0:
            lo = rate
        else:
            hi = rate
    return (lo + hi) / 2


def equity(a, cash, mode="buyer"):
    # Alternative debt sizes retain the same rate, draw pattern, tenor and fee.
    # No assumption of eligibility for an all-debt or expanded contract.
    if "partner" in a and mode != "buyer":
        raise ValueError("Reprice both loans before changing the capital structure")
    build = a["build"]
    factor = {"buyer": 1.0, "unlevered": 0.0, "full debt": a["installed"] / a["loan"]}[
        mode
    ]
    loan = a["loan"] * factor
    payment = a["annual_payment"] * factor
    working = a["opex"] * REQUEST["working_months"] / 12 + a.get("shop_stock", 0)
    dsra = payment * REQUEST["debt_reserve_months"] / 12
    reserve = working + dsra
    # Prepay the buyer deposit and up-front charges at signing. The
    # annual invoice ledger still shows the entire construction bill. Offset
    # the advance against the equal claims, and the fees against year one.
    deposit = a.get("buyer_deposit", 0)
    signing = a.get("signing_charges", 0)
    charged = loan * P["fee"] + a.get("credit_premium", 0) + a.get("standby_fees", 0)
    flows = [-SEED - deposit - signing]
    for x in cash:
        y = x["year"]
        flows.append(
            x["equity_cash"]
            + (deposit / build if y <= build else 0)
            + (signing if y == 1 else 0)
            + (factor - 1) * (x["draw"] - x["fees"] - x["debt_service"])
            + reserve * ((y == P["years"]) - (y == build))
        )
    upfront = -sum(flows[: build + 1])
    contributions = -sum(min(0, v) for v in flows)
    surplus = sum(max(0, v) for v in flows)
    payback = next((t for t, v in enumerate(accumulate(flows)) if v >= 0), None)
    return dict(
        network=a["name"],
        case=a["scenario"],
        structure=("two loans" if a.get("partner") else mode),
        construction_cash=a["installed"] - loan,
        export_loan=a.get("buyer_loan", loan),
        bank_loan=a.get("partner", 0),
        annual_cash_yield=(
            a["steady_cash_per_trip"] * a["annual_paid_m"] / contributions
            if mode == "buyer"
            else None
        ),
        formation=SEED,
        loan=loan,
        loan_fee=charged,
        signing_cash=-flows[0],
        opening_debt=a["opening_debt"] * factor,
        annual_payment=payment,
        construction_equity=a["installed"] - loan + charged,
        working=working,
        debt_reserve=dsra,
        through_opening=upfront,
        first_year_including_seed=-sum(flows[:2]),
        later_calls=contributions - upfront,
        total_equity_calls=contributions,
        positive_cash=surplus,
        moic=surplus / contributions,
        roi=surplus / contributions - 1,
        irr=irr(flows),
        npv=present(flows, P["hurdle"]),
        payback_year=payback,
        min_dscr=a["min_dscr"] / factor if factor else None,
        first_cash_available=cash[build]["available"],
        flows=flows,
    )


def land(name, a):
    """Size a reservation for the selected service, including reserve trains."""
    s = study(name)["systems"]
    if name != a["name"] or a["fleet"] < s["service"]["fleet_trainsets"]:
        raise ValueError("Land and fleet disagree")
    return footprint(name, a, s)


def footprint(name, a, s):
    fleet = a["fleet"]
    from .factory import sizes

    dims = sizes(fleet, a["lines"])
    from . import reserve_system as rs

    mode = a.get("provision", rs.BASE)
    if "provision" in a and a.get("factory_plot_m2"):
        stock = rs.stock(fleet, a["lines"], mode)
        if a["stock_configuration"] != stock["configuration"]:
            raise ValueError("Land refers to a different production order")
        for k in ("assembly_bays", "vehicle_floor_m2"):
            dims[k] = stock[k]
    future = sizes(fleet * rs.CONFIG[mode]["depot_land_multiple"], a["lines"])
    q = s["quantities"]
    p = s["programme"]
    if (
        dims["production_years"] + REQUEST["industrial_land"]["non_production_years"]
        > a["build"]
    ):
        raise ValueError("Local production cannot fit the programme")
    return dict(
        network=name,
        **dims,
        land_fleet=future["fleet"],
        factory_plot_m2=a.get("factory_plot_m2") or dims["vehicle_floor_m2"],
        reserved_depot_m2=future["depot_m2"],
        reserved_approach_m2=future["approach_m2"],
        reserved_depots=future["depots"],
        reserved_approaches=future["approaches"],
        active_yards=p["concurrent_yard_sites"],
        precast_yard_m2=ceil(p["concurrent_yard_area_ha"] * 10000),
        ground_strip_m2=ceil(q.get("ground_m", 0) * PARAM["civil"]["ground_width_m"]),
        solar_m2=ceil(a.get("solar_m2", s["power"]["area_m2"])),
        scope="Reserve tracks and stations, depot, assembly floor, casting yards, storage and solar arrays. Confirm full site boundaries, access roads, emergency routes, utilities, ramps, overlap and title before award."
    )


def write_csv(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def investor_cases(folder, results, annual, rows):
    scenarios = {}
    for x in annual:
        scenarios.setdefault((x["name"], x["scenario"]), []).append(x)
    offers = {}
    for key, a in results.items():
        if key[1] in ("independent", "fares alone") or key[1].startswith("matched "):
            offers[key + ("buyer",)] = equity(a, scenarios[key])
            continue
        if key[1] != "stop fare":
            continue
        for mode in ("buyer", "unlevered", "full debt"):
            offers[key + (mode,)] = equity(a, scenarios[key], mode)
    write_csv(
        folder / "investor-capital.csv",
        [{k: v for k, v in x.items() if k != "flows"} for x in offers.values()],
    )
    write_csv(
        folder / "investor-cash.csv",
        [
            dict(
                network=n, case=c, structure=x["structure"], year=i, net_equity_usd_m=v
            )
            for (n, c, m), x in offers.items()
            for i, v in enumerate(x["flows"])
        ],
    )
    write_csv(
        folder / "land-concession.csv",
        [
            dict(
                land(r["name"], results[r["name"], "independent"]),
                term_years=P["years"],
                annual_land_rent_usd=0,
                rights="Corridor, stations, access, utilities, depots, workshops, factories and yards. Conditional on grant.",
            )
            for r in rows
        ],
    )
    return offers


def syndicate(a, trial, actual, rate, contract=None):
    """Keep buyer debt fixed. Size partner payments on bid cash only, then freeze."""
    build = a["build"]
    tenor = REQUEST["partner_years"]
    # A second lender can be asked about all the local works. Keep the
    # direct export contribution in equity and pay it at signing.
    deposit = a["contract"] - a["loan"]
    partner = a["installed"] - a["contract"]
    if build + tenor > P["years"] or partner <= 0:
        raise ValueError("Invalid parallel loan")
    opening = partner * sum((1 + rate) ** j for j in range(build)) / build
    window = trial[build : build + tenor]
    coverage = present([0] + [x["available"] for x in window], rate) / (
        opening + present([0] + [x["debt_service"] for x in window], rate)
    )
    payments = (
        contract
        if contract is not None
        else [x["available"] / coverage - x["debt_service"] for x in window]
    )
    if min(payments) < 0:
        raise ValueError("Negative partner payment")
    service = [
        x["debt_service"] + (payments[i] if i < len(payments) else 0)
        for i, x in enumerate(actual[build:])
    ]
    reserve = max(service) * REQUEST["debt_reserve_months"] / 12
    working = a["opex"] * REQUEST["working_months"] / 12 + a.get("shop_stock", 0)
    charges = lender_charges(a["loan"], partner, build)
    signing = charges["premium"] + charges["arrangement"]
    escrow = reserve + working
    flows = [-SEED - deposit - signing]
    rows = []
    balance = 0.0
    minimum = float("inf")
    for x in actual:
        y = x["year"]
        t = y - build
        draw = partner / build if t <= 0 else 0.0
        paid = payments[t - 1] if 0 < t <= tenor else 0.0
        interest = rate * balance
        balance += draw + interest - paid
        if abs(balance) < 1e-7:
            balance = 0.0
        if balance < 0 or t >= tenor and balance:
            raise ValueError("Unreconciled debt")
        commitment = charges["standby"][y - 1] if t <= 0 else 0.0
        total = x["debt_service"] + paid
        if total:
            minimum = min(minimum, x["available"] / total)
        net = (
            x["available"]
            - total
            + x["release"]
            - commitment
            + escrow * ((y == P["years"]) - (y == build))
        )
        flows.append(net)
        rows.append(
            dict(
                year=y,
                partner_draw=draw,
                partner_interest=interest,
                partner_service=paid,
                partner_balance=balance,
                buyer_draw=x["draw"],
                buyer_service=x["debt_service"],
                buyer_balance=x["debt_balance"],
                capital=x["capital"] - (deposit / build if t <= 0 else 0),
                available=x["available"],
                exit_release=x["release"],
                fee=commitment,
                liquidity_deposit=escrow * ((y == build) - (y == P["years"])),
                equity_cash=net,
            )
        )
    return dict(
        partner=partner,
        rate=rate,
        opening=opening,
        peak_balance=max(x["partner_balance"] for x in rows),
        minimum=minimum,
        peak_service=max(service),
        fee=charges["total"],
        deposit=deposit,
        upfront_charges=signing,
        signing_cash=-flows[0],
        working=working,
        reserve=reserve,
        seed=SEED,
        through_opening=-sum(flows[: build + 1]),
        other_than_ukef=partner - sum(flows[: build + 1]),
        further_calls=-sum(min(0, x) for x in flows[build + 1 :]),
        irr=irr(flows),
        npv=present(flows, P["hurdle"]),
        payback=next((i for i, v in enumerate(accumulate(flows)) if v >= 0), None),
        positive=sum(max(0, x) for x in flows),
        moic=sum(max(0, x) for x in flows) / -sum(min(0, x) for x in flows),
        payments=payments,
        annual=rows,
    )


def parallel(folder, results, annual):
    network = "Baghdad"
    a = results[network, "matched buyer"]

    def cash(k):
        return [x for x in annual if x["name"] == network and x["scenario"] == k]

    base = cash("matched buyer")
    rate = REQUEST["partner_rate"]
    target = syndicate(a, base, base, rate)
    deals = {
        "target": target,
        "lower traffic": syndicate(
            a, base, cash("matched buyer downside"), rate, target["payments"]
        ),
        "higher rate": syndicate(a, base, base, REQUEST["partner_rate_stress"]),
    }
    data = dict(
        network=network, scenario="matched buyer", assumptions=REQUEST, cases=deals
    )
    (folder / "pilot-financing.json").write_text(
        json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    return deals
