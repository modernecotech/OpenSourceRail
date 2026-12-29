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
TABLES = ("financing", "guideway", "independent", "staffing")
INPUTS = (
    Path(__file__).resolve(),
    STAGES,
    OPENING,
    ACCOUNTS,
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
    single, pair = (
        _row("financing", name, case="sponsor 200 average ticket")
        for name in ("First", "Together")
    )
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
            not isclose(float(r["installed"]), short[name]["cost"]["installed"])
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

**[Construction and pricing](../Iraq/Baghdad-stages/Delivery-and-costs.pdf).** Allow six years for the first order and seven from the second close. Test opening a year earlier against station teams, train assembly, depots, track work and commissioning. The first order allows ${first['installed']/first['km']:.2f}m per route km installed and ${first['total']/first['km']:.2f}m through opening. Verify payroll, machine hire, vehicle and fuel costs in each bid.

**[Smaller opening](../Iraq/First-lines/README.md).** Survey the crossing near Sadr City. M09 alone covers {short['First']['cost']['km']:.2f} km for ${float(single['installed']):,.1f}m. With T03 the pair covers {short['Together']['cost']['km']:.2f} km for ${float(pair['installed']):,.1f}m. At a ${float(pair['ticket']):.0f} net fare, M09 needs {int(single['minimum']):,} paid journeys a day with ${float(single['through_opening']):,.1f}m of equity. Both lines need {int(pair['minimum']):,} with ${float(pair['through_opening']):,.0f}m, including ${float(pair['signing_equity']):,.2f}m at signing. Seek [equipment and loan quotations](../Iraq/First-lines/Procurement-and-finance.pdf).

**[Full private network](concession/README.md).** The {route['services']} services cover {float(route['route_km']):.2f} km with {route['stations']} station sites and {float(route['ground_km']):.2f} km of protected ground track. Allow {full['build']} construction years and ${full['installed']:,.1f}m of installed works. Test {full['fleet']} locally assembled [battery trains](../Iraq/BATTERY.md), including {full['fleet']-full['active_trains']} spares, with up to {int(bid['max_tph'])} departures per hour each way. Solar and storage supply an estimated {full['solar_fraction']:.0%} of annual electricity.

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
