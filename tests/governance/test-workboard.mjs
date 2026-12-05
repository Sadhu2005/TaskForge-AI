import { describe, it, afterEach } from 'node:test';
import { strict as assert } from 'node:assert';
import { mkdirSync, rmSync, writeFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import {
  cmdClaim,
  cmdClaimNext,
  cmdResolve,
  cmdTransition,
  cmdDesignateIntegrator,
  cmdRender,
  cmdCheck,
} from '../../scripts/governance/workboard.mjs';
import { pathMatchesGlob, globsOverlap } from '../../scripts/governance/workboard-lib.mjs';

let activeTempDir = null;

function makeItem(id, overrides = {}) {
  return {
    id,
    order: overrides.order ?? 1,
    title: overrides.title ?? `Test Item ${id}`,
    summary: 'Test summary',
    phase: 'setup',
    owner: null,
    priority: 'p0',
    risk_tier: 'low',
    authority: 'agent',
    approval: 'auto',
    status: 'todo',
    auto_start: false,
    depends_on: [],
    scope: { write_globs: ['backend/**'] },
    acceptance: ['Test acceptance'],
    next_action: 'Test action',
    ...overrides,
  };
}

function createFixture(items, integrator = null) {
  const dir = join(tmpdir(), `tf-wb-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`);
  mkdirSync(join(dir, 'governance'), { recursive: true });
  writeFileSync(
    join(dir, 'governance', 'work-items.json'),
    JSON.stringify({ project: 'TaskForge-Test', version: '1.0.0', items, integrator }, null, 2) + '\n'
  );
  activeTempDir = dir;
  return dir;
}

afterEach(() => {
  if (activeTempDir) {
    rmSync(activeTempDir, { recursive: true, force: true });
    activeTempDir = null;
  }
});

describe('workboard CLI and library', () => {
  it('claims, transitions, and resolves a valid item with evidence', () => {
    const root = createFixture([makeItem('WI-101')]);
    const claimed = cmdClaim('WI-101', 'agent-alpha', root);
    assert.strictEqual(claimed.status, 'claimed');
    assert.strictEqual(claimed.owner, 'agent-alpha');

    const transitioned = cmdTransition('WI-101', 'in_progress', root);
    assert.strictEqual(transitioned.status, 'in_progress');

    assert.throws(() => cmdResolve('WI-101', '', root), /Verification evidence required/);

    const resolved = cmdResolve('WI-101', 'pytest passed: 10/10', root);
    assert.strictEqual(resolved.status, 'done');
    assert.strictEqual(resolved.owner, null);
    assert.strictEqual(resolved.resolution_evidence, 'pytest passed: 10/10');
  });

  it('rejects claiming blocked, already-done, or write_glob-conflicting items', () => {
    const root = createFixture([
      makeItem('WI-201', { order: 1, scope: { write_globs: ['backend/**'] } }),
      makeItem('WI-202', { order: 2, depends_on: ['WI-201'], scope: { write_globs: ['testing/**'] } }),
      makeItem('WI-203', { order: 3, scope: { write_globs: ['backend/core/**'] } }),
      makeItem('WI-204', { order: 4, status: 'done', scope: { write_globs: ['docs/**'] } }),
    ]);

    assert.throws(() => cmdClaim('WI-202', 'agent-1', root), /blocked by dependencies/);
    assert.throws(() => cmdClaim('WI-204', 'agent-1', root), /cannot claim/);

    cmdClaim('WI-201', 'agent-1', root);
    assert.throws(() => cmdClaim('WI-203', 'agent-2', root), /write_globs conflict/);
  });

  it('enforces integrator requirement for manual approval and claims next safe auto_start item', () => {
    const root = createFixture([
      makeItem('WI-301', { order: 1, auto_start: true, risk_tier: 'high', approval: 'manual' }),
      makeItem('WI-302', { order: 2, auto_start: true, risk_tier: 'medium', approval: 'auto' }),
    ]);

    assert.throws(() => cmdClaim('WI-301', 'agent-1', root), /no integrator is designated/);
    const next = cmdClaimNext('agent-1', root);
    assert.strictEqual(next.id, 'WI-302');

    cmdDesignateIntegrator('lead-agent', root);
    cmdResolve('WI-302', 'verified', root);
    const manual = cmdClaim('WI-301', 'agent-1', root);
    assert.strictEqual(manual.id, 'WI-301');
  });

  it('renders clean multiline markdown without literal backslash-n and passes check', () => {
    const root = createFixture([makeItem('WI-401', { order: 1, auto_start: true })]);
    const { dashboardPath, markdown } = cmdRender(root);
    assert.ok(markdown.includes('\n'), 'Dashboard should contain real newlines');
    assert.ok(!markdown.includes('\\n'), 'Dashboard must not contain literal \\n');
    const diskText = readFileSync(dashboardPath, 'utf8');
    assert.strictEqual(diskText, markdown);

    const checkResult = cmdCheck(root);
    assert.strictEqual(checkResult.errors, 0);
  });

  it('matches Windows and POSIX paths accurately against globs', () => {
    assert.ok(pathMatchesGlob('backend\\core\\models.py', 'backend/**'));
    assert.ok(pathMatchesGlob('scripts/governance/workboard.mjs', 'scripts/governance/*.mjs'));
    assert.ok(!pathMatchesGlob('testing/unit/test_a.py', 'backend/**'));
    assert.deepStrictEqual(globsOverlap(['backend/**'], ['backend/core/**']), ['backend/**']);
    assert.deepStrictEqual(globsOverlap(['backend/**'], ['testing/**']), []);
  });
});
