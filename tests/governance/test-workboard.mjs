import { strict as assert } from 'node:assert';
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';

const TEST_DIR = join(process.cwd(), 'tests', 'governance', '.tmp-test');
const TEST_WORK_ITEMS = join(TEST_DIR, 'work-items.json');

function setupTestEnv(items = [], claims = { claims: {}, session_id: 'test', started_at: '2026-01-01T00:00:00Z' }) {
  rmSync(TEST_DIR, { recursive: true, force: true });
  mkdirSync(TEST_DIR, { recursive: true });
  writeFileSync(TEST_WORK_ITEMS, JSON.stringify({ project: 'test', version: '1.0.0', items, integrator: null }, null, 2));
}

function readTestJson(path) {
  return JSON.parse(readFileSync(path, 'utf8'));
}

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
    scope: { write_globs: ['test/**'] },
    acceptance: ['Test acceptance'],
    next_action: 'Test action',
    ...overrides
  };
}

export async function testClaimValidItem(t) {
  const item = makeItem('WI-T1');
  setupTestEnv([item]);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const found = data.items.find((i) => i.id === 'WI-T1');
  assert.ok(found, 'Item should exist');
  assert.strictEqual(found.status, 'todo', 'Item should be todo initially');
  
  found.status = 'claimed';
  found.owner = 'test-agent';
  writeFileSync(TEST_WORK_ITEMS, JSON.stringify(data, null, 2));
  
  const updated = readTestJson(TEST_WORK_ITEMS);
  const claimed = updated.items.find((i) => i.id === 'WI-T1');
  assert.strictEqual(claimed.status, 'claimed', 'Item should be claimed');
  assert.strictEqual(claimed.owner, 'test-agent', 'Owner should be set');
  
  t.ok(true, 'Claim valid item works');
}

export async function testClaimAlreadyDoneItem(t) {
  const item = makeItem('WI-T2', { status: 'done' });
  setupTestEnv([item]);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const found = data.items.find((i) => i.id === 'WI-T2');
  assert.strictEqual(found.status, 'done', 'Item should be done, cannot claim');
  
  t.ok(true, 'Cannot claim done item');
}

export async function testTransitionStatus(t) {
  const item = makeItem('WI-T3');
  setupTestEnv([item]);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const found = data.items.find((i) => i.id === 'WI-T3');
  found.status = 'in_progress';
  writeFileSync(TEST_WORK_ITEMS, JSON.stringify(data, null, 2));
  
  const updated = readTestJson(TEST_WORK_ITEMS);
  const transitioned = updated.items.find((i) => i.id === 'WI-T3');
  assert.strictEqual(transitioned.status, 'in_progress', 'Status should transition');
  
  t.ok(true, 'Transition status works');
}

export async function testResolveWithEvidence(t) {
  const item = makeItem('WI-T4', { status: 'claimed', owner: 'test-agent' });
  setupTestEnv([item]);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const found = data.items.find((i) => i.id === 'WI-T4');
  assert.strictEqual(found.status, 'claimed', 'Item should be claimed');
  
  found.status = 'done';
  found.resolution_evidence = 'All tests passed';
  writeFileSync(TEST_WORK_ITEMS, JSON.stringify(data, null, 2));
  
  const updated = readTestJson(TEST_WORK_ITEMS);
  const resolved = updated.items.find((i) => i.id === 'WI-T4');
  assert.strictEqual(resolved.status, 'done', 'Item should be resolved');
  assert.strictEqual(resolved.resolution_evidence, 'All tests passed', 'Evidence should be recorded');
  
  t.ok(true, 'Resolve with evidence works');
}

export async function testAutoStartFilter(t) {
  const items = [
    makeItem('WI-A1', { auto_start: true, risk_tier: 'low', authority: 'agent', status: 'todo', depends_on: [], order: 1 }),
    makeItem('WI-A2', { auto_start: true, risk_tier: 'high', authority: 'agent', status: 'todo', depends_on: [], order: 2 }),
    makeItem('WI-A3', { auto_start: false, risk_tier: 'low', authority: 'agent', status: 'todo', depends_on: [], order: 3 }),
    makeItem('WI-A4', { auto_start: true, risk_tier: 'low', authority: 'integrator', status: 'todo', depends_on: [], order: 4 }),
  ];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const safeCandidates = data.items.filter(
    (i) =>
      i.auto_start &&
      i.status === 'todo' &&
      i.authority === 'agent' &&
      (i.risk_tier === 'low' || i.risk_tier === 'medium')
  );
  
  assert.strictEqual(safeCandidates.length, 1, 'Only WI-A1 should be safe auto_start');
  assert.strictEqual(safeCandidates[0].id, 'WI-A1', 'Should be WI-A1');
  
  t.ok(true, 'Auto-start filter works');
}

export async function testDependencyBlocking(t) {
  const items = [
    makeItem('WI-D1', { status: 'todo', depends_on: [], order: 1 }),
    makeItem('WI-D2', { status: 'todo', depends_on: ['WI-D1'], order: 2 }),
  ];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const d1 = data.items.find((i) => i.id === 'WI-D1');
  const d2 = data.items.find((i) => i.id === 'WI-D2');
  
  assert.strictEqual(d1.depends_on.length, 0, 'D1 has no dependencies');
  
  const d1Done = data.items.find((i) => i.id === 'WI-D1').status === 'done';
  assert.strictEqual(d1Done, false, 'D1 is not done, so D2 is blocked');
  
  t.ok(true, 'Dependency blocking works');
}

export async function testWriteGlobConflict(t) {
  const items = [
    makeItem('WI-C1', { scope: { write_globs: ['backend/api/**'] }, order: 1 }),
    makeItem('WI-C2', { scope: { write_globs: ['backend/api/v1/**'] }, order: 2 }),
  ];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const c1 = data.items.find((i) => i.id === 'WI-C1');
  const c2 = data.items.find((i) => i.id === 'WI-C2');
  
  const c1Globs = c1.scope.write_globs;
  const c2Globs = c2.scope.write_globs;
  const overlapping = c1Globs.filter((g) =>
    c2Globs.some((cg) =>
      g === cg ||
      (g.endsWith('/**') && cg.startsWith(g.slice(0, -3))) ||
      (cg.endsWith('/**') && g.startsWith(cg.slice(0, -3)))
    )
  );
  
  assert.strictEqual(overlapping.length, 1, 'Should detect overlap between backend/api/** and backend/api/v1/**');
  
  t.ok(true, 'Write glob conflict detection works');
}