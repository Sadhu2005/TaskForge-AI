import { describe, it, afterEach } from 'node:test';
import { strict as assert } from 'node:assert';
import { mkdirSync, rmSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { handleHookEvent, LOOP_LIMIT } from '../../.cursor/hooks/agent-workboard.mjs';

let activeTempDir = null;

function createHookFixture(items) {
  const dir = join(tmpdir(), `tf-hooks-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`);
  mkdirSync(join(dir, 'governance'), { recursive: true });
  writeFileSync(
    join(dir, 'governance', 'work-items.json'),
    JSON.stringify({ project: 'TaskForge-Test', version: '1.0.0', items, integrator: 'cursor-agent' }, null, 2) + '\n'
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

describe('Cursor governance hooks (agent-workboard.mjs)', () => {
  it('auto-claims safe item on sessionStart and enforces afterFileEdit write_globs', () => {
    const root = createHookFixture([
      {
        id: 'WI-501',
        order: 1,
        title: 'Safe backend work',
        summary: 'Test',
        phase: 'build',
        owner: null,
        priority: 'p1',
        risk_tier: 'low',
        authority: 'agent',
        approval: 'auto',
        status: 'todo',
        auto_start: true,
        depends_on: [],
        scope: { write_globs: ['backend/core/**'] },
        acceptance: ['done'],
        next_action: 'build',
      },
    ]);

    const startRes = handleHookEvent('sessionStart', { agent_name: 'cursor-agent' }, root);
    assert.strictEqual(startRes.autoClaimed, 'WI-501');

    const okEdit = handleHookEvent(
      'afterFileEdit',
      { file_path: 'backend/core/models.py', agent_name: 'cursor-agent' },
      root
    );
    assert.strictEqual(okEdit.allowed, true);
    assert.strictEqual(okEdit.violations.length, 0);

    const badEdit = handleHookEvent(
      'afterFileEdit',
      { file_path: 'TEMPLATES/task.toml.template', agent_name: 'cursor-agent' },
      root
    );
    assert.strictEqual(badEdit.allowed, false);
    assert.strictEqual(badEdit.violations.length, 1);

    const logPath = join(root, '.taskforge-ai', 'hook-log.jsonl');
    assert.ok(existsSync(logPath), 'hook-log.jsonl should be created');
    const entries = readFileSync(logPath, 'utf8').trim().split('\n').map((l) => JSON.parse(l));
    assert.ok(entries.some((e) => e.event === 'afterFileEdit' && e.violation === true));
  });

  it('persists stop loop_count across calls and terminates at LOOP_LIMIT', () => {
    const root = createHookFixture([
      {
        id: 'WI-502',
        order: 1,
        title: 'Active work',
        summary: 'Test',
        phase: 'build',
        owner: null,
        priority: 'p1',
        risk_tier: 'medium',
        authority: 'agent',
        approval: 'auto',
        status: 'todo',
        auto_start: true,
        depends_on: [],
        scope: { write_globs: ['backend/**'] },
        acceptance: ['done'],
        next_action: 'build',
      },
    ]);

    handleHookEvent('sessionStart', { agent_name: 'cursor-agent' }, root);

    const r1 = handleHookEvent('stop', { agent_name: 'cursor-agent', reason: 'turn1' }, root);
    assert.strictEqual(r1.stop, false);
    assert.strictEqual(r1.loop_count, 1);

    const r2 = handleHookEvent('stop', { agent_name: 'cursor-agent', reason: 'turn2' }, root);
    assert.strictEqual(r2.stop, false);
    assert.strictEqual(r2.loop_count, 2);

    const r3 = handleHookEvent('stop', { agent_name: 'cursor-agent', reason: 'turn3' }, root);
    assert.strictEqual(r3.stop, true);
    assert.strictEqual(r3.loop_limit_reached, true);
    assert.strictEqual(r3.loop_count, LOOP_LIMIT);
  });

  it('tracks subagentStart and subagentStop resolution checks', () => {
    const root = createHookFixture([
      {
        id: 'WI-503',
        order: 1,
        title: 'Subagent task',
        summary: 'Test',
        phase: 'build',
        owner: null,
        priority: 'p1',
        risk_tier: 'low',
        authority: 'agent',
        approval: 'auto',
        status: 'todo',
        auto_start: true,
        depends_on: [],
        scope: { write_globs: ['testing/**'] },
        acceptance: ['done'],
        next_action: 'test',
      },
    ]);

    handleHookEvent('sessionStart', { agent_name: 'cursor-agent' }, root);
    const subStart = handleHookEvent('subagentStart', { subagent_name: 'tester', task: 'run tests' }, root);
    assert.deepStrictEqual(subStart.activeClaims, ['WI-503']);

    const subStopUnresolved = handleHookEvent(
      'subagentStop',
      { subagent_name: 'tester', completed_item_ids: ['WI-503'] },
      root
    );
    assert.strictEqual(subStopUnresolved.allResolved, false);
  });
});
