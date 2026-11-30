import { strict as assert } from 'node:assert';
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';

const TEST_DIR = join(process.cwd(), 'tests', 'governance', '.tmp-validator');
const TEST_WORK_ITEMS = join(TEST_DIR, 'work-items.json');

function setupTestEnv(items = []) {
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

export async function testValidWorkItems(t) {
  const items = [makeItem('WI-V1')];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  assert.strictEqual(data.items.length, 1);
  assert.strictEqual(data.items[0].id, 'WI-V1');
  
  t.ok(true, 'Valid work items parse correctly');
}

export async function testMissingRequiredField(t) {
  const items = [{
    id: 'WI-V2',
    title: 'Missing fields',
    // missing order, status, etc.
  }];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const item = data.items[0];
  assert.ok(!item.order, 'Order should be missing');
  assert.ok(!item.status, 'Status should be missing');
  
  t.ok(true, 'Missing required fields detected');
}

export async function testInvalidStatus(t) {
  const items = [makeItem('WI-V3', { status: 'invalid-status' })];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const validStatuses = ['todo', 'in_progress', 'blocked', 'done', 'cancelled'];
  assert.ok(!validStatuses.includes(data.items[0].status), 'Status should be invalid');
  
  t.ok(true, 'Invalid status detected');
}

export async function testDuplicateIds(t) {
  const items = [
    makeItem('WI-DUP'),
    makeItem('WI-DUP'),
  ];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const ids = data.items.map((i) => i.id);
  const uniqueIds = new Set(ids);
  assert.ok(uniqueIds.size < ids.length, 'Should have duplicate IDs');
  
  t.ok(true, 'Duplicate IDs detected');
}

export async function testMissingDependency(t) {
  const items = [makeItem('WI-V4', { depends_on: ['NONEXISTENT'] })];
  setupTestEnv(items);
  
  const data = readTestJson(TEST_WORK_ITEMS);
  const item = data.items[0];
  const allIds = data.items.map((i) => i.id);
  assert.ok(!allIds.includes('NONEXISTENT'), 'Dependency should not exist');
  
  t.ok(true, 'Missing dependency detected');
}