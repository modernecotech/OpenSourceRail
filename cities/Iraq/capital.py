"""Founder decision, overlaying one company launch on one standalone opportunity."""

from itertools import accumulate
import json, tomllib, csv
from .finance import P
from .inputs import HERE, IQ
from .regional import CITIES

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
    working = a["opex"] * REQUEST["working_months"] / 12 + a.get("shop_stock",0)
    dsra = payment * REQUEST["debt_reserve_months"] / 12
    reserve = working + dsra
    flows = [-SEED]
    for x in cash:
        y = x["year"]
        flows.append(
            x["equity_cash"]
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
        loan_fee=loan * P["fee"],
        opening_debt=a["opening_debt"] * factor,
        annual_payment=payment,
        construction_equity=a["installed"] - loan + loan * P["fee"],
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


def land(name):
    if name == "Baghdad":
        return dict(
            network=name,
            depot_m2=None,
            vehicle_floor_m2=None,
            precast_yard_m2=283000,
            precast_shop_m2=None,
            scope="Three depots and vehicle works to size. Eight active casting yards, rounded total.",
        )
    if name == "Mid-Euphrates":
        return dict(
            network=name,
            depot_m2=None,
            vehicle_floor_m2=None,
            precast_yard_m2=None,
            precast_shop_m2=None,
            scope="Retain "
            + ", ".join(CITIES)
            + " areas once. Additional regional depot and production sites to size.",
        )
    d = json.loads((IQ / name / "engineering/outline/summary.json").read_text())[
        "delivery"
    ]
    f = d["factory_quantities"]
    return dict(
        network=name,
        depot_m2=d["resources"]["depot_area_m2"],
        vehicle_floor_m2=f["vehicle_floor_m2"][1],
        precast_yard_m2=f["precast_yard_m2"][1],
        precast_shop_m2=f["precast_floor_m2"][1],
        scope="Central planning quantities. Survey parcel boundaries and overlaps.",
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
        if key[1] not in ("central", "bid", "bid downside"):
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
                land(r["name"]),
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
    partner = a["installed"] - a["loan"]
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
    working = a["opex"] * REQUEST["working_months"] / 12 + a.get("shop_stock",0)
    fee = a["installed"] * P["fee"]
    escrow = reserve + working
    flows = [-SEED]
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
        total = x["debt_service"] + paid
        if total:
            minimum = min(minimum, x["available"] / total)
        net = (
            x["available"]
            - total
            + x["release"]
            - fee * (y == 1)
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
                capital=x["capital"],
                available=x["available"],
                exit_release=x["release"],
                fee=fee * (y == 1),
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
        fee=fee,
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
    a = results["Diwaniyah", "bid"]

    def cash(k):
        return [x for x in annual if x["name"] == "Diwaniyah" and x["scenario"] == k]

    base = cash("bid")
    rate = REQUEST["partner_rate"]
    target = syndicate(a, base, base, rate)
    deals = {
        "target": target,
        "lower traffic": syndicate(
            a, base, cash("bid downside"), rate, target["payments"]
        ),
        "higher rate": syndicate(a, base, base, REQUEST["partner_rate_stress"]),
    }
    data = dict(assumptions=REQUEST, cases=deals)
    (folder / "pilot-financing.json").write_text(
        json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    return deals
