"""Keep the two municipal readers in step with the independent Baghdad bids."""

from __future__ import annotations

import argparse
import csv
import json
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
IRAQ = HERE.parent / "Iraq"
COMPANY = IRAQ / "Iraqi-Railway-Company"
STAGES = IRAQ / "Baghdad-stages" / "plan.json"
OPENING = IRAQ / "First-lines" / "summary.json"
ACCOUNTS = COMPANY / "accounts.json"
FARES = IRAQ / "Reserves" / "opening-fares.csv"
TABLES = ("financing", "guideway", "independent", "staffing")
INPUTS = (
    Path(__file__).resolve(),
    STAGES,
    OPENING,
    ACCOUNTS,
    FARES,
    *(COMPANY / f"{stem}.csv" for stem in TABLES),
)
SECTIONS = {
    "README.md": (
        "## Private concession alternative",
        "## Building and operating the railway",
    ),
    "PROPOSAL.md": (
        "### Could a private operator deliver the service?",
        "### What the city would need to pay",
    ),
}


def _row(table, network="Baghdad", **match):
    with (COMPANY / f"{table}.csv").open() as stream:
        (row,) = (
            r
            for r in csv.DictReader(stream)
            if r["network"] == network and all(r[k] == v for k, v in match.items())
        )
    return row


