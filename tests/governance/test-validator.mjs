import { describe, it, afterEach } from 'node:test';
import { strict as assert } from 'node:assert';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { validateGovernance } from '../../scripts/governance/validate-agent-governance.mjs';

let activeTempDir = null;

function makeItem(id, overrides = {}) {
  return {
    id,
    order: overrides.order ?? 1,
    title: overrides.title ?? `Item ${id}`,
    summary: 'Summary',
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
    acceptance: ['ok'],
    next_action: 'run',
    ...overrides,
  };
}

function createValidatorFixture(items) {
  const dir = join(tmpdir(), `tf-val-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`);
  mkdirSync(join(dir, 'governance'), { recursive: true });
  writeFileSync(
    join(dir, 'governance', 'work-items.json'),
    JSON.stringify({ project: 'TaskForge-Test', version: '1.0.0', items, integrator: null }, null, 2) + '\n'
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

describe('Governance validator (validate-agent-governance.mjs)', () => {
  it('passes valid work items including forward-ordered dependencies and valid branch name', () => {
    const root = createValidatorFixture([
      makeItem('WI-002', { order: 2, depends_on: ['WI-001'] }),
      makeItem('WI-001', { order: 1, depends_on: [] }),
    ]);

    const res = validateGovernance(root, { silent: true, branch: 'feature/backend-core-pipeline' });
    assert.strictEqual(res.errors.length, 0);
  });

  it('fails on duplicate IDs, invalid status, missing dependencies, and bad branch names', () => {
    const root = createValidatorFixture([
      makeItem('WI-001', { order: 1, status: 'bogus', depends_on: ['WI-999'] }),
      makeItem('WI-001', { order: 1 }),
    ]);

    const res = validateGovernance(root, { silent: true, branch: 'badbranch' });
    assert.ok(res.errors.some((e) => e.includes('Duplicate item id')));
    assert.ok(res.errors.some((e) => e.includes("invalid status 'bogus'")));
    assert.ok(res.errors.some((e) => e.includes('depends_on WI-999 does not exist')));
    assert.ok(res.errors.some((e) => e.includes("Branch 'badbranch'")));
  });

  it('detects files exceeding 600 lines and CRLF line endings in shell scripts', () => {
    const root = createValidatorFixture([makeItem('WI-001')]);
    mkdirSync(join(root, 'backend'), { recursive: true });
    mkdirSync(join(root, 'TEMPLATES'), { recursive: true });

    const oversized = Array.from({ length: 605 }, (_, i) => `x_${i} = ${i}`).join('\n') + '\n';
    writeFileSync(join(root, 'backend', 'huge.py'), oversized, 'utf8');
    writeFileSync(join(root, 'TEMPLATES', 'solve.sh.template'), '#!/bin/bash\r\necho hi\r\n', 'utf8');

    const res = validateGovernance(root, { silent: true, branch: 'main' });
    assert.ok(res.errors.some((e) => e.includes('File exceeds 600 lines')));
    assert.ok(res.errors.some((e) => e.includes('CRLF line endings detected')));
  });
});
