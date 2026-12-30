"""Package the offline operator workshop without requiring the engineering toolchain."""
import argparse
import hashlib
import io
import json
import posixpath
import re
import tempfile
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlsplit
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SIMULATION = ROOT / "cities/Baghdad/engineering/simulation"
START = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenSourceRail | Railway operator workshop</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f8f7ef;color:#183b3e;font:17px/1.5 system-ui,sans-serif}
header{background:#173d40;color:white;padding:18px 6vw}main{max-width:1000px;margin:auto;padding:28px 24px 48px}
h1{font-size:clamp(34px,5vw,54px);line-height:1.1;letter-spacing:-.04em;margin:12px 0}
a{color:#00675e}nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:15px}
nav a{background:white;border:1px solid #b8cbc3;border-radius:6px;padding:16px 19px;text-decoration:none}
a:hover,a:focus{text-decoration:underline}nav strong,small{display:block}small{color:#38585a;font-size:14px;margin-top:4px}
</style><header>OpenSourceRail &nbsp; / &nbsp; Operator workshop</header><main>
<h1>Design, build and operate the railway</h1><p>Start with the illustrated briefing, then use the models and calculators to review Baghdad's passenger network, engineering and delivery. Extract the whole kit before opening these files.</p>
<nav>
<a href="docs/operator-review/OpenSourceRail-Operator-Brief.pdf"><strong>Operator briefing</strong><small>The current service, design and delivery basis.</small></a>
<a href="docs/operator-review/PARTNERSHIP-PLAN.md"><strong>Host a partner trial</strong><small>Choose a local question, review the budget and agree when to decide.</small></a>
<a href="cities/Baghdad/TRAIN-AND-STATION.md"><strong>Train and station interfaces</strong><small>Review the active vehicle, platform and conductor design.</small></a>
<a href="cities/Baghdad/maps/baghdad-metropolitan-network.png"><strong>Baghdad metropolitan rail network</strong><small>See the connected passenger routes, interchanges and remaining walking gaps.</small></a>
<a href="cities/Baghdad/THREE-RING-STUDY.md"><strong>Metropolitan network options</strong><small>Compare outer-ring transfers, one-seat trips through Baghdad, walking coverage and delivery costs.</small></a>
<a href="cities/Baghdad/METROPOLITAN-DELIVERY.md"><strong>Current Baghdad delivery estimate</strong><small>Review the selected layout’s track, construction shifts, fleet and cost.</small></a>
<a href="docs/operator-review/screens/supervision.html"><strong>Control room</strong><small>Replay equipment trips, a stale signal and restoration.</small></a>
<a href="docs/operator-review/finance/index.html"><strong>Funding and fares</strong><small>Compare debt payments and test the public funding requirement.</small></a>
<a href="docs/operator-review/finance/purchasing.html"><strong>Supplier enquiries</strong><small>Use the Airport quantities for budget prices. The erection timetable remains on hold.</small></a>
<a href="cities/Baghdad/engineering/simulation/audited-enquiry.zip" download><strong>Corrected Airport budgetary enquiry</strong><small>Price lots and return forms for the 17.46 km study. Its schedule puts the first girder before its supports. Keep dates and timed cash on hold.</small></a>
<a href="docs/operator-review/delivery/README.md"><strong>Workforce and training</strong><small>Inspect shift coverage, hiring and training provision.</small></a>
<a href="cities/Baghdad/engineering/simulation/AUDIT-RESULTS.md"><strong>Corridor assumption audit</strong><small>Review service delivered, electrical outages, civil quantities and the priced scope.</small></a>
<a href="cities/Iraq/Baghdad-stages/network.svg"><strong>The Baghdad vision</strong><small>Trace the four Phase 1 services in colour and the four future lines in grey. Zoom in to see the 291 station sites.</small></a>
<a href="cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf"><strong>Invest in an Iraqi railway</strong><small>Compare two, three and four lines. Follow the offer from the first capital call to dividends and a possible stock exchange exit.</small></a>
<a href="cities/Iraq/data/Iraq_Feeder_Planner.html"><strong>Find neighbourhood connections</strong><small>Check outward and return routes. Compare minibus allocations on the same budget.</small></a>
<a href="cities/Iraq/Iraqi-Railway-Company/Baghdad-capital.xlsx"><strong>What would my share cost?</strong><small>Enter your stake in Summary C17. Follow cash calls and dividends. Try a half or full sale in Returns from row 79.</small></a>
<a href="cities/Iraq/Baghdad-stages/Quote-check.html"><strong>Check a contractor quote</strong><small>Use the retained engineering scope to identify exclusions. Reconcile quantities with the current order.</small></a>
<a href="cities/Iraq/data/Speed-and-cost.html"><strong>What a few seconds can buy</strong><small>Compare two bends and try different speed limits on sections of M09 and T03. Phase 1 funds all four lines.</small></a>
<a href="cities/Baghdad/Baghdad-Metro-Proposal.pdf"><strong>Baghdad metropolitan study</strong><small>Read the routes, local delivery options and the purchasing case.</small></a>
</nav><p><a href="docs/operator-review/delivery/vehicle-works.svg">Vehicle works plan</a> · <a href="cities/Baghdad/engineering/mechanical/civil/LIVE-STOCK.md">Live viaduct stock</a> · <a href="cities/Baghdad/engineering/mechanical/civil/rail-fed/terminal-yard.png">Terminal yard plan</a> · <a href="cities/Baghdad/METROPOLITAN-NETWORK.md">Baghdad network logic and walking coverage</a></p>
<p>Use the included documents for design review and indicative quotations. References to the wider engineering repository open with an internet connection. <a href="https://github.com/modernecotech/OpenSourceRail/tree/main/docs/operator-review">Full workplan, screens and sources</a></p></main></html>"""


def document_content(path, included):
    if path.suffix != '.md':
        return path.read_bytes()

    def resolve_link(match):
        label, destination = match.groups()
        parts = urlsplit(destination)
        if parts.scheme or parts.netloc or not parts.path:
            return match.group()
        target = (path.parent / parts.path).resolve()
        if target in included or not target.is_relative_to(ROOT):
            return match.group()
        route = quote(target.relative_to(ROOT).as_posix())
        suffix = '#' + parts.fragment if parts.fragment else ''
        return label + '(https://github.com/modernecotech/OpenSourceRail/blob/main/' + route + suffix + ')'
    return re.sub(r'(\[[^]\n]*\])\(([^()\s]+)\)', resolve_link, path.read_text()).encode()


class WorkshopLinks(HTMLParser):
    def __init__(self, page, members):
        super().__init__()
        self.page = page
        self.members = members

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in {'href', 'src'} or not value:
                continue
            parts = urlsplit(value)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(self.page), unquote(parts.path)))
            if target not in self.members:
                raise ValueError(f'Offline workshop page {self.page} is missing {target}')


def checked_airport_enquiry(layout, stem):
    report = (SIMULATION / "AUDIT-RESULTS.md").read_text()
    match = re.search(r"^Evaluation `([a-f0-9]{64})`$", report, re.MULTILINE)
    enquiry_path = SIMULATION / (stem + ".zip")
    receipt_path = SIMULATION / (stem + ".receipt.json")
    contents = enquiry_path.read_bytes()
    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    with ZipFile(io.BytesIO(contents)) as archive:
        names = archive.namelist()
        manifest = json.loads(archive.read("manifest.json"))
        checksums = manifest["members_sha256"]
        receipt_fields = ("candidate_id", "evaluation_id", "issue_id", "layout")
        if (not match or manifest["evaluation_id"] != match[1] or manifest["layout"] != layout
                or receipt != {key: manifest[key] for key in receipt_fields}
                or manifest["purpose"] != "budgetary enquiry" or manifest["fabrication_release"] is not False
                or manifest["operating_authorisation"] is not False or manifest["physical_acceptance"] is not False
                or manifest["investment_selection"] is not None
                or len(names) != len(set(names)) or set(checksums) != set(names) - {"manifest.json"}
                or any(hashlib.sha256(archive.read(name)).hexdigest() != digest for name, digest in checksums.items())):
            raise ValueError("Rebuild the corrected Airport enquiry from the published audit")
    return {enquiry_path.relative_to(ROOT).as_posix(): contents,
            receipt_path.relative_to(ROOT).as_posix(): receipt_bytes}


def workshop_files():
    files = set()
    for f in HERE.rglob('*'):
        if f.suffix in {'.md', '.html', '.css', '.js', '.png', '.json', '.ifc', '.svg', '.pdf'} and f.is_file():
            files.add(f)
    files.update(ROOT / f for f in ('LICENSE.md', 'cities/Baghdad/Baghdad-Metro-Proposal.pdf',
                 'cities/Iraq/data/Speed-and-cost.html',
                 'cities/Iraq/Baghdad-stages/network.svg',
                 'cities/Iraq/Baghdad-stages/Quote-check.html',
                 'cities/Iraq/Iraqi-Railway-Company/Baghdad-capital.xlsx',
                 'cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf',
                 'cities/Iraq/data/Iraq_Feeder_Planner.html',
                 'cities/Baghdad/IRAQ-CAPITAL.md', 'cities/Baghdad/IRAQ-ESTIMATES.md', 'cities/Baghdad/IRAQ-POWER.md',
                 'cities/Baghdad/airport-integration.html', 'cities/Baghdad/airport-integration.css',
                 'cities/Baghdad/CITYWIDE-SERVICE.md', 'cities/Baghdad/citywide-service.json',
                 'cities/Baghdad/CENTRAL-ACCESS.md', 'cities/Baghdad/central-access.json',
                 'cities/Baghdad/maps/central-access.geojson', 'cities/Baghdad/maps/baghdad-central-access.png',
                 'cities/Baghdad/METROPOLITAN-NETWORK.md', 'cities/Baghdad/METROPOLITAN-DELIVERY.md',
                 'cities/Baghdad/metropolitan-network.json', 'cities/Baghdad/maps/baghdad-metropolitan-network.geojson',
                 'cities/Baghdad/THREE-RING-STUDY.md', 'cities/Baghdad/three-ring-study.json.gz',
                 'cities/Baghdad/maps/baghdad-three-ring-comparison.png',
                 'cities/Baghdad/maps/baghdad-three-ring-trial.geojson',
                 'cities/Baghdad/TRAIN-AND-STATION.md', 'cities/Baghdad/train-operation.toml',
                 'cities/Baghdad/station-interface.svg', 'cities/Baghdad/vehicle-layout.svg',
                 'docs/assets/assembly-animations/train-terminal.jpg',
                 'cities/Baghdad/maps/baghdad-metropolitan-network.png',
                 'cities/Baghdad/engineering/mechanical/civil/LIVE-STOCK.md',
                 'cities/Baghdad/engineering/mechanical/civil/CURVED-BEAM-PROGRAMME.md',
                 'cities/Baghdad/engineering/mechanical/civil/rail-fed/terminal-yard.png',
                 'cities/Baghdad/engineering/mechanical/civil/curved-beam-families.svg',
                 'cities/Baghdad/residential-access.toml',
                 'cities/Baghdad/maps/baghdad-network.geojson', 'cities/Baghdad/maps/baghdad-network.png',
                 'cities/Baghdad/maps/central-service.geojson', 'cities/Baghdad/maps/baghdad-central-service.png',
                 'cities/Baghdad/engineering/prototype/review.html', 'cities/Baghdad/engineering/prototype/airport-prototype.zip',
                 'cities/Baghdad/engineering/prototype/airport-enquiries.zip',
                 'cities/Baghdad/engineering/prototype/sourcing-verification.json', 'cities/Baghdad/engineering/prototype/PROCUREMENT-PLAN.md', 'cities/Baghdad/engineering/prototype/sourcing-estimate.json',
                 'cities/Baghdad/engineering/prototype/README.md', 'cities/Baghdad/engineering/prototype/mechanical.md',
                 'cities/Baghdad/engineering/prototype/PRODUCTION-READINESS.md',
                 'cities/Baghdad/engineering/commissioning/COMMISSIONING.md', 'cities/Baghdad/engineering/controls/STATION-BENCH.md',
                 'cities/Baghdad/engineering/controls/BRAKE-RELEASE.md',
                 'cities/Baghdad/airport-dossier.zip', 'cities/Baghdad/airport-time-distance.svg',
                 'cities/Baghdad/airport-traction-single-line.svg', 'cities/Baghdad/SERVICE-DIAGRAMS.md', 'cities/Baghdad/AIRPORT-OPENING.md', 'cities/Baghdad/maps/STATION-PRICING.md',
                 'cities/Baghdad/engineering/mechanical/civil/SPAN-COMPARISON.md',
                 'cities/Baghdad/engineering/mechanical/vehicle/SECTION-POWER.md', 'cities/Baghdad/service-diagrams.html',
                 'cities/Baghdad/service-diagrams.js', 'cities/Baghdad/service-diagrams.css',
                 'cities/Baghdad/COST-AND-DELIVERY.md', 'cities/Baghdad/BUYER-COMPARISON.md', 'cities/Baghdad/PROCUREMENT.md',
                 'cities/Baghdad/maps/Baghdad-148km.png', 'cities/Baghdad/maps/Baghdad-606km.png',
                 'docs/reference-v07/cost/README.md', 'docs/reference-v07/integration/TIMETABLE.md'))
    files.update((ROOT / 'cities/Baghdad/engineering/prototype').glob('*-guide.md'))
    raw = (HERE/'twins/models.js').read_text().strip()
    models = json.loads(raw.removeprefix('window.RAIL_MODELS=').removesuffix(';'))
    for m in models.values():
        files.update(ROOT / path for path in m['links'].values())
    files.update(SIMULATION / name for name in (
        "AUDIT-RESULTS.md", "ASSUMPTION-AUDIT.md", "ALIGNMENT-DEMAND.md",
        "vehicle-audit-guide.md", "audit-production-guide.md", "audit-verification.json",
        "saloon-trial.json", "battery-trial.json",
    ))
    raw = (HERE / 'finance/enquiries-data.js').read_text().strip()
    enquiries = json.loads(raw.removeprefix('const railwayEnquiries = ').removesuffix(';'))
    # Supply the exact drawing or record named in each downloadable enquiry.
    records = {}
    for railway in enquiries.values():
        for article in railway['lots']:
            for name, digest in article['records'].items():
                path = ROOT / name
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise ValueError(f'Refresh the supplier enquiry for {name}')
                records[path] = digest
    files.update(records)
    # Keep relative links from the original quotation records usable offline.
    for path in records:
        if path.suffix == '.md':
            for destination in re.findall(r'\[[^]\n]*\]\(([^()\s]+)\)', path.read_text()):
                parts = urlsplit(destination)
                if not parts.scheme and not parts.netloc and parts.path:
                    target = (path.parent / parts.path).resolve()
                    if target.is_relative_to(ROOT) and target.is_file():
                        files.add(target)
    members = {'START.html': START.encode()}
    for layout, stem in (("paired6", "audited-enquiry"), ("radial30", "audited-enquiry-radial30")):
        payload = checked_airport_enquiry(layout, stem)
        members.update(payload)
    offline_files = files | {ROOT / name for name in members}
    for path in sorted(files):
        members[path.relative_to(ROOT).as_posix()] = (
            path.read_bytes() if path in records else document_content(path, offline_files))
    for page, content in members.items():
        if page.endswith('.html'):
            WorkshopLinks(page, members).feed(content.decode())
    return members


def current(destination, members):
    try:
        with ZipFile(destination) as archive:
            return (archive.namelist() == list(members) and
                    all(archive.read(name) == content for name, content in members.items()))
    except (FileNotFoundError, BadZipFile):
        return False


def build(members=None):
    members = workshop_files() if members is None else members
    buffer = io.BytesIO()
    with ZipFile(buffer, 'w') as archive:
        for name, content in members.items():
            info = ZipInfo(name, (2026, 11, 19, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    return buffer.getvalue()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    dest = HERE / 'OpenSourceRail-Operator-Kit.zip'
    members = workshop_files()
    if not current(dest, members):
        if args.check:
            raise SystemExit('Rebuild the operator kit from the published files')
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temporary:
            path = Path(temporary.name)
        try:
            path.write_bytes(build(members))
            path.chmod(0o644)
            path.replace(dest)
        finally:
            path.unlink(missing_ok=True)
