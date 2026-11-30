#!/usr/bin/env node
/**
 * TaskForge-AI Cursor Hooks — Agent Workboard Enforcement
 *
 * Lifecycle events wired via .cursor/hooks.json:
 *   sessionStart      - Check unfinished claimed work, claim next safe item
 *   afterFileEdit     - Track edits outside claimed write_globs (warn/error)
 *   subagentStart     - Verify subagent governance compliance
 *   subagentStop      - Verify subagent completed claimed work
 *   stop              - loop_limit: 3, continue claimed work or claim next safe item
 *   sessionEnd        - Finalize session, write dashboard
 */

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';
import { join, resolve } from 'path';

const PROJECT_ROOT = resolve(process.cwd());
const CLAIMS_DIR = join(PROJECT_ROOT, '.taskforge-ai');
const CLAIMS_PATH = join(CLAIMS_DIR, 'claims.json');
const WORK_ITEMS_PATH = join(PROJECT_ROOT, 'governance', 'work-items.json');
const HOOK_LOG_PATH = join(CLAIMS_DIR, 'hook-log.jsonl');

const LOOP_LIMIT = 3;

function readJson(path) {
  if (!existsSync(path)) return null;
  return JSON.parse(readFileSync(path, 'utf8'));
}

function writeJson(path, data) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, JSON.stringify(data, null, 2) + '\n', 'utf8');
}

function nowIso() {
  return new Date().toISOString();
}

function getActiveClaims(claims) {
  return Object.entries(claims.claims || {}).filter(
    ([, claim]) => claim.status === 'claimed' || claim.status === 'in_progress'
  );
}

function isItemUnblocked(item, items) {
  if (!item.depends_on || item.depends_on.length === 0) return true;
  return item.depends_on.every((depId) => {
    const dep = items.find((i) => i.id === depId);
    return dep && dep.status === 'done';
  });
}

function pathMatchesGlob(filePath, glob) {
  const normalized = filePath.replace(/\\/g, '/');
  let regex = '';
  for (let i = 0; i < glob.length; i++) {
    if (glob[i] === '*' && glob[i + 1] === '*') {
      regex += '.*';
      i += 2;
      if (glob[i] === '/') i++;
    } else if (glob[i] === '*') {
      regex += '[^/]*';
      i++;
    } else if ('.+^${}()|[]\\'.includes(glob[i])) {
      regex += '\\' + glob[i];
      i++;
    } else {
      regex += glob[i];
    }
  }
  return new RegExp(`^${regex}$`).test(normalized);
}

function pathMatchesAnyGlob(filePath, globs) {
  return globs.some((g) => pathMatchesGlob(filePath, g));
}

let loopCount = 0;

function appendLog(entry) {
  mkdirSync(CLAIMS_DIR, { recursive: true });
  try {
    const existing = readJson(HOOK_LOG_PATH) || [];
    existing.push(entry);
    writeFileSync(HOOK_LOG_PATH, existing.map((e) => JSON.stringify(e)).join('\n') + '\n');
  } catch {
    writeFileSync(HOOK_LOG_PATH, JSON.stringify(entry) + '\n');
  }
}