def section():
    """Report the staged order, the short crossing and the full city separately."""
    stages = json.loads(STAGES.read_bytes())
    opening = json.loads(OPENING.read_bytes())
    first, second = stages["primary"]["facilities"]
    short = opening["candidate"]
    with FARES.open() as f:
        rows = [
            x
            for x in csv.DictReader(f)
            if x["configuration"] == "resilient"
            and x["plan"] == "Single"
            and x["roads"] == "Return"
            and int(x["headway"]) == 240
            and float(x["rail_fare"]) == 2
        ]
    (single,) = [x for x in rows if x["network"] == "First"]
    (pair,) = [x for x in rows if x["network"] == "Together"]
    route = _row("guideway")
    bid = _row("independent")
    terms = _row("financing", case="prompt repayment")
    staff, extra = (
        _row("staffing", scenario=s) for s in ("independent", "matched more staff")
    )
    full = json.loads(ACCOUNTS.read_bytes())["independent"]["Baghdad"]
    if (
        stages["financial_close"]
        or stages["construction_release"]
        or opening["commercial_approval"]
        or opening["physical_acceptance"]
        or short["First"]["field"]["lines"] != "M09"
        or short["Together"]["field"]["lines"] != "M09 + T03"
        or bid["cost_basis"] != full["cost_basis"]
        or full["cost_basis"] != "optimised"
        or full["fleet"] != int(bid["fleet"])
        or staff["sites"] != route["stations"]
        or staff["irr"] != bid["irr"]
        or not isclose(float(bid["installed_usd_m"]), full["installed"])
        or not isclose(float(terms["installed"]), full["installed"])
        or any(
            not isclose(
                float(r["installed_m"]), opening["investment"][name]["installed_m"]
            )
            or not isclose(float(r["paid_total"]), opening["investment"][name]["paid"])
            for r, name in ((single, "First"), (pair, "Together"))
        )
        or any(
            not isclose(s["anchor"] + s["partner"] + s["buyer"] + s["bank"], s["total"])
            for s in (first, second)
        )
    ):
        raise ValueError("Review the Baghdad investment scopes and financial status")
    total = float(bid["total_equity_calls"])
    saving = float(extra["annual_opex"]) - float(staff["annual_opex"])
    return f"""The [Iraqi Railway Company](../Iraq/Iraqi-Railway-Company/Proposals/Baghdad.pdf) would seek a 35-year concession. The city would retain oversight of fares, passenger protection and asset condition. The land request covers track, depots, factories, assembly, solar sites and commercial space. The following options overlap. Choose one starting scope.

**[Three complete lines](../Iraq/Baghdad-stages/README.md).** M09, M15 and T03 would cover {first['km']:.1f} km with {first['sites']} stations. The [optimised estimate](../Iraq/COSTS.md) is ${first['installed']:,.1f}m before finance, or ${first['installed']/first['km']:.2f}m per route km. Through opening the order needs ${first['total']:,.1f}m. Seek ${first['anchor']:,.0f}m from a founder, ${first['partner']:,.1f}m from other shareholders and ${first['bank']+first['buyer']:,.1f}m in loans.

**A year later.** A further {second['km']:.1f} km including the airport needs a separate ${second['total']:,.1f}m closing. Seek a new ${second['anchor']:,.0f}m subscription, ${second['partner']:,.1f}m of other equity and ${second['bank']+second['buyer']:,.1f}m in loans. Check the [quarterly calls](../Iraq/Baghdad-stages/quarterly.csv) and the [30-page investor brief](../Iraq/Iraqi-Railway-Company/Investor-brief.pdf). Funding remains conditional.

**[Construction and pricing](../Iraq/Baghdad-stages/Delivery-and-costs.pdf).** Target M09 in month 39, T03 in month 42 and M15 in month 48 subject to testing and approval. Build the factory, yards, depots, stations and track in parallel. The first order needs ${stages['first']['annual'][0]['equity']:,.1f}m in year one. The extension relies on early routes for loan cover. [Review hiring, factory space and installation](../Iraq/Reserves/README.md). Offer double the observed trade wage plus retention and shift pay. Verify emergency supply, air conditioning and foundations.

**[Two shorter alternatives](../Iraq/First-lines/README.md).** Test four-minute service with station minibuses at a $2 fare. M09 needs {int(single['minimum']):,} paid trips a day with ${float(single['through_opening_m']):,.1f}m of equity. Both lines cost ${float(pair['installed_m']):,.1f}m installed and need {int(pair['minimum']):,} daily journeys on ${float(pair['through_opening_m']):,.0f}m of equity. At {float(pair['paid_total']):,.0f} trips the {float(pair['cover']):.2f} times cover misses the 1.30 target. [Survey both routes](../Iraq/First-lines/Field-book.pdf).

**[Full private network](concession/README.md).** The {route['services']} services cover {float(route['route_km']):.2f} km with {route['stations']} station sites and {float(route['ground_km']):.2f} km of protected ground track. Allow {full['build']} construction years and ${full['installed']:,.1f}m of installed works. Test {full['fleet']} locally assembled [battery trains](../Iraq/BATTERY.md), including {full['fleet']-full['active_trains']} spares, with up to {int(bid['max_tph'])} departures per hour each way. Solar and storage supply an estimated {full['solar_fraction']:.0%} of annual electricity.

**[Station minibuses](../Iraq/Feeders/OpenSourceRail_Iraq_Feeder_Review.pdf).** Allow ${full['minibus_m']:.2f}m annually for contracts across the city. The target includes suburban and feeder users. At 15% walking uptake, prioritising outer stations reaches only 1.32 million daily journeys. Survey that gap. [Check both directions](../Iraq/Feeders/baghdad-runs.csv) for {full['active_trains']} active trains.

### What changes with more staff?

| Same full-network timetable in {staff['first_service_year']} | Proposed staffing | More staff |
|---|---|---|
| Station security during service | One officer per site | Two officers per site |
| Railway shops | One attendant for eight hours, then vending | One attendant for 18 hours |
| AI-assisted office | {staff['admin_fte']} full-time roles | {extra['admin_fte']} full-time roles |
| Annual operations | ${float(staff['annual_opex']):,.2f}m | ${float(extra['annual_opex']):,.2f}m |
| Minimum loan coverage | {float(staff['min_dscr']):.2f} times | {float(extra['min_dscr']):.2f} times |

The ${saving:,.2f}m annual difference compares two [driverless rosters](../Iraq/Iraqi-Railway-Company/staffing.csv) with automation. The proposed roster needs {int(staff['security_fte']):,} full-time security roles with relief. Prove safe boarding, protected movement authority, outage recovery, rescue and passenger assistance.

The full concession tests {float(bid['paid_daily']):,.0f} paid trips per day at a ${float(bid['mean_fare']):.2f} average fare against a minimum of {int(bid['minimum_paid_daily']):,}. With {float(bid['inflation']):.0%} annual fare and cost growth, ${total/1000:.3f}bn of investor cash could earn a {float(bid['irr']):.2%} nominal pre-tax return. This assumes {full['loan']/full['installed']:.0%} construction borrowing, capitalised interest and two reduced payments to the second bank. With 10% fewer trips, interest paid during construction and [full payments from opening](../Iraq/FUNDING.md), the model tests ${float(terms['through_opening'])/1000:.3f}bn of equity and a {float(terms['irr']):.1%} return. Keep the municipal programme and its accounts separate."""


def refresh(*, write=False):
    content = section()
    for name, (start, end) in SECTIONS.items():
        path = HERE / name
        source = path.read_text()
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError(f"Check concession section in {name}")
        before, rest = source.split(start)
        _, after = rest.split(end)
        expected = before + start + "\n\n" + content + "\n\n" + end + after
        if expected != source:
            if not write:
                raise ValueError(
                    f"Stale {name}. Run python3 -m cities.Baghdad.concession_readers --write"
                )
            path.write_text(expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    refresh(write=parser.parse_args().write)
