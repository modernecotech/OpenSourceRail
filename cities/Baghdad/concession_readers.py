"""Keep the two municipal readers aligned with the Baghdad investigation."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if not __package__:
    # render_pdf.py also supports invocation directly from cities/Baghdad.
    sys.path.insert(0, str(ROOT))

from engineering.city_reports import iraq

INPUTS = (
    Path(__file__).resolve(),
    Path(iraq.__file__).resolve(),
    *(ROOT / path for path in iraq.SCHEDULES),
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


def section(*, compact=False):
    """Keep the full private case separate from Stage 1 and the public design."""
    prefix = "../Iraq"
    first = "\n".join(iraq.opening(ROOT, prefix))
    full = iraq.offers(ROOT)["Baghdad"]
    chapter = iraq.chapter_link(prefix, full, "Full Baghdad network")
    if compact:
        return (
            f"{first}\n[Full Baghdad network](concession/README.md) includes these three lines. "
            "[Compare the plans and staffing budgets](PROPOSAL.md#could-a-private-operator-deliver-the-service). "
            "The municipal estimates below use the separate [public planning design](METROPOLITAN-NETWORK.md)."
        )
    return f"""{first}
The company would seek a 35-year concession. The city would oversee fares, passenger protection and the condition of the railway at handback. Value the requested rent-free land for track, depots, factories and solar panels. Agree access, utility diversions and compensation with residents before committing sites.

**[Separate full Baghdad network](concession/README.md).** This option covers {full['km']} km, {full['sites']} stations and {full['routes']} services. It includes the three Stage 1 lines. Allow {full['build']} years for construction and {full['installed']} for installed works before finance. Keep these figures separate from the Stage 1 budget and the public planning reference.

{chapter} · [Full network accounts]({prefix}/data/independent.csv) · [Service by line]({prefix}/data/service.csv)

{iraq.baghdad_market(ROOT, prefix, full)}

The full [timetable]({prefix}/data/baghdad-runs.csv) calls for {full['fleet']} trains, {full['active']} in service and {full['spare']} in reserve. Allow {full['feed']} a year for station minibuses.

### What changes with more staff?

| Full Baghdad network in {full['year']} | Proposed staffing | More staff |
|---|---|---|
| Station security during service | One officer per site | Two officers per site |
| Railway shops | One attendant for eight hours, then vending | One attendant for 18 hours |
| Office | {full['office']} full-time roles | {full['extra_office']} full-time roles |
| Annual operations | {full['budget']} | {full['alternative']} |
| Minimum debt cover | {full['roster_cover']} times | {full['more_cover']} times |

Both [staffing plans]({prefix}/data/staffing.csv) use the same driverless service. Debt cover compares available cash with repayments in the weakest year. The proposed roster allows {full['security']} full-time security roles including relief. Check passenger assistance, rescue and evacuation before relying on the {full['saving']} annual saving.

Full network shareholders would contribute {full['equity']}. The model adds construction interest to debt and reduces repayments to the second bank for two years. {full['prompt']} [Check the full network loan cases]({prefix}/data/financing.csv).

The municipal estimates below use the separate [public planning design](METROPOLITAN-NETWORK.md) and its own costs."""


def refresh(*, write=False):
    for name, (start, end) in SECTIONS.items():
        content = section(compact=name == "README.md")
        path = HERE / name
        source = path.read_text()
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError(f"Check concession section in {name}")
        before, rest = source.split(start)
        _, after = rest.split(end)
        if name == "README.md":
            # Migrate just the original investment link above this section.
            title = "Iraqi Railway Company investment proposal"
            before = before.replace(
                f"[{title}](../Iraq/{iraq.BOOK})",
                iraq.book_link("../Iraq", f"{title}, pages 1–{iraq.BRIEF_PAGES}", 1),
            )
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
