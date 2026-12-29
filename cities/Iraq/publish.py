"""Run from the repository root with python3 -m cities.Iraq.publish."""

import csv, json, sys, tempfile, hashlib, os
from pathlib import Path
from engineering.performance import run_reserved_command
from .inputs import ROOT, HERE, rebuild, PROFILE
from .finance import P, scenarios
from .capital import BENCHMARK
from .regional import region, MID
from .independent import options
from .estate import prepare
from .capital import write_csv
from .report import report
from .fronts import readers
from . import (
    first_cash,
    affordability,
    speed_view,
    first_routes,
    funding,
    factory,
    stage_access,
    delivery,
    stage_publication,
    feeder_publication,
    reserve_publication,
)
from .capital import REQUEST
from .survey import PARAM
from .urban import SPEC

COMPANY = "Iraqi-Railway-Company"


def encode(o):
    return json.dumps(o, sort_keys=True, indent=2, allow_nan=False) + "\n"


def save(folder, rows):
    rows = [dict(r) for r in rows]
    mid, detail = region(rows)
    (folder / "Mid-Euphrates").mkdir(exist_ok=True)
    (folder / "Mid-Euphrates/network.json").write_text(encode(detail))
    from .regional import connections

    (folder / "Mid-Euphrates/connections.geojson").write_text(
        encode(connections(detail))
    )
    out = folder / COMPANY
    out.mkdir(exist_ok=True)
    sources = set()
    prepare(rows + [mid], detail, sources)
    write_csv(
        out / "commercial-sites.csv",
        [
            dict(network=r["name"], **strip)
            for r in rows + [mid]
            for strip in r["strips"]
        ],
    )
    first, view = first_cash.publish(folder / "First-lines")
    stages = stage_publication.publish(folder)
    results = {}
    annual = []
    base = []
    for r in rows + [mid]:
        cases = list(scenarios(r))
        if r is not mid:
            base.append(cases[0][0])
        cases.extend(options(r))
        for a, cash in cases:
            results[r["name"], a["scenario"]] = a
            annual.extend(cash)
    for name, items in [("scenarios", list(results.values())), ("annual", annual)]:
        with (out / (name + ".csv")).open("w") as f:
            writer = csv.DictWriter(
                f,
                lineterminator="\n",
                fieldnames=list(dict.fromkeys(k for a in items for k in a)),
            )
            writer.writeheader()
            for a in items:
                writer.writerow(
                    {k: round(v, 8) if type(v) == float else v for k, v in a.items()}
                )
    (out / "accounts.json").write_text(
        encode(
            dict(
                policy=P,
                profile=PROFILE,
                guidance=dict(
                    metro=PARAM,
                    region=SPEC,
                    opening=first_routes.OPEN,
                    industry=REQUEST,
                    energy=factory.ENERGY,
                    production=factory.LOCAL,
                    financing=funding.ASSUMPTIONS,
                    capital_plan=stage_access.RULES,
                    feeder=feeder_publication.POLICY,
                    operating_reserves=reserve_publication.reserve.POLICY,
                    industrial=reserve_publication.industrial.T,
                    workforce=reserve_publication.installation.TERMS,
                    commercial_delivery=reserve_publication.parallel.T,
                ),
                inputs=rows + [mid],
                independent={
                    n: a for (n, k), a in results.items() if k == "independent"
                },
                physical_acceptance=False,
            )
        )
    )
    funding.publish(out, first, results, annual)
    stages["feeders"] = feeder_publication.publish(
        folder, rows + [mid], first, stages, results, sources
    )
    stages["review"] = reserve_publication.publish(
        folder, rows + [mid], first, stages, results, sources
    )
    first["review"] = stages["review"]
    first["investment"] = {
        n: stages["review"]["cases"][n][stages["review"]["preference"]]
        for n in reserve_publication.OPENINGS
    }
    affordability.publish(
        out,
        first,
        dict(first=stages["review"]["alone"], order=stages["review"]["pair"]),
    )
    book_sources = report(
        out / "Investment-plan.pdf",
        base,
        results,
        detail,
        rows + [mid],
        annual,
        first,
        view,
        stages,
    )
    readers(folder, first, stages)
    files = [
        *HERE.glob("*.py"),
        *book_sources,
        *sources,
        first_routes.FILE,
        first_routes.SPEC,
        stage_access.SPEC,
        *delivery.inputs(),
        stage_access.WALKS,
        HERE / "plan.toml",
        HERE / "FUNDING.md",
        HERE / "BATTERY.md",
        HERE / "METROPOLITAN.md",
        funding.SPEC,
        affordability.SPEC,
        speed_view.TEMPLATE,
        speed_view.SCRIPT,
        speed_view.STYLE,
        ROOT / "engineering/cost_page.py",
        HERE / "local-production.toml",
        HERE / "energy.toml",
        HERE / "sun-hours.json.gz",
        HERE / "metro.toml",
        HERE / COMPANY / "guideway.csv",
        BENCHMARK,
        MID / "design.toml",
        ROOT / "engineering/city_reports/planning-policy.json",
    ]

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    receipt = dict(
        inputs={str(p.relative_to(ROOT)): sha(p) for p in files},
        outputs={
            str(p.relative_to(folder)): sha(p) for p in folder.rglob("*") if p.is_file()
        },
    )
    (out / "manifest.json").write_text(encode(receipt))


def main():
    if "--worker" not in sys.argv:
        cmd = [sys.executable, "-m", "cities.Iraq.publish", "--worker", *sys.argv[1:]]
        _, code = run_reserved_command(
            ROOT, HERE, "iraq-concessions", 1024 * 1024**2, cmd, minimum_free_gib=20
        )
        return code
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        work = Path(tmp)
        save(work, rebuild())
        for p in sorted(work.rglob("*")):
            if p.is_file():
                target = HERE / p.relative_to(work)
                if "--check" in sys.argv:
                    if target.read_bytes() != p.read_bytes():
                        raise ValueError("Stale output " + str(target))
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(p, target)
    print("Verified rebuild" if "--check" in sys.argv else "Published Iraq study")
    return 0


if __name__ == "__main__":
    sys.exit(main())