function onSessionStart(agentName) {
  const claims = readJson(CLAIMS_PATH) || { claims: {}, session_id: null, started_at: null };
  claims.session_id = claims.session_id || `session-${Date.now()}`;
  claims.started_at = claims.started_at || nowIso();
  writeJson(CLAIMS_PATH, claims);

  const activeClaims = getActiveClaims(claims);
  if (activeClaims.length > 0) {
    console.log(`[sessionStart] Agent ${agentName} resuming ${activeClaims.length} active claim(s):`);
    for (const [id] of activeClaims) {
      console.log(`  - ${id}`);
    }
    appendLog({ event: 'sessionStart', agent: agentName, active_claims: activeClaims.map(([id]) => id) });
    return { resume: true, activeClaims };
  }

  const items = readJson(WORK_ITEMS_PATH)?.items || [];
  const candidates = items.filter(
    (i) =>
      i.auto_start &&
      i.status === 'todo' &&
      isItemUnblocked(i, items) &&
      i.authority === 'agent' &&
      (i.risk_tier === 'low' || i.risk_tier === 'medium')
  );

  if (candidates.length > 0) {
    candidates.sort((a, b) => a.order - b.order);
    const next = candidates[0];
    console.log(`[sessionStart] No active claims. Auto-claiming ${next.id}: ${next.title}`);
    claims.claims = claims.claims || {};
    claims.claims[next.id] = {
      claimed_by: agentName,
      claimed_at: nowIso(),
      status: 'claimed',
      write_globs: next.scope?.write_globs || [],
    };
    next.status = 'claimed';
    next.owner = agentName;
    writeJson(WORK_ITEMS_PATH, { ...readJson(WORK_ITEMS_PATH), items });
    writeJson(CLAIMS_PATH, claims);
    appendLog({ event: 'sessionStart', agent: agentName, auto_claimed: next.id });
    return { resume: false, autoClaimed: next.id };
  }

  console.log(`[sessionStart] No active claims and no safe auto_start items available.`);
  appendLog({ event: 'sessionStart', agent: agentName, auto_claimed: null });
  return { resume: false, autoClaimed: null };
}

function onAfterFileEdit(filePath, agentName, claimedItemIds) {
  const claims = readJson(CLAIMS_PATH) || { claims: {} };
  const items = readJson(WORK_ITEMS_PATH)?.items || [];

  const claimedGlobs = [];
  for (const id of claimedItemIds) {
    const claim = claims.claims?.[id];
    if (claim && (claim.status === 'claimed' || claim.status === 'in_progress')) {
      claimedGlobs.push(...(claim.write_globs || []));
    }
  }

  for (const item of items) {
    if ((item.status === 'claimed' || item.status === 'in_progress') && item.owner === agentName) {
      claimedGlobs.push(...(item.scope?.write_globs || []));
    }
  }

  const violations = [];
  if (claimedGlobs.length > 0 && !pathMatchesAnyGlob(filePath, claimedGlobs)) {
    violations.push({
      file: filePath,
      claimed_globs: claimedGlobs,
      agent: agentName,
    });
  }

  if (violations.length > 0) {
    const msg = `[afterFileEdit] WARNING: Edit to ${filePath} is outside claimed write_globs.`;
    console.error(msg);
    appendLog({ event: 'afterFileEdit', agent: agentName, file: filePath, violation: true, claimed_globs: claimedGlobs });
    return { allowed: false, violations };
  }

  appendLog({ event: 'afterFileEdit', agent: agentName, file: filePath, violation: false });
  return { allowed: true, violations: [] };
}

function onSubagentStart(subagentName, taskDescription) {
  const claims = readJson(CLAIMS_PATH) || { claims: {} };
  const activeClaims = getActiveClaims(claims);

  console.log(`[subagentStart] Subagent ${subagentName} starting: ${taskDescription}`);
  console.log(`  Active claims: ${activeClaims.length}`);

  appendLog({
    event: 'subagentStart',
    subagent: subagentName,
    task: taskDescription,
    active_claims: activeClaims.map(([id]) => id),
  });

  return { activeClaims };
}

function onSubagentStop(subagentName, completedItemIds) {
  const claims = readJson(CLAIMS_PATH) || { claims: {} };
  const items = readJson(WORK_ITEMS_PATH)?.items || [];

  let allResolved = true;
  for (const id of completedItemIds) {
    const claim = claims.claims?.[id];
    if (!claim || (claim.status !== 'claimed' && claim.status !== 'in_progress')) {
      console.warn(`[subagentStop] Subagent ${subagentName} completed ${id} but it was not claimed`);
      allResolved = false;
      continue;
    }

    const item = items.find((i) => i.id === id);
    if (!item || item.status !== 'done') {
      console.warn(`[subagentStop] Subagent ${subagentName} completed ${id} but item status is '${item?.status ?? 'unknown'}'`);
      allResolved = false;
    }
  }

  appendLog({
    event: 'subagentStop',
    subagent: subagentName,
    completed_items: completedItemIds,
    all_resolved: allResolved,
  });

  console.log(`[subagentStop] Subagent ${subagentName} finished. All resolved: ${allResolved}`);
  return { allResolved };
}

