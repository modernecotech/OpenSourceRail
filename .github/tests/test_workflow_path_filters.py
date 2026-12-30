"""Keep the resource-contract test in the bounded release CI lane."""

from ast import literal_eval
from fnmatch import fnmatchcase
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
STORAGE_TEST = "engineering/development_baseline/tests/test_performance_storage.py"
SOURCE_CONTROL = "engineering/development_baseline/vehicle_cost.py"
HEAVY_WORKFLOWS = (
    ".github/workflows/v06-software-journey.yml",
    ".github/workflows/digital-twin.yml",
    ".github/workflows/reference-cell.yml",
    ".github/workflows/development-baseline.yml",
    ".github/workflows/shared-software.yml",
)

MANUAL_RETAINED_REPLAYS = (
    ".github/workflows/frame-refinement.yml",
    ".github/workflows/engineering-closure.yml",
    ".github/workflows/reconciled-pilot.yml",
)


def test_stale_retained_replays_require_explicit_dispatch():
    for relative in MANUAL_RETAINED_REPLAYS:
        header = (ROOT / relative).read_text().split('permissions:', 1)[0]
        assert '  workflow_dispatch:' in header, relative
        assert '  push:' not in header and '  pull_request:' not in header, relative
        assert '  schedule:' not in header, relative


def _event_paths(workflow: Path, event: str) -> list[str]:
    lines = workflow.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line == f"  {event}:")
    end = next((i for i in range(start + 1, len(lines))
                if ((lines[i].startswith("  ") and not lines[i].startswith("    "))
                    or lines[i] == "jobs:")), len(lines))
    paths_line = next((i for i in range(start + 1, end)
                       if lines[i].startswith("    paths:")), None)
    assert paths_line is not None, f"{workflow} {event} has no paths filter"
    inline = lines[paths_line].split("paths:", 1)[1].strip()
    if inline:
        return list(literal_eval(inline))

    patterns = []
    for line in lines[paths_line + 1:end]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith("      - "):
            break
        patterns.append(literal_eval(line.split("-", 1)[1].strip()))
    return patterns


def _matches(path: str, patterns: list[str]) -> bool:
    included = False
    for pattern in patterns:
        if pattern.startswith("!"):
            if fnmatchcase(path, pattern[1:]):
                included = False
        elif fnmatchcase(path, pattern):
            included = True
    return included


def test_storage_resource_contract_runs_only_in_bounded_fast_lane():
    for relative in HEAVY_WORKFLOWS:
        workflow = ROOT / relative
        for event in ("push", "pull_request"):
            patterns = _event_paths(workflow, event)
            assert patterns[-1] == f"!{STORAGE_TEST}", f"{relative} exclusion must remain last"
            assert not _matches(STORAGE_TEST, patterns), f"{relative} still selects the storage test"
            assert _matches(SOURCE_CONTROL, patterns), f"{relative} lost its source-change trigger"

    release = ROOT / ".github/workflows/v06-software-release.yml"
    for event in ("push", "pull_request"):
        assert _matches(STORAGE_TEST, _event_paths(release, event))

    smoke_tests = (ROOT / ".github/release-smoke-tests.txt").read_text().splitlines()
    assert STORAGE_TEST in smoke_tests
    assert ".github/tests/test_workflow_path_filters.py" in smoke_tests
    workflow_text = release.read_text()
    assert "/.github/tests/test_workflow_path_filters.py" in workflow_text
    for relative in (*HEAVY_WORKFLOWS, ".github/workflows/v06-software-release.yml"):
        assert f"/{relative}" in workflow_text, f"fast lane sparse checkout omits {relative}"


def _sparse_patterns(workflow: Path) -> list[str]:
    lines = workflow.read_text().splitlines()
    start = lines.index("          sparse-checkout: |")
    patterns = []
    for line in lines[start + 1:]:
        if not line.startswith("            "):
            break
        patterns.append(line.strip().lstrip("/"))
    return patterns


