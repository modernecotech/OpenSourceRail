"""Current documentation context preserves historical scope and source identity."""
from hashlib import sha256
from pathlib import Path
import re
import pytest
from engineering import readme_context as context


def test_current_entrypoints_separate_release_and_retained_station_launch():
    text = '# Tools\n\nLocal implementation details.\n'
    updated = context.render(text, 'tools/README.md')
    assert updated.startswith('# Tools\n')
    assert 'published v0.7.2 Baghdad opening study' in updated
    assert 'v0.8 production preparation' in updated
    assert 'v0.6 passive-wheel vehicle is a separate research selector' in updated
    assert 'Safety and accessibility remain mandatory' in updated
    assert 'maglev' not in updated.lower()
    assert updated.endswith('Local implementation details.\n')
    assert context.render(updated, 'tools/README.md') == updated


def test_separate_magnetic_method_entrypoint_uses_current_context_without_archive_route():
    name = 'engineering/ferrite_maglev/README.md'
    updated = context.render('# Retained method\n\nOriginal method details.\n', name)
    assert 'The published v0.7.2 Baghdad opening study' in updated
    assert 'docs/archives/v0.5-maglev/README.md' not in updated
    assert context.category(name) == 'historical-method-entrypoint'
    assert updated.endswith('Original method details.\n')


def test_v06_release_readme_has_an_explicit_inventory_class():
    assert context.category('docs/releases/v0.6.0/README.md') == 'versioned-release-guide'
    assert context.category('docs/releases/v0.7.2/README.md') == 'versioned-release-guide'
    assert context.category('docs/releases/v0.7.1/README.md') == 'versioned-release-guide'


def test_baghdad_proposal_readmes_have_a_planning_class():
    for path in ("README.md", "Mid-Euphrates/README.md", "Iraqi-Railway-Company/README.md"):
        assert context.category("cities/Iraq/" + path) == "strategic-planning-proposal"
    assert context.category('cities/Baghdad/README.md') == 'strategic-planning-proposal'
    assert context.category('cities/Baghdad/PROPOSAL.md') == 'strategic-planning-proposal'


def test_legacy_import_is_the_same_module_and_keeps_monkeypatch_compatibility(monkeypatch):
    from engineering.maglev_research import readme_context as old
    assert old is context
    monkeypatch.setattr(old, 'inventory', lambda root: ['README.md'])
    assert context.inventory(None) == ['README.md']


def test_coverage_binds_neutral_publisher_and_lists_current_entrypoints(tmp_path, monkeypatch):
    (tmp_path / 'README.md').write_text('# Project\n')
    monkeypatch.setattr(context, 'inventory', lambda root: ['README.md'])
    result = context.audit(tmp_path)
    assert result['current']
    assert result['source_sha256'] == {
        'engineering/readme_context.py': sha256(Path(context.__file__).read_bytes()).hexdigest()
    }
    rendered = context.markdown(result)
    assert '-m engineering.readme_context --check' in rendered
    assert 'maintained entrypoints' in rendered
    assert 'engineering.maglev_research' not in rendered


def test_owned_context_cannot_overwrite_source_bound_evidence(tmp_path, monkeypatch):
    name = 'tools/README.md'
    target = tmp_path / name
    target.parent.mkdir()
    target.write_text('# Tools\n\nSource-bound original.\n')
    monkeypatch.setattr(context, 'OWNED', (name,))
    monkeypatch.setattr(context, 'inventory', lambda root: [name])
    monkeypatch.setattr(context, 'bindings', lambda root, names: {name: ['retained-receipt']})
    with pytest.raises(ValueError, match='alter numerical evidence'):
        context.write_owned(tmp_path)
    assert target.read_text() == '# Tools\n\nSource-bound original.\n'


def assert_current_workflow_labels(text):
    """Preserve pinned history; prevent old applications becoming current claims."""
    text=text.lower()
    # The historical cost benchmark has a labelled scope. Keep checking
    # application names throughout the paragraph, including the same line.
    scope = 'legacy imported costs for comparison only'
    labels = text.replace('**' + scope + '.**', '').replace('#' + scope.replace(' ', '-'), '')
    assert not any(label in labels for label in ('legacy','city studio','sim gui','occ gui'))
    historical_link=re.compile(
        r'\[[^\]]+\]\(https://github\.com/modernecotech/opensourcerail/tree/'
        r'(?:v0\.4\.0|v0\.5\.1)\)')
    for paragraph in re.split(r'\n\s*\n',text):
        has_pinned_history=bool(historical_link.search(paragraph))
        current=historical_link.sub('__pinned_historical_release__',paragraph)
        if has_pinned_history:
            assert 'historical' in paragraph, 'Older release links need explicit historical scope'
            prose=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',paragraph)
            assert not re.search(r'\b(?:selected|current|active|default)\b',prose), 'Older releases cannot be the current application'
        assert not any(label in current for label in ('v0.4','v0.5')), 'Unscoped older product label'


def test_pinned_release_links_remain_allowed_with_explicit_historical_scope():
    assert_current_workflow_labels(
        'The [v0.4 release](https://github.com/modernecotech/OpenSourceRail/tree/v0.4.0) '
        'and [v0.5.1 research](https://github.com/modernecotech/OpenSourceRail/tree/v0.5.1) '
        'remain historical foundations; [source archive](../archives/pre-comfort-default/manifest.json).')


@pytest.mark.parametrize('text',[
    'The current reference is v0.4.',
    'Use [v0.4 release](https://github.com/modernecotech/OpenSourceRail/tree/v0.4.0).',
    'Historical [v0.4 release](https://example.invalid/wrong-provenance).',
    'The selected reference is [v0.4 release](https://github.com/modernecotech/OpenSourceRail/tree/v0.4.0). Historical data is retained.',
    'The [v0.4 release](https://github.com/modernecotech/OpenSourceRail/tree/v0.4.0) is the current selected reference. Historical data is retained.',
    'Historical [current reference v0.4](https://github.com/modernecotech/OpenSourceRail/tree/v0.4.0).',
    'Current City Studio application',
    'Start the legacy application.',
    'Use the [older panel](tools.md#legacy-ui).',
    '**Legacy imported costs for comparison only.** Run the legacy application.',
    '**Legacy imported costs for comparison only.** Use the OCC GUI.',
])
def test_current_claims_and_unscoped_release_references_still_fail(text):
    with pytest.raises(AssertionError):assert_current_workflow_labels(text)


def test_imported_cost_context_is_allowed_alongside_current_workflows():
    assert_current_workflow_labels(
        '**Legacy imported costs for comparison only.** [Scope](cities/Iraq/COSTS.md#legacy-imported-costs-for-comparison-only).')


def test_current_front_door_readmes_describe_current_workflows_without_old_app_labels():
    root = Path(context.__file__).resolve().parents[1]
    paths = (
        root / 'README.md',
        root / 'docs/open-source-rail-overview.md',
        root / 'docs/ARCHITECTURE.md',
        root / 'docs/first-adoptable-product.md',
        root / 'docs/capabilities/README.md',
        root / 'docs/workbench/planning/README.md',
        root / 'engineering/trip_dynamics/README.md',
        root / 'docs/archives/pre-comfort-default/README.md',
    )
    for path in paths:
        text = path.read_text().lower()
        try:assert_current_workflow_labels(text)
        except AssertionError as error:raise AssertionError(str(path.relative_to(root))+': '+str(error)) from error
