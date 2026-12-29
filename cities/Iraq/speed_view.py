"""Offline reader of the Iraq cost account. No costs are calculated in the browser."""

from pathlib import Path
from math import isclose, fsum
import json

TEMPLATE = Path(__file__).with_name("speed-view.html.in")
NAME = "Speed-and-cost.html"
WEB = "speed.html"
STYLE = TEMPLATE.with_name("speed-view.css")
SCRIPT = TEMPLATE.with_name("speed-view.js")


def subset(account, trials):
    """Reject any attempt to mix geography, civil design, capacity or speed limits."""
    s = account["speed_test"]
    control = s["control"]
    opening = account["speed_control"]
    stage = account["stage"]
    if (
        len(trials) != s["trials"]
        or len({r["cap_kmh"] for r in trials}) != len(trials)
        or control["candidate"] != opening["candidate"]
        or control["evaluation"] != opening["evaluation"]
        or not isclose(fsum(stage["works_usd_m"].values()), stage["installed_usd_m"])
        or not isclose(opening["installed_usd_m"], control["installed_usd_m"])
    ):
        raise ValueError("Check opening and stage scopes")
    for r in trials:
        if any(
            r[k] != control[k]
            for k in (
                "candidate",
                "construction",
                "m09_alignment_id",
                "t03_alignment_id",
                "peak_s",
                "traction_policy",
            )
        ):
            raise ValueError("Speed chart mixes different railways")
    if (
        max(trials, key=lambda r: r["cap_kmh"]) != control
        or min(r["cap_kmh"] for r in trials) != s["minimum_kmh"]
    ):
        raise ValueError("Check speed chart bounds")
    columns = (
        "cap_kmh",
        "m09_seconds",
        "t03_seconds",
        "fleet",
        "grid_gwh",
        "charging_faces",
        "pack_years",
        "needs_rotation",
        "min_peak_margin_s",
        "charging_screen",
    )
    return {
        "stage": {
            key: stage[key]
            for key in (
                "km",
                "stations",
                "trains",
                "works_usd_m",
                "installed_usd_m",
                "usd_m_per_km",
                "uses_usd_m",
                "concession_usd_m",
            )
        },
        "opening": {key: opening[key] for key in ("km", "candidate", "evaluation")},
        "year": account["price_year"],
        "corner": account["corner"],
        "trial": [
            {k: r[k] for k in columns}
            for r in sorted(trials, key=lambda r: r["cap_kmh"])
        ],
        "peak": control["peak_s"],
        "build": s["least_capital"]["cap_kmh"],
        "life": s["least_present_cost"]["cap_kmh"],
        "years": s["years"],
        "discount": s["real_discount"],
        "turn": account["curves"]["limiting_example"],
        "pieces": account["curve_order"],
        "berth": {
            "free": control["two_berth_free_s"],
            "clear": control["stub_clear_lower_bound_s"],
        },
        "trialStop": account["recovery_trial"],
    }


def publish(folder, account, trials):
    template = TEMPLATE.read_text()
    if any(
        template.count(key) != 1
        for key in ("{{SPEED_STUDY}}", "{{STYLE}}", "{{SCRIPT}}")
    ):
        raise ValueError("Missing or repeated speed study input")
    payload = json.dumps(
        subset(account, trials), separators=(",", ":"), allow_nan=False
    )
    page = template.replace("{{SPEED_STUDY}}", payload.replace("<", r"\u003c"))
    # The Workbench permits external assets from the same origin. Keep that
    # policy intact while making a separate self-contained download.
    web = page.replace(
        "{{STYLE}}", '<link rel="stylesheet" href="../speed-view.css">'
    ).replace("{{SCRIPT}}", '<script type="module" src="../speed-view.js"></script>')
    offline = page.replace(
        "{{STYLE}}", "<style>\n" + STYLE.read_text() + "</style>"
    ).replace(
        "{{SCRIPT}}", '<script type="module">\n' + SCRIPT.read_text() + "</script>"
    )
    (folder / NAME).write_text(offline)
    (folder / WEB).write_text(web)
