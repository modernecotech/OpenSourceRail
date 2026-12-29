"""Run from the repository root with python3 -m cities.Iraq.publish."""

import argparse, csv, json, sys, tempfile, hashlib, os
from pathlib import Path
from engineering.performance import run_reserved_command
from .inputs import ROOT, HERE, rebuild, PROFILE
from .finance import P, scenarios
from .capital import BENCHMARK
from .regional import region, MID
from .independent import options
from .estate import prepare
from .capital import write_csv
from .report import directory, report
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
EXPORT = ROOT / "build" / "iraq-extracts"


def encode(o):
    return json.dumps(o, sort_keys=True, indent=2, allow_nan=False) + "\n"


def save(folder, rows, *, kit=None):
    rows = [dict(r) for r in rows]
    mid, detail = region(rows)
    (folder / "Mid-Euphrates").mkdir(exist_ok=True)
    (folder / "Mid-Euphrates/network.json").write_text(encode(detail))
    from .regional import connections

    (folder / "Mid-Euphrates/connections.geojson").write_text(
        encode(connections(detail))
    )
    out = folder / "data"
    (folder / COMPANY).mkdir(exist_ok=True)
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
        folder, rows + [mid], first, stages, results, sources, kit=kit
    )
    if kit:
        return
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
        folder / COMPANY / "Investment-plan.pdf",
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
        HERE / "origin.toml",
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
        HERE / "data" / "guideway.csv",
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


def extract(city, source=HERE, destination=EXPORT):
    """Share a chapter from the released book without maintaining parallel PDFs."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject
    from .survey import REGION, NAMES
    from .book import CITY_PAGES, REPO

    with (source / "data/independent.csv").open() as f:
        names = [r["network"] for r in csv.DictReader(f)]
    if names != list(NAMES):
        raise ValueError("Check the order of the independent chapters")
    by_name = {n.casefold(): n for n in names}
    by_name["central euphrates"] = REGION
    requested = city.strip().casefold()
    if requested != "all" and requested not in by_name:
        raise ValueError("Use all or a network from " + ", ".join(names))
    path = source / COMPANY / "Investment-plan.pdf"
    manifest = json.loads((source / "data/manifest.json").read_text())
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != manifest["outputs"][COMPANY + "/Investment-plan.pdf"]
    ):
        raise ValueError("The book differs from its publication record")
    reader = PdfReader(path)
    entries = list(directory(names))
    if len(reader.pages) != entries[-1][-1]:
        raise ValueError("The chapter directory and book differ")
    destination.mkdir(parents=True, exist_ok=True)
    for name, _, start, end in entries[: len(names)]:
        if requested != "all" and name != by_name[requested]:
            continue
        title = "Central Euphrates" if name == REGION else name
        writer = PdfWriter()
        writer.append(reader, pages=(start - 1, end), import_outline=False)
        if (
            len(writer.pages) != CITY_PAGES
            or title.lower() not in writer.pages[0].extract_text().lower()
        ):
            raise ValueError("Unexpected chapter for " + title)
        writer.add_metadata(
            {
                "/Title": title + " | Independent railway proposal",
                "/Author": "Iraqi Railway Company planning study",
            }
        )
        for i, page in enumerate(writer.pages):
            lines = [x.strip() for x in page.extract_text().splitlines() if x.strip()]
            # The printed header still points to the main book's index.
            writer.add_uri(
                i,
                REPO + "cities/Iraq/" + COMPANY + "/Investment-plan.pdf#page=31",
                RectangleObject((448, 790, 554, 819)),
            )
            writer.add_outline_item(
                title=next((x for x in lines[1:5] if "INDEX" not in x), title),
                page_number=i,
            )
        target = destination / (name + ".pdf")
        with tempfile.NamedTemporaryFile(dir=destination, delete=False) as out:
            try:
                writer.write(out)
                out.close()
                os.replace(out.name, target)
            finally:
                Path(out.name).unlink(missing_ok=True)
        writer.close()
        print(f"Pages {start} to {end}   {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument(
        "--check",
        action="store_true",
        help="Verify the published study without changing it",
    )
    outputs.add_argument(
        "--extract",
        metavar="CITY",
        help="Copy one city chapter or all to build/iraq-extracts",
    )
    outputs.add_argument(
        "--feeder-kit",
        action="store_true",
        help="Export the GIS and cash model to build/iraq-extracts",
    )
    args = parser.parse_args()
    if not args.worker:
        cmd = [sys.executable, "-m", "cities.Iraq.publish", "--worker", *sys.argv[1:]]
        _, code = run_reserved_command(
            ROOT, HERE, "iraq-concessions", 1024 * 1024**2, cmd, minimum_free_gib=20
        )
        return code
    if args.extract:
        extract(args.extract)
        return 0
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        work = Path(tmp)
        if args.feeder_kit:
            target = EXPORT / feeder_publication.PACKAGE
            kit = work / target.name
            save(work, rebuild(), kit=kit)
            EXPORT.mkdir(parents=True, exist_ok=True)
            os.replace(kit, target)
            print(target)
            return 0
        save(work, rebuild())
        for p in sorted(work.rglob("*")):
            if p.is_file():
                target = HERE / p.relative_to(work)
                if args.check:
                    if target.read_bytes() != p.read_bytes():
                        raise ValueError("Stale output " + str(target))
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(p, target)
    print("Verified rebuild" if args.check else "Published Iraq study")
    return 0


if __name__ == "__main__":
    sys.exit(main())
