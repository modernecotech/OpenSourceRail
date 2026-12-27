"""Run from the repository root with python3 -m cities.Iraq.publish."""

import csv, json, sys, tempfile, hashlib, os
from pathlib import Path
from engineering.performance import run_reserved_command
from .inputs import ROOT, HERE, rebuild, PROFILE
from .finance import P, scenarios, tender
from .regional import region, MID
from .independent import options
from .estate import prepare
from .capital import write_csv
from .report import report

COMPANY = "Iraqi-Railway-Company"


def encode(o):
    return json.dumps(o, sort_keys=True, indent=2, allow_nan=False) + "\n"


def save(folder, rows):
    rows = [dict(r) for r in rows]
    mid, detail = region(rows)
    (folder / "Mid-Euphrates").mkdir(exist_ok=True)
    (folder / "Mid-Euphrates/network.json").write_text(encode(detail))
    routes = [
        dict(
            type="Feature",
            properties=dict(line=r["line"], stops=r["stops"], planning_km=r["km"]),
            geometry=dict(
                type="LineString",
                coordinates=[detail["points"][n][::-1] for n in r["stops"]],
            ),
        )
        for r in detail["routes"]
    ]
    (folder / "Mid-Euphrates/connections.geojson").write_text(
        encode(dict(type="FeatureCollection", features=routes))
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
    results = {}
    annual = []
    bids = {}
    base = []
    for r in rows + [mid]:
        cases = list(scenarios(r))
        if r is not mid:
            base.append(cases[0][0])
            if trial := tender(r):
                bids[r["name"]] = trial[0]
                cases.extend([trial, tender(r, 0.5)])
        cases.extend(options(r, bids.get(r["name"])))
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
                inputs=rows + [mid],
                independent={
                    n: a for (n, k), a in results.items() if k == "independent"
                },
                physical_acceptance=False,
            )
        )
    )
    book_sources = report(
        out / "Investment-plan.pdf", base, results, detail, rows + [mid], annual
    )
    files = [
        *HERE.glob("*.py"),
        *book_sources,
        *sources,
        HERE / "plan.toml",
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
            ROOT, HERE, "iraq-concessions", 128 * 1024**2, cmd, minimum_free_gib=20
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