function onStop(agentName, reason) {
  loopCount++;

  const claims = readJson(CLAIMS_PATH) || { claims: {} };
  const items = readJson(WORK_ITEMS_PATH)?.items || [];
  const activeClaims = getActiveClaims(claims);

  console.log(`[stop] Loop count: ${loopCount}/${LOOP_LIMIT}. Reason: ${reason}`);

  if (loopCount >= LOOP_LIMIT) {
    console.log(`[stop] Loop limit ${LOOP_LIMIT} reached. Finalizing session.`);
    onSessionEnd(agentName);
    return { stop: true, loop_limit_reached: true };
  }

  if (activeClaims.length > 0) {
    console.log(`[stop] Continuing with ${activeClaims.length} active claim(s).`);
    appendLog({ event: 'stop', agent: agentName, loop_count: loopCount, action: 'continue_claimed' });
    return { stop: false, continue_claimed: true, activeClaims };
  }

  const candidates = items.filter(
    (i) =>
      i.auto_start &&
      i.status === 'todo' &&
      isItemUnblocked(i, items) &&
      i.authority === 'agent' &&
      (i.risk_tier === 'low' || i.risk_tier === 'medium')
  );

  if (candidates.length > 0) {
    candidates.sort((a, b) => a.order - b.order);
    const next = candidates[0];
    console.log(`[stop] Claiming next safe item: ${next.id}: ${next.title}`);
    claims.claims = claims.claims || {};
    claims.claims[next.id] = {
      claimed_by: agentName,
      claimed_at: nowIso(),
      status: 'claimed',
      write_globs: next.scope?.write_globs || [],
    };
    next.status = 'claimed';
    next.owner = agentName;
    writeJson(WORK_ITEMS_PATH, { ...readJson(WORK_ITEMS_PATH), items });
    writeJson(CLAIMS_PATH, claims);
    appendLog({ event: 'stop', agent: agentName, loop_count: loopCount, action: 'auto_claim', item: next.id });
    return { stop: false, autoClaimed: next.id };
  }

  console.log(`[stop] No safe auto_start items available. Session can end.`);
  appendLog({ event: 'stop', agent: agentName, loop_count: loopCount, action: 'idle' });
  return { stop: false, idle: true };
}

function onSessionEnd(agentName) {
  const claims = readJson(CLAIMS_PATH) || { claims: {} };
  const activeClaims = getActiveClaims(claims);

  console.log(`[sessionEnd] Session ending for agent ${agentName}`);
  if (activeClaims.length > 0) {
    console.log(`  Unresolved claims: ${activeClaims.map(([id]) => id).join(', ')}`);
  }

  appendLog({ event: 'sessionEnd', agent: agentName, active_claims: activeClaims.map(([id]) => id) });
  loopCount = 0;
  return { session_ended: true };
}

const event = process.argv[2];

switch (event) {
  case 'sessionStart':
    onSessionStart(process.argv[3] || 'unknown-agent');
    break;
  case 'afterFileEdit':
    onAfterFileEdit(
      process.argv[3] || '',
      process.argv[4] || 'unknown-agent',
      process.argv.slice(5)
    );
    break;
  case 'subagentStart':
    onSubagentStart(process.argv[3] || 'unknown-subagent', process.argv[4] || '');
    break;
  case 'subagentStop':
    onSubagentStop(process.argv[3] || 'unknown-subagent', process.argv.slice(4));
    break;
  case 'stop':
    onStop(process.argv[3] || 'unknown-agent', process.argv[4] || 'unknown');
    break;
  case 'sessionEnd':
    onSessionEnd(process.argv[3] || 'unknown-agent');
    break;
  default:
    console.error('Unknown hook event. Usage: agent-workboard.mjs <event> [args...]');
    process.exit(1);
}