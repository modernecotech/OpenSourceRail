"""Transactional identities, change review, telemetry and lifecycle audit."""
import hmac
import json
import sqlite3
import time
import threading
import uuid
from contextlib import contextmanager, closing
from datetime import datetime

from .config import digest, finite, identifier, validate_package
from .executive import attest, canonical, decide, sha256, validate_ballot, validate_policy, validate_proposal


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError('Timestamp must be ISO 8601 with timezone')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Timestamp timezone required')
    return dt.timestamp()


class Store:
    def __init__(self, path):
        self.path = str(path)
        # Queue telemetry writers locally instead of making every HTTP thread
        # contend in SQLite busy-handler sleeps. SQLite still arbitrates other
        # connections/processes; the transaction remains the atomic boundary.
        self._telemetry_lock = threading.Lock()
        # Avoid hundreds of short SQLite cursors competing with concurrent
        # full snapshots for the interpreter. Views remain fresh transactions;
        # no response cache, quality delay or lock shared with writers.
        self._view_lock = threading.Lock()
        with self.connect() as db:
            db.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS packages (hash TEXT PRIMARY KEY, city TEXT, environment TEXT, body TEXT, actor TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS assets (scope TEXT PRIMARY KEY, city TEXT, environment TEXT, asset_id TEXT, package TEXT, body TEXT, state TEXT DEFAULT 'as-designed', configuration_status TEXT NOT NULL DEFAULT 'active');
            CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, scope TEXT, measurement TEXT, source TEXT, sequence INTEGER, source_time REAL, received REAL, value REAL, quality TEXT, unit TEXT, fingerprint TEXT, UNIQUE(scope,measurement,source,sequence));
            CREATE INDEX IF NOT EXISTS readings_latest ON readings(scope,measurement,id DESC);
            CREATE TABLE IF NOT EXISTS alarms (key TEXT PRIMARY KEY, scope TEXT, rule TEXT, pending REAL, active INTEGER DEFAULT 0, incident TEXT, last_event REAL DEFAULT 0, occurrences INTEGER DEFAULT 0, case_id TEXT, erp_status TEXT, acknowledged_by TEXT, acknowledged_at REAL, acknowledged_occurrence INTEGER);
            CREATE TABLE IF NOT EXISTS outbox (id TEXT PRIMARY KEY, incident TEXT, body TEXT, state TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, next_try REAL DEFAULT 0, error TEXT, response TEXT);
            CREATE TABLE IF NOT EXISTS commands (id TEXT PRIMARY KEY, scope TEXT, body TEXT, fingerprint TEXT, actor TEXT, state TEXT, expires REAL, result TEXT);
            CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, at REAL, actor TEXT, action TEXT, scope TEXT, body TEXT);
            CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, scope TEXT, kind TEXT, actor TEXT, body TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS installations (id TEXT PRIMARY KEY, scope TEXT, serial TEXT, batch TEXT, revision TEXT, evidence TEXT, installed REAL, removed REAL);
            CREATE UNIQUE INDEX IF NOT EXISTS installed_position ON installations(scope) WHERE removed IS NULL;
            CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, scope TEXT, body TEXT, actor TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS executive_proposals (
                id TEXT PRIMARY KEY, city TEXT NOT NULL, environment TEXT NOT NULL,
                body TEXT NOT NULL, context TEXT NOT NULL, context_sha256 TEXT NOT NULL,
                actor TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL,
                state TEXT NOT NULL DEFAULT 'collecting', decision TEXT,
                decision_sha256 TEXT, attestation TEXT, finalized REAL);
            CREATE TABLE IF NOT EXISTS executive_ballots (
                id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL, subject TEXT NOT NULL,
                body TEXT NOT NULL, body_sha256 TEXT NOT NULL, created REAL NOT NULL,
                UNIQUE(proposal_id,subject),
                FOREIGN KEY(proposal_id) REFERENCES executive_proposals(id));
            CREATE TABLE IF NOT EXISTS executive_actions (
                id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL UNIQUE, city TEXT NOT NULL,
                environment TEXT NOT NULL, body TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'pending', created REAL NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0, next_try REAL NOT NULL DEFAULT 0,
                error TEXT, response TEXT,
                FOREIGN KEY(proposal_id) REFERENCES executive_proposals(id));
            ''')
            # Forward-only migrations keep existing pilot historians usable.
            asset_columns = {row['name'] for row in db.execute('PRAGMA table_info(assets)')}
            if 'configuration_status' not in asset_columns:
                db.execute("ALTER TABLE assets ADD COLUMN configuration_status TEXT NOT NULL DEFAULT 'active'")
            alarm_columns = {row['name'] for row in db.execute('PRAGMA table_info(alarms)')}
            if 'acknowledged_at' not in alarm_columns:
                db.execute('ALTER TABLE alarms ADD COLUMN acknowledged_at REAL')
            if 'acknowledged_occurrence' not in alarm_columns:
                db.execute('ALTER TABLE alarms ADD COLUMN acknowledged_occurrence INTEGER')

            # Old pilot databases may display an acknowledgement from a prior
            # repeat. Keep the audit entries and retire only the stale display.
            db.execute("""UPDATE alarms SET acknowledged_by=NULL,acknowledged_at=NULL,
                acknowledged_occurrence=NULL WHERE acknowledged_by IS NOT NULL
                AND acknowledged_occurrence IS NOT occurrences""")

            outbox_columns = {row['name'] for row in db.execute('PRAGMA table_info(outbox)')}
            for column in ('city', 'environment', 'asset_id'):
                if column not in outbox_columns:
                    db.execute(f'ALTER TABLE outbox ADD COLUMN {column} TEXT')
            # Existing event payloads retain scope even after an alarm is replaced.
            db.execute("""UPDATE outbox SET city=json_extract(body,'$.city'),
                environment=json_extract(body,'$.environment'), asset_id=json_extract(body,'$.asset_id')
                WHERE city IS NULL AND json_valid(body)""")
            executive_action_columns = {row['name'] for row in db.execute('PRAGMA table_info(executive_actions)')}
            for column, definition in [('attempts', 'INTEGER NOT NULL DEFAULT 0'),
                                       ('next_try', 'REAL NOT NULL DEFAULT 0'),
                                       ('error', 'TEXT'), ('response', 'TEXT')]:
                if column not in executive_action_columns:
                    db.execute(f'ALTER TABLE executive_actions ADD COLUMN {column} {definition}')
            # Version-one packets did not embed the proposal and decision needed
            # for independent ERP verification. Never upgrade them into delivery.
            db.execute("UPDATE executive_actions SET state='requires-reissue' WHERE state='ready-for-erp-draft-adapter'")
            db.executescript("""
                CREATE INDEX IF NOT EXISTS assets_city_environment ON assets(city,environment);
                CREATE INDEX IF NOT EXISTS assets_site ON assets(city,environment,json_extract(body,'$.site_id'));
                CREATE INDEX IF NOT EXISTS outbox_city_environment ON outbox(city,environment);
                CREATE INDEX IF NOT EXISTS outbox_pending ON outbox(state,next_try);
                CREATE INDEX IF NOT EXISTS outbox_incident ON outbox(incident,state);
                CREATE INDEX IF NOT EXISTS alarms_scope ON alarms(scope);
                CREATE INDEX IF NOT EXISTS installations_scope ON installations(scope,installed);
                CREATE INDEX IF NOT EXISTS evidence_scope ON evidence(scope);
                CREATE INDEX IF NOT EXISTS commands_scope ON commands(scope);
                CREATE INDEX IF NOT EXISTS executive_proposals_scope ON executive_proposals(city,environment,created);
                CREATE INDEX IF NOT EXISTS executive_ballots_proposal ON executive_ballots(proposal_id,created);
                CREATE INDEX IF NOT EXISTS executive_actions_scope ON executive_actions(city,environment,created);
                CREATE INDEX IF NOT EXISTS executive_actions_pending ON executive_actions(state,next_try);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def scope(city, environment, asset):
        return '|'.join([identifier(city), identifier(environment), identifier(asset)])

    @staticmethod
    def audit(db, actor, action, scope, body):
        db.execute('INSERT INTO audit(at,actor,action,scope,body) VALUES(?,?,?,?,?)', (time.time(), actor, action, scope, json.dumps(body, allow_nan=False)))

    @staticmethod
    def _value_changes(before, after, prefix=''):
        """Return exact changed leaves without repeating unchanged package bodies."""
        if before == after:
            return []
        if isinstance(before, dict) and isinstance(after, dict):
            changes = []
            for key in sorted(before.keys() | after.keys()):
                path = f'{prefix}.{key}' if prefix else key
                if key not in before:
                    changes.append({'path': path, 'kind': 'added', 'before': None, 'after': after[key]})
                elif key not in after:
                    changes.append({'path': path, 'kind': 'removed', 'before': before[key], 'after': None})
                else:
                    changes.extend(Store._value_changes(before[key], after[key], path))
            return changes
        return [{'path': prefix, 'kind': 'changed', 'before': before, 'after': after}]

    @staticmethod
    def _change_categories(change_type, changes, asset):
        fields = {row['path'].split('.', 1)[0] for row in changes}
        categories = set()
        mapping = {
            'engineering_revision': 'design-definition',
            'component_type_id': 'design-definition',
            'planned_asset_id': 'asset-topology',
            'parent_asset_id': 'asset-topology',
            'site_id': 'asset-topology',
            'source_asset_ids': 'asset-topology',
            'ifc_global_id': 'asset-topology',
            'source_crates': 'embedded-runtime',
            'measurements': 'telemetry-contract',
            'telemetry_namespace': 'telemetry-contract',
            'source_id': 'telemetry-contract',
            'binding_status': 'telemetry-contract',
            'supplier_binding': 'telemetry-contract',
            'physical_serial_id': 'telemetry-contract',
            'alarms': 'alarm-maintenance',
            'commands': 'command-boundary',
            'manufacturing_method': 'design-definition',
            'company_id': 'business-execution',
            'erp_project': 'business-execution',
            'erp_item_code': 'business-execution',
            'erp_asset_id': 'business-execution',
            'name': 'operator-display',
            'equipment_type': 'operator-display',
            'fuxa_device_id': 'operator-display',
        }
        for field in fields:
            if field in mapping:
                categories.add(mapping[field])
        if 'manufacturing_method' in fields:
            categories.update({'business-execution', 'operator-display'})
        if change_type in ('added', 'removed'):
            categories.update({'design-definition', 'asset-topology', 'operator-display'})
            if asset.get('source_crates'):
                categories.add('embedded-runtime')
            if asset.get('measurements'):
                categories.add('telemetry-contract')
            if asset.get('alarms'):
                categories.add('alarm-maintenance')
            if asset.get('commands'):
                categories.add('command-boundary')
            if any(asset.get(key) for key in ('erp_project', 'erp_item_code', 'erp_asset_id')):
                categories.add('business-execution')
        return sorted(categories)

    @staticmethod
    def _dependencies(before, after):
        values = [value for value in (before, after) if value]
        def unique(field, many=False):
            found = set()
            for value in values:
                item = value.get(field, [] if many else '')
                found.update(item if many else [item])
            return sorted(v for v in found if v)
        methods = [value.get('manufacturing_method') for value in values
                   if isinstance(value.get('manufacturing_method'), dict)]
        return {
            'component_type_ids': unique('component_type_id'),
            'parent_asset_ids': unique('parent_asset_id'),
            'source_asset_ids': unique('source_asset_ids', True),
            'source_crates': unique('source_crates', True),
            'ifc_global_ids': unique('ifc_global_id'),
            'erp_projects': unique('erp_project'),
            'erp_item_codes': unique('erp_item_code'),
            'erp_asset_ids': unique('erp_asset_id'),
            'manufacturing_method_ids': sorted({row.get('method_id') for row in methods if row.get('method_id')}),
            'manufacturing_product_ids': sorted({item for row in methods for item in row.get('product_ids', [])}),
            'manufacturing_tooling_ids': sorted({item for row in methods for item in row.get('tooling_ids', [])}),
        }

    @staticmethod
    def _review_steps(change_type, categories, records):
        steps = set()
        category_steps = {
            'design-definition': 'Review drawings, calculations, quantities and derived engineering evidence.',
            'asset-topology': 'Review CAD/BIM/GIS interfaces, parent assembly and installed-position mapping.',
            'embedded-runtime': 'Rebuild affected source crates and repeat their native and adapter contract tests.',
            'telemetry-contract': 'Review units, ranges, scaling, timestamp, disconnect and invalid-value behaviour.',
            'alarm-maintenance': 'Review alarm persistence, thresholds, response and ERP maintenance routing.',
            'command-boundary': 'Review controller ownership, bounds, expiry and local permissive conditions.',
            'business-execution': 'Review ERP Item/BOM mappings and matching procurement, stock and production records.',
            'operator-display': 'Review FUXA/Workbench labels, navigation and operator task presentation.',
        }
        steps.update(category_steps[c] for c in categories if c in category_steps)
        if records['evidence'] or records['installations']:
            steps.add('Reassess the listed installation, inspection, commissioning and maintenance evidence; do not overwrite it.')
        if change_type == 'added':
            steps.add('Complete the normal execution, installation and commissioning evidence sequence before use.')
        if change_type == 'removed':
            steps.add('Confirm safe retirement, unresolved alarms/cases and replacement or removal evidence.')
        return sorted(steps)

    def _package_review(self, db, package):
        row = db.execute(
            'SELECT hash,body FROM packages WHERE city=? AND environment=? ORDER BY created DESC LIMIT 1',
            (package['city'], package['environment'])).fetchone()
        baseline = json.loads(row['body']) if row else None
        before_assets = {a['asset_id']: a for a in baseline['equipment']} if baseline else {}
        after_assets = {a['asset_id']: a for a in package['equipment']}
        prefix = package['city'] + '|' + package['environment'] + '|'
        scoped = 'substr(scope,1,?)=?'
        scoped_args = (len(prefix), prefix)
        evidence = {}
        for item in db.execute(f'SELECT * FROM evidence WHERE {scoped} ORDER BY scope,created,id', scoped_args):
            body = json.loads(item['body'])
            evidence.setdefault(item['scope'], []).append({
                'id': item['id'], 'kind': item['kind'], 'actor': item['actor'],
                'engineering_revision': body.get('engineering_revision'),
                'references': body.get('references', []), 'result': body.get('result'),
                'created': item['created'], 'review_status': 'requires-review',
            })
        installations = {}
        for item in db.execute(f'SELECT * FROM installations WHERE {scoped} ORDER BY scope,installed,id', scoped_args):
            installations.setdefault(item['scope'], []).append({key: item[key] for key in
                ('id', 'serial', 'batch', 'revision', 'evidence', 'installed', 'removed')})
        alarms = {}
        for item in db.execute(f"SELECT * FROM alarms WHERE {scoped} AND (active=1 OR (case_id IS NOT NULL AND COALESCE(erp_status,'') NOT IN ('Closed','Resolved'))) ORDER BY scope,rule", scoped_args):
            alarms.setdefault(item['scope'], []).append({key: item[key] for key in
                ('rule', 'active', 'incident', 'occurrences', 'case_id', 'erp_status')})
        commands = {}
        for item in db.execute(f"SELECT * FROM commands WHERE {scoped} AND state IN ('requested','accepted') ORDER BY scope,id", scoped_args):
            body = json.loads(item['body'])
            commands.setdefault(item['scope'], []).append({
                'id': item['id'], 'state': item['state'], 'actor': item['actor'],
                'command': body.get('command'), 'expires': item['expires'],
            })

        changes = []
        for asset_id in sorted(before_assets.keys() | after_assets.keys()):
            before, after = before_assets.get(asset_id), after_assets.get(asset_id)
            if before == after:
                continue
            change_type = 'added' if before is None else 'removed' if after is None else 'changed'
            value_changes = [] if change_type != 'changed' else self._value_changes(before, after)
            reference = after or before
            categories = self._change_categories(change_type, value_changes, reference)
            scope = self.scope(package['city'], package['environment'], asset_id)
            records = {
                'installations': installations.get(scope, []),
                'evidence': evidence.get(scope, []),
                'open_alarms_or_cases': alarms.get(scope, []),
                'pending_commands': commands.get(scope, []),
            }
            changes.append({
                'asset_id': asset_id, 'name': reference.get('name', asset_id),
                'change_type': change_type,
                'before_sha256': digest(before) if before else None,
                'after_sha256': digest(after) if after else None,
                'changed_values': value_changes,
                'categories': categories,
                'dependencies': self._dependencies(before, after),
                'affected_records': records,
                'required_reviews': self._review_steps(change_type, categories, records),
            })

        package_changes = self._value_changes(
            {k: v for k, v in (baseline or {}).items() if k not in ('sha256', 'equipment')},
            {k: v for k, v in package.items() if k not in ('sha256', 'equipment')})
        summary = {
            'added': sum(c['change_type'] == 'added' for c in changes),
            'changed': sum(c['change_type'] == 'changed' for c in changes),
            'removed': sum(c['change_type'] == 'removed' for c in changes),
            'unchanged': len(before_assets.keys() & after_assets.keys()) - sum(c['change_type'] == 'changed' for c in changes),
            'package_values_changed': len(package_changes),
            'installed_serials_affected': sum(len(c['affected_records']['installations']) for c in changes),
            'evidence_records_requiring_review': sum(len(c['affected_records']['evidence']) for c in changes),
            'open_alarms_or_cases': sum(len(c['affected_records']['open_alarms_or_cases']) for c in changes),
            'pending_commands': sum(len(c['affected_records']['pending_commands']) for c in changes),
        }
        blockers = []
        if baseline and package['environment'] == 'physical':
            blockers.append('Physical mapping changes require a separately commissioned migration.')
        for change in changes:
            if any(row['path'] == 'component_type_id' for row in change['changed_values']):
                blockers.append(f"{change['asset_id']}: component substitution requires explicit replacement.")
            if change['change_type'] == 'removed' and any(not row['removed'] for row in change['affected_records']['installations']):
                blockers.append(f"{change['asset_id']}: installed serial requires recorded removal or replacement.")
            if change['change_type'] == 'changed' and 'command-boundary' in change['categories'] and change['affected_records']['pending_commands']:
                blockers.append(f"{change['asset_id']}: command contract cannot change while requests are pending.")
        status = 'initial-installation' if baseline is None else 'no-change' if not changes and not package_changes else 'review-required'
        review = {
            'schema': 'osr-supervisory-change-review/1',
            'city': package['city'], 'environment': package['environment'],
            'status': status,
            'baseline_sha256': row['hash'] if row else None,
            'proposed_sha256': package['sha256'],
            'baseline_engineering_revision': baseline.get('engineering_revision') if baseline else None,
            'proposed_engineering_revision': package['engineering_revision'],
            'summary': summary, 'package_changes': package_changes, 'equipment_changes': changes,
            'application': {'automatic_apply_permitted': not blockers, 'blockers': blockers},
            'scope_isolation': {'target': f"{package['city']}|{package['environment']}",
                                'other_city_environments_mutated': False},
            'authority': 'Preview only: the accepted baseline, append-only evidence and other city/environment scopes are unchanged; review is not engineering or railway approval.',
        }
        review['sha256'] = digest(review)
        return review

    def package_review(self, package):
        """Compare a proposal with the live baseline without changing either."""
        validate_package(package)
        with self.connect() as db:
            return self._package_review(db, package)

    def apply(self, package, actor, expected=None, review_sha256=None):
        validate_package(package)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            existing = db.execute('SELECT hash FROM packages WHERE city=? AND environment=? ORDER BY created DESC LIMIT 1', (package['city'], package['environment'])).fetchone()
            if existing and existing['hash'] == package['sha256']:
                return {'created': False, 'sha256': package['sha256']}
            if existing and expected != existing['hash']:
                raise ValueError('Configuration changed: review diff and provide expected previous hash')
            review = self._package_review(db, package) if existing else None
            if existing and (not isinstance(review_sha256, str) or not hmac.compare_digest(review_sha256, review['sha256'])):
                raise ValueError('Package or affected lifecycle records changed after review; preview again')
            if review and review['application']['blockers']:
                raise ValueError('Automatic apply blocked: ' + ' '.join(review['application']['blockers']))
            # Identity rows survive package revisions. Removed positions stay as history.
            package_scopes = {self.scope(a['city'], a['environment'], a['asset_id']) for a in package['equipment']}
            configured = db.execute('SELECT scope,configuration_status FROM assets WHERE city=? AND environment=?',
                                    (package['city'], package['environment'])).fetchall()
            for row in configured:
                if row['scope'] in package_scopes or row['configuration_status'] == 'retired':
                    continue
                db.execute("UPDATE assets SET configuration_status='retired' WHERE scope=?", (row['scope'],))
                commands = db.execute("SELECT id FROM commands WHERE scope=? AND state IN ('requested','accepted')", (row['scope'],)).fetchall()
                db.execute("UPDATE commands SET state='failed',result='asset retired by supervisory package' WHERE scope=? AND state IN ('requested','accepted')", (row['scope'],))
                for command in commands:
                    self.audit(db, actor, 'command-failed', row['scope'],
                               {'request_id': command['id'], 'reason': 'asset retired by supervisory package'})
                self.audit(db, actor, 'asset-retired', row['scope'], {'package': package['sha256']})
            for asset in package['equipment']:
                scope = self.scope(asset['city'], asset['environment'], asset['asset_id'])
                old = db.execute('SELECT body,configuration_status FROM assets WHERE scope=?', (scope,)).fetchone()
                if old and json.loads(old['body'])['component_type_id'] != asset['component_type_id']:
                    raise ValueError('Component type substitution requires explicit replacement')
                db.execute("INSERT INTO assets(scope,city,environment,asset_id,package,body,configuration_status) VALUES(?,?,?,?,?,?,'active') ON CONFLICT(scope) DO UPDATE SET package=excluded.package,body=excluded.body,configuration_status='active'", (scope, asset['city'], asset['environment'], asset['asset_id'], package['sha256'], json.dumps(asset)))
                if old and old['configuration_status'] == 'retired':
                    self.audit(db, actor, 'asset-reactivated', scope, {'package': package['sha256']})
            db.execute('INSERT INTO packages VALUES(?,?,?,?,?,?) ON CONFLICT(hash) DO UPDATE SET actor=excluded.actor,created=excluded.created',
                       (package['sha256'], package['city'], package['environment'], json.dumps(package), actor, time.time()))
            self.audit(db, actor, 'package-applied', package['city'], {
                'sha256': package['sha256'], 'previous': expected,
                'review_sha256': review['sha256'] if review else None})
            return {'created': True, 'sha256': package['sha256'], 'equipment': len(package['equipment']),
                    'review_sha256': review['sha256'] if review else None}

    def asset(self, db, scope):
        row = db.execute('SELECT body,state,configuration_status FROM assets WHERE scope=?', (scope,)).fetchone()
        if not row:
            raise ValueError('Unknown asset in this city/environment')
        return dict(json.loads(row['body']), lifecycle_state=row['state'],
                    configuration_status=row['configuration_status'])

    def ingest(self, message, principal, now=None):
        with self._telemetry_lock, self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            now = time.time() if now is None else now
            return self._ingest(db, message, principal, now, {})

    @staticmethod
    def validate_batch(messages):
        if not isinstance(messages, list) or not 1 <= len(messages) <= 128:
            raise ValueError('Telemetry batch must contain 1 to 128 readings')
        if any(not isinstance(message, dict) for message in messages):
            raise ValueError('Each telemetry reading must be an object')

    def ingest_batch(self, messages, principal, now=None):
        """Ordered, atomic readings; retries retain individual sequence identity.

        The HTTP boundary authorizes every city/environment before entry. Source
        bindings, timestamps and alarms are checked here for every reading. A bad
        member rolls back readings, alarms, audit and delivery events together.
        The asset cache exists only within this write transaction.
        """
        self.validate_batch(messages)
        with self._telemetry_lock, self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            now = time.time() if now is None else now
            assets = {}
            return {'results': [self._ingest(db, message, principal, now, assets)
                                for message in messages]}

    def _ingest(self, db, message, principal, now, assets):
        scope = self.scope(message['city'], message['environment'], message['asset_id'])
        if scope not in assets:
            assets[scope] = self.asset(db, scope)
        a = assets[scope]
        if a['configuration_status'] != 'active':
            raise ValueError('Telemetry rejected for retired asset configuration')
        if principal != a['source_id'] or message['source_id'] != principal:
            raise PermissionError('Telemetry source is not bound to asset')
        if a['environment'] == 'physical' and a['binding_status'] != 'commissioned':
            raise ValueError('Physical telemetry requires a commissioned source binding')
        m = a['measurements'].get(message['measurement'])
        if not m or message['unit'] != m['unit']:
            raise ValueError('Unknown measurement or wrong unit')
        seq = message['sequence']
        if type(seq) is not int or seq < 0 or seq > 2**63 - 1:
            raise ValueError('Sequence must be a nonnegative 64-bit integer')
        quality = message['quality']
        if quality not in ('valid', 'stale', 'invalid', 'disconnected'):
            raise ValueError('Invalid quality')
        source_time = timestamp(message['source_timestamp'])
        if source_time > now + 5:
            raise ValueError('Future timestamp')
        value = message.get('value')
        if value is not None:
            finite(value, -1e12, 1e12)
            value = value * m.get('scale', 1) + m.get('offset', 0)
            if not m['min'] <= value <= m['max']:
                quality = 'invalid'
        elif quality == 'valid':
            raise ValueError('Valid measurements require a value')
        if quality == 'valid' and now - source_time > m['stale_seconds']:
            quality = 'stale'
        fingerprint = digest(message)
        old = db.execute('SELECT * FROM readings WHERE scope=? AND measurement=? AND source=? ORDER BY id DESC LIMIT 1', (scope, message['measurement'], principal)).fetchone()
        if old and seq <= old['sequence']:
            repeated = db.execute('SELECT fingerprint FROM readings WHERE scope=? AND measurement=? AND source=? AND sequence=?', (scope, message['measurement'], principal, seq)).fetchone()
            if repeated and repeated['fingerprint'] == fingerprint:
                return {'duplicate': True}
            raise ValueError('Replayed or changed sequence')
        if old and source_time < old['source_time']:
            raise ValueError('Out-of-order source timestamp')
        db.execute('INSERT INTO readings(scope,measurement,source,sequence,source_time,received,value,quality,unit,fingerprint) VALUES(?,?,?,?,?,?,?,?,?,?)', (scope, message['measurement'], principal, seq, source_time, now, value, quality, m['unit'], fingerprint))
        for rule in a['alarms']:
            if rule['measurement'] == message['measurement']:
                self._alarm(db, a, scope, rule, value, quality, source_time, now, old)
        return {'duplicate': False, 'quality': quality}

    def _alarm(self, db, a, scope, rule, value, quality, source_time, now, previous):
        key = scope + '|' + rule['id']
        db.execute('INSERT OR IGNORE INTO alarms(key,scope,rule) VALUES(?,?,?)', (key, scope, rule['id']))
        alarm = dict(db.execute('SELECT * FROM alarms WHERE key=?', (key,)).fetchone())
        if quality != 'valid':
            db.execute('UPDATE alarms SET pending=NULL WHERE key=?', (key,))
            return  # Missing data neither clears a fault nor establishes persistence.
        if value >= rule['high']:
            gap = previous and source_time - previous['source_time'] > a['measurements'][rule['measurement']]['stale_seconds']
            pending = source_time if alarm['pending'] is None or gap else alarm['pending']
            db.execute('UPDATE alarms SET pending=? WHERE key=?', (pending, key))
            if source_time - pending >= rule['delay_seconds'] and (not alarm['active'] or now - alarm['last_event'] >= rule['repeat_seconds']):
                new_case = not alarm['active'] and alarm['erp_status'] in ('Closed', 'Resolved')
                incident = uuid.uuid4().hex if new_case else alarm['incident'] or uuid.uuid4().hex
                occurrence = 1 if new_case else alarm['occurrences'] + 1
                if new_case:
                    db.execute('UPDATE alarms SET case_id=NULL,erp_status=NULL WHERE key=?', (key,))
                # A repeat keeps its incident, but starts a fresh acknowledgement.
                db.execute("""UPDATE alarms SET active=1,incident=?,last_event=?,occurrences=?,
                    acknowledged_by=NULL,acknowledged_at=NULL,acknowledged_occurrence=NULL
                    WHERE key=?""", (incident, now, occurrence, key))
                self.audit(db, a['source_id'], 'alarm-active', scope, {'rule': rule['id'], 'incident': incident, 'occurrence': occurrence})
                if rule.get('maintenance'):
                    self._enqueue(db, a, rule, incident, occurrence, 'active', now)
        elif value <= rule['clear_below']:
            db.execute('UPDATE alarms SET pending=NULL,active=0 WHERE key=?', (key,))
            if alarm['active']:
                self.audit(db, a['source_id'], 'alarm-cleared', scope, {'incident': alarm['incident']})
                # A display-only alarm must not create an ERP case merely by clearing.
                # Preserve the clear event when a previously enabled rule already queued a case.
                if rule.get('maintenance') or alarm['case_id'] or db.execute(
                        'SELECT 1 FROM outbox WHERE incident=? LIMIT 1', (alarm['incident'],)).fetchone():
                    self._enqueue(db, a, rule, alarm['incident'], alarm['occurrences'], 'cleared', now)
        # Deadband does not build an activation delay, but preserves an active alarm.
        elif not alarm['active']:
            db.execute('UPDATE alarms SET pending=NULL WHERE key=?', (key,))

    def _enqueue(self, db, a, rule, incident, occurrence, condition, now):
        eid = digest([incident, occurrence, condition])
        body = dict(event_id=eid, incident_id=incident, city=a['city'], environment=a['environment'],
            company=a['company_id'], project=a['erp_project'], asset_id=a['asset_id'],
            erp_asset_id=a['erp_asset_id'], rule=rule['id'], response=rule['response'], priority=rule.get('priority', 'medium'),
            engineering_revision=a['engineering_revision'], occurrence=occurrence, condition=condition,
            observed_at=now, evidence=f'/docs/lifecycle/?city={a["city"]}&asset={a["asset_id"]}&environment={a["environment"]}')
        if a.get('physical_serial_id'):
            body['physical_serial_id']=a['physical_serial_id']
        db.execute('INSERT OR IGNORE INTO outbox(id,incident,body,city,environment,asset_id) VALUES(?,?,?,?,?,?)',
                   (eid, incident, json.dumps(body), a['city'], a['environment'], a['asset_id']))

    @staticmethod
    def _filter(city, environment, alias=''):
        clauses, values = [], []
        for column, value in [('city', city), ('environment', environment)]:
            if value is not None:
                clauses.append(f'{alias}{column}=?')
                values.append(identifier(value))
        return ' AND '.join(clauses) or '1=1', values

    @staticmethod
    def _page_args(limit, before):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Page limit must be an integer from 1 to 100')
        if before is not None and (type(before) is not int or not 1 <= before <= 2**63 - 1):
            raise ValueError('Page cursor must be a positive 64-bit integer')

    @staticmethod
    def _readings(db, where, values):
        # One indexed latest-row lookup per configured measurement, in one SQL
        # statement. Old historian rows are not loaded or ranked for every poll.
        return {(r['scope'], r['measurement']): dict(r) for r in db.execute(f"""
            SELECT r.* FROM assets a JOIN json_each(a.body, '$.measurements') m
            JOIN readings r ON r.id=(SELECT id FROM readings
                WHERE scope=a.scope AND measurement=m.key ORDER BY id DESC LIMIT 1)
            WHERE {where}""", values).fetchall()}

    @staticmethod
    def _asset_view(row, readings, now):
        asset = dict(json.loads(row['body']), lifecycle_state=row['state'],
                     configuration_status=row['configuration_status'], readings={}, alarms=[])
        for name, measurement in asset['measurements'].items():
            latest = readings.get((row['scope'], name))
            reading = dict(latest) if latest else dict(value=None, quality='disconnected',
                source_time=None, received=None, unit=measurement['unit'])
            stale = measurement['stale_seconds']
            if latest and now - min(latest['source_time'], latest['received']) > stale:
                reading['quality'] = 'disconnected' if now - latest['received'] > stale * 3 else 'stale'
            if row['configuration_status'] != 'active':
                reading['quality'] = 'disconnected'
            asset['readings'][name] = reading
        return asset

    def device(self, city, environment, asset_id, now=None):
        """Current active device measurements and alarms; no city/history export."""
        scope = self.scope(city, environment, asset_id)
        with self._view_lock, self.connect() as db:
            db.execute('BEGIN')
            now = time.time() if now is None else now
            row = db.execute("SELECT * FROM assets WHERE scope=? AND configuration_status='active'", (scope,)).fetchone()
            if row is None:
                raise ValueError('Unknown active device in this city/environment')
            asset = self._asset_view(row, self._readings(db, 'a.scope=?', [scope]), now)
            asset['alarms'] = [dict(r) for r in db.execute('SELECT * FROM alarms WHERE scope=?', (scope,))]
            return asset

    def site_devices(self, city, environment, site_id, now=None):
        """One current transaction for a site's active devices, preserving tag IDs."""
        values = [identifier(city), identifier(environment), identifier(site_id)]
        where = "a.city=? AND a.environment=? AND json_extract(a.body,'$.site_id')=? AND a.configuration_status='active'"
        with self._view_lock, self.connect() as db:
            db.execute('BEGIN')
            now = time.time() if now is None else now
            rows = db.execute(f'SELECT a.* FROM assets a WHERE {where} ORDER BY a.scope', values).fetchall()
            if not rows: raise ValueError('Unknown active site in this city/environment')
            readings = self._readings(db, where, values)
            assets = {r['scope']: self._asset_view(r, readings, now) for r in rows}
            for row in db.execute(f'SELECT t.* FROM alarms t JOIN assets a ON a.scope=t.scope WHERE {where}', values):
                assets[row['scope']]['alarms'].append(dict(row))
            return list(assets.values())

    def _outbox_page(self, db, city, environment, asset_id=None, state=None, limit=100, before=None):
        self._page_args(limit, before)
        where, values = self._filter(city, environment)
        if asset_id is not None:
            where += ' AND asset_id=?'; values.append(identifier(asset_id))
        if state is not None:
            if state not in ('pending', 'delivered'):
                raise ValueError('Unknown outbox state')
            where += ' AND state=?'; values.append(state)
        counts = db.execute(f"SELECT count(*) AS total, coalesce(sum(state='pending'),0) AS pending FROM outbox WHERE {where}", values).fetchone()
        page_where = where + (' AND rowid<?' if before is not None else '')
        rows = [dict(r) for r in db.execute(f"""SELECT rowid AS cursor,id,incident,city,environment,asset_id,
            state,attempts,next_try,error,response FROM outbox WHERE {page_where}
            ORDER BY rowid DESC LIMIT ?""", [*values, *([before] if before is not None else []), limit + 1])]
        return dict(items=rows[:limit], total=counts['total'], pending=counts['pending'],
                    next_before=rows[limit - 1]['cursor'] if len(rows) > limit else None)

    def outbox_page(self, city, environment, **options):
        with self.connect() as db:
            db.execute('BEGIN')
            return self._outbox_page(db, city, environment, **options)

    def evidence_page(self, city, environment, asset_id, limit=20, before=None):
        self._page_args(limit, before)
        scope = self.scope(city, environment, asset_id)
        with self.connect() as db:
            db.execute('BEGIN')
            self.asset(db, scope)
            total = db.execute('SELECT count(*) FROM evidence WHERE scope=?', (scope,)).fetchone()[0]
            rows = [dict(r) for r in db.execute('SELECT rowid AS cursor,* FROM evidence WHERE scope=?' +
                (' AND rowid<?' if before is not None else '') + ' ORDER BY rowid DESC LIMIT ?',
                [scope, *([before] if before is not None else []), limit + 1])]
            return dict(items=rows[:limit], total=total,
                        next_before=rows[limit - 1]['cursor'] if len(rows) > limit else None)

    def snapshot(self, city=None, environment=None, now=None):
        where, values = self._filter(city, environment, 'a.')
        with self._view_lock, self.connect() as db:
            db.execute('BEGIN')
            now = time.time() if now is None else now
            rows = db.execute(f'SELECT a.* FROM assets a WHERE {where} ORDER BY scope', values).fetchall()
            readings = self._readings(db, where, values)
            assets = {row['scope']: self._asset_view(row, readings, now) for row in rows}
            for asset in assets.values():
                asset.update(installations=[], evidence=[], commands_audit=[],
                             evidence_page=dict(total=0, next_before=None))
            for table, field, order in [('alarms', 'alarms', 't.key'), ('installations', 'installations', 't.installed')]:
                for row in db.execute(f'SELECT t.* FROM {table} t JOIN assets a ON a.scope=t.scope WHERE {where} ORDER BY {order}', values):
                    assets[row['scope']][field].append(dict(row))
            for table, field in [('evidence', 'evidence'), ('commands', 'commands_audit')]:
                for row in db.execute(f"""SELECT * FROM (SELECT t.rowid AS cursor,t.*,
                    row_number() OVER (PARTITION BY t.scope ORDER BY t.rowid DESC) AS rank,
                    count(*) OVER (PARTITION BY t.scope) AS total
                    FROM {table} t JOIN assets a ON a.scope=t.scope WHERE {where}) WHERE rank<=20
                    ORDER BY scope,cursor DESC""", values):
                    record = dict(row); record.pop('rank'); total = record.pop('total')
                    asset = assets[row['scope']]; asset[field].append(record)
                    if table == 'evidence':
                        asset['evidence_page'] = dict(total=total,
                            next_before=record['cursor'] if total > len(asset[field]) else None)
            queue = self._outbox_page(db, city, environment)
            current = db.execute("SELECT json_extract(body,'$.historian') AS historian FROM packages WHERE city=? AND environment=? ORDER BY created DESC LIMIT 1", (city, environment)).fetchone()
            historian = json.loads(current['historian']) if current else None
            return dict(schema='osr-lifecycle-twin/1', observed_at=now, assets=list(assets.values()),
                        outbox=queue['items'], outbox_page={k:v for k,v in queue.items() if k!='items'}, historian=historian,
                        authority='OSR evidence references; ERP closure and alarm clearance do not grant railway release')

    @staticmethod
    def _executive_context(db, city, environment):
        """Capture the exact supervisory facts considered by an executive proposal."""
        scope = (identifier(city), identifier(environment))
        assets = [dict(row) for row in db.execute("""SELECT scope,asset_id,package,state,configuration_status
            FROM assets WHERE city=? AND environment=? ORDER BY scope""", scope)]
        if not assets:
            raise ValueError('Executive proposal requires an accepted supervisory baseline')
        bindings = set()
        for row in db.execute("SELECT body FROM assets WHERE city=? AND environment=?", scope):
            asset = json.loads(row['body'])
            bindings.add((asset.get('company_id', ''), asset.get('erp_project', '')))
        erp_binding = ({'company': next(iter(bindings))[0], 'project': next(iter(bindings))[1]}
                       if len(bindings) == 1 else {'company': '', 'project': ''})
        readings = [dict(row) for row in db.execute("""SELECT r.scope,r.measurement,r.source,r.sequence,
            r.source_time,r.received,r.value,r.quality,r.unit FROM readings r JOIN assets a ON a.scope=r.scope
            WHERE a.city=? AND a.environment=? AND r.id=(SELECT max(x.id) FROM readings x
                WHERE x.scope=r.scope AND x.measurement=r.measurement AND x.source=r.source)
            ORDER BY r.scope,r.measurement,r.source""", scope)]
        alarms = [dict(row) for row in db.execute("""SELECT t.key,t.scope,t.rule,t.active,t.incident,
            t.last_event,t.occurrences,t.case_id,t.erp_status,t.acknowledged_by,t.acknowledged_at
            FROM alarms t JOIN assets a ON a.scope=t.scope
            WHERE a.city=? AND a.environment=? ORDER BY t.key""", scope)]
        commands = [dict(row) for row in db.execute("""SELECT t.id,t.scope,t.state,t.expires,t.actor
            FROM commands t JOIN assets a ON a.scope=t.scope
            WHERE a.city=? AND a.environment=? AND t.state IN ('requested','accepted') ORDER BY t.id""", scope)]
        outbox = [dict(row) for row in db.execute("""SELECT id,incident,asset_id,state,attempts,next_try,error
            FROM outbox WHERE city=? AND environment=? AND state='pending' ORDER BY rowid""", scope)]
        return {'schema': 'osr-executive-operational-context/1', 'city': city,
                'environment': environment, 'assets': assets, 'latest_readings': readings,
                'alarms': alarms, 'pending_commands': commands, 'pending_erp_events': outbox,
                'erp_binding': erp_binding}

    @staticmethod
    def _executive_record(db, row, include_context=False):
        proposal = json.loads(row['body'])
        ballots = []
        for ballot in db.execute('SELECT subject,body,body_sha256,created FROM executive_ballots WHERE proposal_id=? ORDER BY created,id', (row['id'],)):
            item = json.loads(ballot['body'])
            item.update(subject=ballot['subject'], sha256=ballot['body_sha256'], received_at=ballot['created'])
            ballots.append(item)
        result = dict(proposal, created_by=row['actor'], received_at=row['created'], state=row['state'],
                      operational_context_sha256=row['context_sha256'], ballots=ballots,
                      decision=json.loads(row['decision']) if row['decision'] else None,
                      decision_sha256=row['decision_sha256'],
                      attestation=json.loads(row['attestation']) if row['attestation'] else None,
                      finalized_at=row['finalized'])
        if include_context:
            result['operational_context'] = json.loads(row['context'])
        action = db.execute('SELECT id,state,body,created,attempts,next_try,error,response FROM executive_actions WHERE proposal_id=?', (row['id'],)).fetchone()
        if action:
            result['erp_action'] = {'id': action['id'], 'state': action['state'],
                'body': json.loads(action['body']), 'created_at': action['created'],
                'attempts': action['attempts'], 'next_try': action['next_try'],
                'error': action['error'],
                'response': json.loads(action['response']) if action['response'] else None}
        return result

    def create_executive_proposal(self, message, actor, now=None):
        now = time.time() if now is None else now
        proposal = validate_proposal(message, now)
        body = canonical(proposal)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM executive_proposals WHERE id=?', (proposal['id'],)).fetchone()
            if old:
                if old['body'] != body or old['actor'] != actor:
                    raise ValueError('Executive proposal identity is immutable')
                result = self._executive_record(db, old, include_context=True)
                result['created'] = False
                return result
            context = self._executive_context(db, proposal['city'], proposal['environment'])
            if proposal['requested_authority'] == 'delegated-erp-draft':
                binding = context['erp_binding']
                if not binding['project'] or proposal['parameters'].get('project') != binding['project']:
                    raise ValueError('Delegated draft must target the accepted supervisory ERP project')
            context_body = canonical(context)
            context_sha = sha256(context)
            db.execute('''INSERT INTO executive_proposals
                (id,city,environment,body,context,context_sha256,actor,created,expires)
                VALUES(?,?,?,?,?,?,?,?,?)''', (proposal['id'], proposal['city'], proposal['environment'],
                body, context_body, context_sha, actor, now, timestamp(proposal['expires_at'])))
            scope = proposal['city'] + '|' + proposal['environment'] + '|executive:' + proposal['id']
            self.audit(db, actor, 'executive-proposal-created', scope,
                       {'action_type': proposal['action_type'], 'context_sha256': context_sha,
                        'requested_authority': proposal['requested_authority']})
            row = db.execute('SELECT * FROM executive_proposals WHERE id=?', (proposal['id'],)).fetchone()
            result = self._executive_record(db, row, include_context=True)
            result['created'] = True
            return result

    def add_executive_ballot(self, proposal_id, message, principal, now=None):
        now = time.time() if now is None else now
        proposal_id = identifier(proposal_id)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            proposal = db.execute('SELECT * FROM executive_proposals WHERE id=?', (proposal_id,)).fetchone()
            if proposal is None:
                raise ValueError('Unknown executive proposal')
            if proposal['state'] != 'collecting':
                raise ValueError('Executive proposal is sealed')
            if proposal['expires'] <= now:
                raise ValueError('Executive proposal expired')
            ballot = validate_ballot(message, principal, proposal['context_sha256'])
            body = canonical(ballot); body_sha = sha256(ballot)
            old = db.execute('SELECT * FROM executive_ballots WHERE proposal_id=? AND subject=?',
                             (proposal_id, principal['subject'])).fetchone()
            if old:
                if old['body'] != body:
                    raise ValueError('A model identity cannot revise its ballot')
                return {'id': old['id'], 'sha256': old['body_sha256'], 'created': False}
            if db.execute("SELECT 1 FROM executive_ballots WHERE proposal_id=? AND json_extract(body,'$.model_id')=?",
                          (proposal_id, ballot['model_id'])).fetchone():
                raise ValueError('A model identity can cast only one ballot per proposal')
            if db.execute('SELECT 1 FROM executive_ballots WHERE id=?', (ballot['id'],)).fetchone():
                raise ValueError('Ballot identity already used')
            db.execute('INSERT INTO executive_ballots VALUES(?,?,?,?,?,?)',
                       (ballot['id'], proposal_id, principal['subject'], body, body_sha, now))
            scope = proposal['city'] + '|' + proposal['environment'] + '|executive:' + proposal_id
            self.audit(db, principal['subject'], 'executive-ballot-' + ballot['verdict'], scope,
                       {'id': ballot['id'], 'model_id': ballot['model_id'],
                        'perspective': ballot['perspective'], 'sha256': body_sha})
            return {'id': ballot['id'], 'sha256': body_sha, 'created': True}

    def finalize_executive_proposal(self, proposal_id, actor, council, now=None):
        now = time.time() if now is None else now
        proposal_id = identifier(proposal_id)
        policy = validate_policy(council)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM executive_proposals WHERE id=?', (proposal_id,)).fetchone()
            if row is None:
                raise ValueError('Unknown executive proposal')
            if row['state'] == 'sealed':
                return self._executive_record(db, row, include_context=True)
            proposal = json.loads(row['body'])
            ballot_rows = db.execute('SELECT body,body_sha256 FROM executive_ballots WHERE proposal_id=? ORDER BY id',
                                     (proposal_id,)).fetchall()
            ballots = [json.loads(ballot['body']) for ballot in ballot_rows]
            result = decide(proposal, ballots, policy, now)
            decision = {'schema': 'osr-executive-decision/1', 'proposal_id': proposal_id,
                        'proposal_sha256': sha256(proposal), 'operational_context_sha256': row['context_sha256'],
                        'ballot_sha256s': sorted(ballot['body_sha256'] for ballot in ballot_rows),
                        'result': result}
            scope = row['city'] + '|' + row['environment'] + '|executive:' + proposal_id
            if result['outcome'] == 'insufficient-verification':
                self.audit(db, actor, 'executive-finalize-deferred', scope,
                           {'outcome': result['outcome'], 'reasons': result['reasons']})
                return dict(self._executive_record(db, row, include_context=True), pending_decision=decision)
            decision['finalized_at'] = now
            decision_sha, signature = attest(decision, council.get('attestation_key'),
                                              council.get('attestation_key_id'))
            db.execute("""UPDATE executive_proposals SET state='sealed',decision=?,decision_sha256=?,
                attestation=?,finalized=? WHERE id=?""", (canonical(decision), decision_sha,
                canonical(signature), now, proposal_id))
            if result['outcome'] == 'delegated-erp-draft-authorized':
                packet = {'schema': 'osr-erp-executive-draft/1', 'id': 'executive-' + proposal_id,
                          'city': row['city'], 'environment': row['environment'],
                          'action_type': proposal['action_type'], 'parameters': proposal['parameters'],
                          'proposal': proposal, 'decision': decision,
                          'decision_sha256': decision_sha, 'attestation': signature,
                          'authority': 'Create or update a draft only; submission and all railway authority remain external.'}
                db.execute('INSERT INTO executive_actions(id,proposal_id,city,environment,body,created) VALUES(?,?,?,?,?,?)',
                           (packet['id'], proposal_id, row['city'], row['environment'], canonical(packet), now))
            self.audit(db, actor, 'executive-decision-' + result['outcome'], scope,
                       {'decision_sha256': decision_sha, 'attestation_key_id': signature['key_id']})
            sealed = db.execute('SELECT * FROM executive_proposals WHERE id=?', (proposal_id,)).fetchone()
            return self._executive_record(db, sealed, include_context=True)

    def executive_decision(self, proposal_id):
        with self.connect() as db:
            row = db.execute('SELECT * FROM executive_proposals WHERE id=?', (identifier(proposal_id),)).fetchone()
            if row is None:
                raise ValueError('Unknown executive proposal')
            return self._executive_record(db, row, include_context=True)

    def executive_page(self, city, environment, limit=20, before=None):
        self._page_args(limit, before)
        city, environment = identifier(city), identifier(environment)
        with self.connect() as db:
            rows = db.execute('SELECT rowid AS cursor,* FROM executive_proposals WHERE city=? AND environment=?' +
                (' AND rowid<?' if before is not None else '') + ' ORDER BY rowid DESC LIMIT ?',
                [city, environment, *([before] if before is not None else []), limit + 1]).fetchall()
            items = [dict(self._executive_record(db, row), cursor=row['cursor']) for row in rows[:limit]]
            total = db.execute('SELECT count(*) FROM executive_proposals WHERE city=? AND environment=?',
                               (city, environment)).fetchone()[0]
            return {'items': items, 'total': total,
                    'next_before': rows[limit - 1]['cursor'] if len(rows) > limit else None}

    def acknowledge(self, city, environment, asset, rule, occurrence, actor, now=None):
        scope = self.scope(city, environment, asset)
        if type(occurrence) is not int or occurrence < 1:
            raise ValueError('Alarm occurrence must be a positive integer')
        now = time.time() if now is None else now
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            alarm = db.execute('SELECT * FROM alarms WHERE key=?', (scope + '|' + identifier(rule),)).fetchone()
            if not alarm:
                raise ValueError('Unknown alarm')
            if occurrence != alarm['occurrences']:
                raise ValueError('Alarm occurrence changed; refresh before acknowledging')
            if alarm['acknowledged_by'] is not None:
                return {'acknowledged': True, 'created': False, 'actor': alarm['acknowledged_by'],
                        'occurrence': alarm['acknowledged_occurrence'],
                        'acknowledged_at': alarm['acknowledged_at']}
            db.execute('UPDATE alarms SET acknowledged_by=?,acknowledged_at=?,acknowledged_occurrence=? WHERE key=?',
                       (actor, now, occurrence, alarm['key']))
            self.audit(db, actor, 'alarm-acknowledged', scope, {'rule': rule, 'occurrence': occurrence})
        return {'acknowledged': True, 'created': True, 'actor': actor,
                'occurrence': occurrence, 'acknowledged_at': now}

    def command(self, message, actor, allowed, now=None):
        now = time.time() if now is None else now
        cid = identifier(message['request_id'])
        scope = self.scope(message['city'], message['environment'], message['asset_id'])
        fingerprint = digest([message, actor])
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM commands WHERE id=?', (cid,)).fetchone()
            if old:
                if old['fingerprint'] != fingerprint:
                    raise ValueError('Command identity reused with changed request')
                return dict(old)
            state, reason, expires = 'requested', '', now
            try:
                a = self.asset(db, scope)
                rule = a['commands'].get(message['command'])
                if not allowed:
                    raise PermissionError('Operator command permission required')
                if a['configuration_status'] != 'active':
                    raise ValueError('Command not enabled for retired asset configuration')
                if not rule or a['environment'] != 'simulation':
                    raise ValueError('Command not enabled for this commissioned controller')
                created, expires = timestamp(message['created_at']), timestamp(message['expires_at'])
                if created > now + 5 or expires <= now or expires - created > rule['max_ttl_seconds'] or expires <= created:
                    raise ValueError('Command expired or invalid lifetime')
                if set(message['parameters']) != {rule['parameter']}:
                    raise ValueError('Unexpected command parameters')
                finite(message['parameters'][rule['parameter']], rule['min'], rule['max'])
                if message.get('required_conditions') != rule['required_conditions']:
                    raise ValueError('Required operating conditions missing')
            except (ValueError, PermissionError) as exc:
                state, reason = 'rejected', str(exc)
            db.execute('INSERT INTO commands VALUES(?,?,?,?,?,?,?,?)', (cid, scope, json.dumps(message), fingerprint, actor, state, expires, reason))
            self.audit(db, actor, 'command-' + state, scope, {'request_id': cid, 'reason': reason})
            return {'request_id': cid, 'state': state, 'reason': reason}

    def controller_commands(self, principal, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            result = []
            for row in db.execute("SELECT * FROM commands WHERE state IN ('requested','accepted')").fetchall():
                a = self.asset(db, row['scope'])
                if a['configuration_status'] != 'active':
                    db.execute("UPDATE commands SET state='failed',result='asset retired by supervisory package' WHERE id=?", (row['id'],))
                    self.audit(db, principal, 'command-failed', row['scope'], {'request_id': row['id'], 'reason': 'asset retired'})
                    continue
                if a['source_id'] != principal:
                    continue
                if row['expires'] <= now:
                    db.execute("UPDATE commands SET state='failed',result='expired before completion' WHERE id=?", (row['id'],))
                    self.audit(db, principal, 'command-failed', row['scope'], {'request_id': row['id'], 'reason': 'expired'})
                else:
                    result.append(json.loads(row['body']))
            return result

    def controller_result(self, cid, principal, state, result, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM commands WHERE id=?', (identifier(cid),)).fetchone()
            if not row or self.asset(db, row['scope'])['source_id'] != principal:
                raise PermissionError('Controller does not own command')
            # Lost replies may cause the same owned controller result to be retried.
            if row['state'] == state and row['result'] == str(result)[:2000] and (state in ('completed', 'failed', 'rejected') or row['expires'] > now):
                return {'state': state}
            transitions = {'requested': ('accepted', 'rejected'), 'accepted': ('completed', 'failed')}
            if state not in transitions.get(row['state'], ()):
                raise ValueError('Invalid controller command transition')
            if row['expires'] <= now:
                state, result = 'failed', 'expired before controller result'
            db.execute('UPDATE commands SET state=?,result=? WHERE id=?', (state, str(result)[:2000], cid))
            self.audit(db, principal, 'command-' + state, row['scope'], {'request_id': cid, 'result': result})
            return {'state': state}

    def evidence(self, message, actor, role):
        scope = self.scope(message['city'], message['environment'], message['asset_id'])
        eid = identifier(message['id'])
        kinds = {'design-review': 'engineer', 'execution-release': 'reviewer', 'installation': 'engineer',
                 'commissioning-test': 'inspector', 'commissioning-release': 'reviewer', 'maintenance': 'maintainer',
                 'renewal': 'reviewer', 'analysis': 'engineer', 'change-proposal': 'engineer'}
        kind = message['kind']
        if kinds.get(kind) != role:
            raise PermissionError('Evidence authority required')
        refs = message.get('references')
        if not isinstance(refs, list) or not 1 <= len(refs) <= 50 or any(
                not isinstance(ref, str) or not ref.strip() or len(ref) > 2048 for ref in refs):
            raise ValueError('Provide 1 to 50 non-empty versioned evidence references')
        if not message.get('engineering_revision'):
            raise ValueError('Versioned source evidence required')
        if kind == 'commissioning-test' and message.get('result') not in {'pass', 'fail'}:
            raise ValueError('Commissioning test result must be pass or fail')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            a = self.asset(db, scope)
            if message['engineering_revision'] != a['engineering_revision']:
                raise ValueError('Evidence targets a different engineering revision')
            old = db.execute('SELECT body,actor FROM evidence WHERE id=?', (eid,)).fetchone()
            if old:
                if old['body'] != json.dumps(message, sort_keys=True) or old['actor'] != actor:
                    raise ValueError('Evidence is immutable')
                return {'id': eid, 'created': False}
            evidence = [dict(r) for r in db.execute('SELECT * FROM evidence WHERE scope=?', (scope,))]
            current = [r for r in evidence if json.loads(r['body'])['engineering_revision'] == a['engineering_revision']]
            if kind == 'execution-release' and not any(r['kind'] == 'design-review' for r in current):
                raise ValueError('Reviewed design required before execution')
            if kind == 'maintenance' and a['lifecycle_state'] not in ('as-commissioned', 'as-maintained'):
                raise ValueError('Maintenance configuration requires a commissioned asset')
            if kind == 'installation':
                if not any(r['kind'] == 'execution-release' for r in current):
                    raise ValueError('Released execution package required')
                identifier(message['serial']); identifier(message.get('batch') or 'unbatched')
                prefix = a['city'] + '|' + a['environment'] + '|'
                duplicate = db.execute('SELECT scope FROM installations WHERE serial=? AND removed IS NULL AND substr(scope,1,?)=? AND scope!=?', (message['serial'], len(prefix), prefix, scope)).fetchone()
                if duplicate:
                    raise ValueError('Physical serial is already installed at another position')
                existing = db.execute('SELECT * FROM installations WHERE scope=? AND removed IS NULL', (scope,)).fetchone()
                if existing:
                    if message.get('replaces_serial') != existing['serial']:
                        raise ValueError('Explicit replacement serial required')
                    db.execute('UPDATE installations SET removed=? WHERE id=?', (time.time(), existing['id']))
                db.execute('INSERT INTO installations VALUES(?,?,?,?,?,?,?,NULL)', (eid, scope, message['serial'], message.get('batch', ''), a['engineering_revision'], eid, time.time()))
            if kind == 'commissioning-test' and not any(r['kind'] == 'installation' for r in current):
                raise ValueError('Recorded installation required before commissioning test')
            if kind == 'commissioning-release':
                latest_install = max((r['created'] for r in current if r['kind'] == 'installation'), default=0)
                tests = [r for r in current if r['created'] > latest_install and r['kind'] == 'commissioning-test' and json.loads(r['body']).get('result') == 'pass']
                if not tests or tests[-1]['actor'] == actor or message.get('test_id') != tests[-1]['id']:
                    raise ValueError('Independent release must reference a passing commissioning test')
                if a['environment'] == 'physical':
                    raise ValueError('Physical release must be imported from approved OSR assurance; local API cannot grant it')
            states = {'design-review': 'as-designed', 'execution-release': 'released-for-execution', 'installation': 'as-built', 'commissioning-release': 'as-commissioned', 'maintenance': 'as-maintained'}
            db.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?)', (eid, scope, kind, actor, json.dumps(message, sort_keys=True), time.time()))
            if kind in states:
                db.execute('UPDATE assets SET state=? WHERE scope=?', (states[kind], scope))
            self.audit(db, actor, 'evidence-' + kind, scope, {'id': eid})
        return {'id': eid, 'created': True}

    def affected(self, serial=None, batch=None):
        if not serial and not batch:
            raise ValueError('Serial or batch required')
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT * FROM installations WHERE (? IS NULL OR serial=?) AND (? IS NULL OR batch=?)', (serial, serial, batch, batch))]

    def prune(self, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            # Keep the latest reading even after retention: it must be shown as disconnected.
            for row in db.execute('SELECT scope,package FROM assets').fetchall():
                package = json.loads(db.execute('SELECT body FROM packages WHERE hash=?', (row['package'],)).fetchone()['body'])
                cutoff = now - package['historian']['retention_days'] * 86400
                db.execute('DELETE FROM readings WHERE scope=? AND received<? AND id NOT IN (SELECT MAX(id) FROM readings WHERE scope=? GROUP BY measurement,source)', (row['scope'], cutoff, row['scope']))

    def backup(self, destination):
        with self.connect() as db, closing(sqlite3.connect(str(destination))) as target:
            db.backup(target)
