"""Year-end USD million cash flows. No grant or terminal sale."""

import tomllib
from .inputs import HERE, PROFILE

P = tomllib.loads((HERE / "plan.toml").read_text())
YEARS = P["years"]
BASE = "central"


def fare(stops):
    if stops < 1:
        raise ValueError("At least one travelled interval")
    return P["entry"] + P["stop"] * stops


def evaluate(
    r, case="base", rate=None, load=0.75, rents=True, scenario=BASE, availability=0
):
    if rate is None:
        rate = P["rates"][1]
    b = r[case]
    build = r["build"]
    life = YEARS - build
    if (
        availability < 0
        or not 0 < load <= 1
        or not 0 < P["loan_share"] <= 0.85
        or not 0 < P["uk_share"] <= 1
        or not 0 < rate < 1
        or not 0 < P["term"] <= life
        or not 0 < b["package"] < b["capital"]
        or not 0 < r["intervals"] <= r["capacity"]
    ):
        raise ValueError("Invalid finance scope")
    # Split existing scope, then add only the incremental procurement allowance.
    uplift = b["package"] * P["uk_share"] * P["uk_uplift"]
    contract = b["package"] + uplift
    uk = contract * P["uk_share"]
    installed = b["capital"] + uplift
    debt = P["loan_share"] * contract
    opening = debt * sum((1 + rate) ** i for i in range(build)) / build
    payment = opening * rate / (1 - (1 + rate) ** -P["term"])
    fee = debt * P["fee"]
    ads = r["ad_km"] * P["ad_per_km"] * P["ad_net"]
    shops = r["sites"] * P["shop_per_site"] * P["shop_net"]
    other = r["elevated_sites"] * P["under_per_site_m2"] * P["under_net_m2"]
    occ = P["occupancy"] * rents / 1e6
    commercial = (ads + shops + other) * occ
    trips = r["trips"] * load * PROFILE["collection_fraction"] / 1e6
    stops = r["intervals"] / r["trips"]
    ticket = fare(stops)
    events = [0.0] * (life + 1)
    for t, cost in b["events"]:
        if not 1 <= t <= life:
            raise ValueError("Renewal outside concession")
        events[t] += cost
    # Uniform sinking fund sized to meet every interim bill. Release excess at handback.
    reserve = max(sum(events[: i + 1]) / i for i in range(1, life + 1))
    cash = []
    balance = fund = npv = pv_trips = 0.0
    minimum = float("inf")
    for y in range(1, YEARS + 1):
        t = y - build
        draw = debt / build if t <= 0 else 0
        cap = installed / build if t <= 0 else 0
        interest = balance * rate
        service = (
            (payment if t < P["term"] else balance + interest)
            if 0 < t <= P["term"]
            else 0
        )
        balance += draw + interest - service
        ramp = (P["ramp"][t - 1] if t <= len(P["ramp"]) else 1.0) if t > 0 else 0
        paid = trips * ramp
        operating = b["opex"] if t > 0 else 0
        contribution = reserve if t > 0 else 0
        spent = events[t] if t > 0 else 0
        fund += contribution - spent
        release = fund if y == YEARS else 0
        fund -= release
        service_fee = availability if t > 0 else 0
        available = (
            service_fee + paid * ticket + commercial * ramp - operating - contribution
        )
        if service:
            minimum = min(minimum, available / service)
        fees = fee if y == 1 else 0
        equity = available + draw - cap - service + release - fees
        discount = (1 + P["hurdle"]) ** -y
        npv += equity * discount
        pv_trips += paid * discount
        cash.append(
            dict(
                name=r["name"],
                scenario=scenario,
                year=y,
                capital=cap,
                draw=draw,
                fees=fees,
                interest=interest,
                debt_service=service,
                debt_balance=balance,
                paid_m=paid,
                fares=paid * ticket,
                commercial=commercial * ramp,
                opex=operating,
                reserve=contribution,
                renewal_or_exit=spent,
                release=release,
                fund=fund,
                service_fee=service_fee,
                available=available,
                equity_cash=equity,
            )
        )
    target = ticket - npv / pv_trips
    needed = max(
        target,
        (
            P["coverage"] * payment
            + b["opex"]
            + reserve
            - availability
            - commercial * P["ramp"][0]
        )
        / (trips * P["ramp"][0]),
    )
    return (
        dict(
            name=r["name"],
            scenario=scenario,
            case=case,
            rate=rate,
            load=load,
            km=r["km"],
            lines=r["lines"],
            fleet=r["fleet"],
            build=build,
            installed=installed,
            contract=contract,
            uk_target=uk,
            indicative_uk_on_support=0.20 * debt,
            loan=debt,
            opening_debt=opening,
            construction_equity=installed + fee - debt,
            annual_payment=payment,
            stops=stops,
            ticket=ticket,
            annual_paid_m=trips,
            fares=trips * ticket,
            ads=ads * occ,
            shops=shops * occ,
            other=other * occ,
            opex=b["opex"],
            reserve=reserve,
            availability=availability,
            steady_cash_per_trip=ticket
            + (availability + commercial - b["opex"] - reserve - payment) / trips,
            min_dscr=minimum,
            equity_npv=npv,
            hurdle_fare=target,
            required_paid_daily=trips * 1e6 / 365 * needed / ticket,
            required_profile=load * needed / ticket,
            screen=npv >= 0 and minimum >= P["coverage"],
        ),
        cash,
    )


def scenarios(r):
    for label, kwargs in [
        (BASE, {}),
        ("7%", dict(rate=P["rates"][0])),
        ("7.5%", dict(rate=P["rates"][2])),
        ("low cost", dict(case="low")),
        ("high cost", dict(case="high")),
        ("no leases", dict(rents=False)),
        ("half demand", dict(load=0.5)),
        ("full demand", dict(load=1)),
        ("stress", dict(load=0.5, case="high", rate=P["rates"][2], rents=False)),
        ("opportunity", dict(load=1, case="low", rate=P["rates"][2], rents=False)),
    ]:
        yield evaluate(r, scenario=label, **kwargs)


def priced(r, x):
    """Keep the quoted scope and replacement dates together at one cost weight."""
    a, b = r["low"], r["base"]
    bid = {
        k: a[k] * (1 - x) + b[k] * x
        for k in ("capital", "package", "opex", "workforce")
    }
    bid["events"] = [
        [t, c * w] for row, w in ((a, 1 - x), (b, x)) for t, c in row["events"]
    ]
    return dict(r, bid=bid)


def tender(r, load=0.75):
    """Interpolate full cost paths, including renewals. Require a margin at 7.5%."""

    def trial(x, demand=0.75):
        return evaluate(
            priced(r, x),
            case="bid",
            rate=P["rates"][-1],
            rents=False,
            load=demand,
            scenario="bid" if demand == 0.75 else "bid downside",
        )

    lo, hi = 0.0, 1.0
    if not trial(lo)[0]["screen"]:
        return None
    for _ in range(36):
        mid = (lo + hi) / 2
        if trial(mid)[0]["screen"]:
            lo = mid
        else:
            hi = mid
    limit = trial(lo)[0]
    sample, cash = trial(0.8 * lo, load)
    return dict(sample, ceiling=limit["installed"], bid_weight=0.8 * lo), cash