def test_every_selected_test_is_available_in_fast_lane_sparse_checkout():
    workflow = ROOT / ".github/workflows/v06-software-release.yml"
    patterns = _sparse_patterns(workflow)
    selected = [line.strip() for line in
                (ROOT / ".github/release-smoke-tests.txt").read_text().splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    missing = [path for path in selected if not _matches(path, patterns)]
    assert not missing, f"Selected tests missing from sparse checkout: {missing}"
    for event in ("push", "pull_request"):
        for path in ("tests/test_corridor_revision.py", "tests/test_corridor_revision_api.py",
                     "engineering/outline/corridor_revision.py", "engineering/outline/city_jobs.py"):
            assert _matches(path, _event_paths(workflow, event))


def test_fast_lane_can_rebuild_the_complete_operator_workshop():
    workflow = ROOT / ".github/workflows/v06-software-release.yml"
    patterns = _sparse_patterns(workflow)
    # pack.py creates START.html in memory. Every other member has a source
    # at the same path, including files outside the Baghdad directory.
    with ZipFile(ROOT / "docs/operator-review/OpenSourceRail-Operator-Kit.zip") as kit:
        inputs = set(kit.namelist()) - {"START.html"}
    missing = sorted(path for path in inputs
                     if not _matches(path, patterns) or not (ROOT / path).is_file())
    assert not missing, f"Operator workshop inputs missing from sparse checkout: {missing}"
    iraq = {path for path in inputs if path.startswith("cities/Iraq/")}
    assert {
        "cities/Iraq/Iraqi-Railway-Company/Baghdad-capital.xlsx",
        "cities/Iraq/Baghdad-stages/Quote-check.html",
        "cities/Iraq/Baghdad-stages/network.svg",
        "cities/Iraq/data/Speed-and-cost.html",
        "cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf",
        "cities/Iraq/data/Iraq_Feeder_Planner.html",
    } <= iraq
    for event in ("push", "pull_request"):
        triggers = _event_paths(workflow, event)
        assert all(_matches(path, triggers) for path in iraq), event


V07_UNRELATED_RETAINED_WORKFLOWS = (
    '.github/workflows/digital-twin.yml',
    '.github/workflows/reference-cell.yml',
    '.github/workflows/development-baseline.yml',
    '.github/workflows/shared-software.yml',
    '.github/workflows/sourced-hardware.yml',
    '.github/workflows/sourcing.yml',
)


def test_standalone_force_and_progress_edits_do_not_launch_retained_campaigns():
    unrelated = (
        'engineering/station_rail/force_evidence.py',
        'tests/test_force_evidence.py',
        'campaigns/v07-execution.json',
        'docs/design-engine/v07-execution/README.md',
        'docs/design-engine/v07-execution/evidence-index.json',
    )
    core = 'engineering/station_rail/vehicle.py'
    for relative in V07_UNRELATED_RETAINED_WORKFLOWS:
        for event in ('push', 'pull_request'):
            patterns = _event_paths(ROOT / relative, event)
            assert not any(_matches(path, patterns) for path in unrelated), (relative, event)
            assert _matches(core, patterns), f'{relative} lost its core vehicle/physics trigger'
            # GitHub evaluates each changed path. An excluded report in a mixed
            # diff must never suppress a relevant core model change.
            assert any(_matches(path, patterns) for path in (*unrelated, core))


def test_force_contract_keeps_fast_and_supported_journey_coverage():
    fast = ROOT / '.github/workflows/v06-software-release.yml'
    journey = ROOT / '.github/workflows/v06-software-journey.yml'
    for event in ('push', 'pull_request'):
        for path in ('engineering/station_rail/force_evidence.py', 'tests/test_force_evidence.py'):
            assert _matches(path, _event_paths(fast, event)), (event, path)
        assert _matches('engineering/station_rail/force_evidence.py', _event_paths(journey, event))


def test_presentation_policy_keeps_fast_contracts_without_retained_physics_replays():
    presentation=('engineering/city_reports/planning-policy.json','tests/test_city_dossier_analysis.py')
    core='engineering/station_rail/vehicle.py'
    for relative in V07_UNRELATED_RETAINED_WORKFLOWS:
        for event in ('push','pull_request'):
            patterns=_event_paths(ROOT/relative,event)
            assert not any(_matches(p,patterns) for p in presentation),(relative,event)
            assert _matches(core,patterns),(relative,event)
            assert any(_matches(p,patterns) for p in (*presentation,core)),(relative,event)
    fast=ROOT/'.github/workflows/v06-software-release.yml'
    shared=ROOT/'.github/workflows/shared-software.yml'
    for event in ('push','pull_request'):
        assert all(_matches(p,_event_paths(fast,event)) for p in presentation)
        for producer in ('engineering/city_reports/analysis.py','engineering/city_reports/render.py'):
            assert _matches(producer,_event_paths(shared,event)),producer
            assert _matches(producer,_event_paths(fast,event)),producer
    smoke=(ROOT/'.github/release-smoke-tests.txt').read_text().splitlines()
    assert 'tests/test_city_dossier_analysis.py' in smoke
    checkout = _sparse_patterns(fast)
    for member in ('docs/design-engine/city-atlas/cities/samawah.json.gz',
                   'docs/design-engine/outline-completion/cities/samawah.json.gz',
                   'engineering/city_reports/planning-policy.json',
                   'engineering/city_reports/analysis.py','engineering/city_reports/render.py'):
        assert _matches(member,checkout),member
    # Source-bound retained publication checks stay strict: these exclusions
    # do not relabel old presentation receipts or grant current validity.


def test_door_workbench_changes_use_bounded_lanes_without_retained_replays():
    door_paths = (
        'engineering/development_baseline/door_readiness.py',
        'engineering/development_baseline/server.py',
        'engineering/development_baseline/web/city-atlas.js',
    )
    retained = (
        'digital-twin.yml', 'reference-cell.yml',
    )
    journey = ROOT / '.github/workflows/v06-software-journey.yml'
    fast = ROOT / '.github/workflows/v06-software-release.yml'
    for event in ('push', 'pull_request'):
        for name in retained:
            paths = _event_paths(ROOT / '.github/workflows' / name, event)
            assert not any(_matches(path, paths) for path in door_paths), (name, event)
            assert _matches(SOURCE_CONTROL, paths), (name, event)
        journey_paths = _event_paths(journey, event)
        assert all(_matches(path, journey_paths) for path in door_paths)
        assert _matches(door_paths[0], _event_paths(fast, event))


def test_generated_documentation_index_uses_fast_check_without_physics_replay():
    fast=ROOT/'.github/workflows/v06-software-release.yml'
    shared=ROOT/'.github/workflows/shared-software.yml'
    for event in ('push','pull_request'):
        assert _matches('docs/INDEX.md', _event_paths(fast,event))
        assert not _matches('docs/INDEX.md', _event_paths(shared,event))
        assert _matches(SOURCE_CONTROL, _event_paths(shared,event))
    text=fast.read_text()
    assert text.index('Verify the maintained documentation index') < text.index('Install the small Python test environment')
    assert 'python tools/automation/generate-doc-index.py --check' in text
    assert '/tools/automation/doc_index_policy.py' in text
    assert "['git', 'sparse-checkout', 'add', '--stdin']" in text


def test_baghdad_model_changes_use_fast_lane_without_legacy_replays():
    paths = ('engineering/outline/baghdad_system.py',
             'engineering/outline/baghdad_viaduct.py',
             'engineering/outline/tests/test_baghdad_system.py')
    fast = ROOT / '.github/workflows/v06-software-release.yml'
    legacy = tuple(ROOT / '.github/workflows' / name for name in
                   ('v06-software-journey.yml', 'development-baseline.yml', 'shared-software.yml'))
    for event in ('push', 'pull_request'):
        assert all(_matches(path, _event_paths(fast, event)) for path in paths)
        for workflow in legacy:
            assert not any(_matches(path, _event_paths(workflow, event)) for path in paths)


def test_wheel_frontend_checks_have_installed_browser_and_fail_before_long_models():
    text=(ROOT/'.github/workflows/development-baseline.yml').read_text()
    current=text.split('  current-contracts:\n',1)[1].split('  retired-reference-methods:\n',1)[0]
    assert current.index('      - run: npm ci') < current.index('Current front-door publication and documentation contracts')
    assert current.index('generate-doc-index.py --check') < current.index('npx playwright install --with-deps chromium')
    assert current.index('npx playwright install --with-deps chromium') < current.index('run: npm run test:frontend')
    assert current.index('run: npm run test:frontend') < current.index('Current vehicle, policy, planning and reference-integrity contracts')
    assert 'tests/test_viaduct_admission.py' in current
    assert 'tests/test_viaduct_publication.py' not in current


def test_airport_and_journey_verifiers_run_in_their_own_lanes():
    workflows = ROOT / '.github/workflows'
    fast = workflows / 'v06-software-release.yml'
    journey = workflows / 'v06-software-journey.yml'
    shared = workflows / 'shared-software.yml'
    wheel = workflows / 'development-baseline.yml'
    trip = workflows / 'trip-dynamics.yml'
    installer = 'tools/automation/check-airport-install.py'
    browsers = ('tools/automation/tests/verify-v06-software-journey-a.mjs',
                'tools/automation/tests/verify-v07-samawah-corridor.mjs')
    airport_test = 'engineering/outline/tests/test_baghdad_airport_single_line.py'
    airport_model = 'cities/Baghdad/airport_single_line.py'
    airport_packet = 'cities/Baghdad/airport-dossier.zip'
    airport_inputs = (installer, airport_test, airport_model, airport_packet)
    workflow_inputs = tuple(str(path.relative_to(ROOT)) for path in (wheel, shared, trip, fast, journey))

    for event in ('push', 'pull_request'):
        for workflow, included, excluded in (
            (trip, ('engineering/trip_dynamics/__main__.py',), ('osr',)),
            (wheel, ('osr', SOURCE_CONTROL), (*browsers, *airport_inputs)),
            (shared, ('osr', SOURCE_CONTROL), (*browsers, *airport_inputs)),
            (fast, (*airport_inputs, *workflow_inputs), ()),
            (journey, browsers, ()),
        ):
            patterns = _event_paths(workflow, event)
            for path in included:
                assert _matches(path, patterns), (workflow, event, path)
            for path in excluded:
                assert not _matches(path, patterns), (workflow, event, path)
            assert any(_matches(path, patterns) for path in (*excluded, included[0]))

    text = fast.read_text()
    assert f'            /{installer}\n' in text
    assert '            /.github/workflows/trip-dynamics.yml\n' in text
    assert f'        run: python {installer} --revision HEAD\n' in text
    for browser in browsers:
        assert f'node {browser} ' in journey.read_text()
