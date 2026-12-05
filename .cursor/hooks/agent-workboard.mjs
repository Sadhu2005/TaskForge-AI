#!/usr/bin/env node
/**
 * TaskForge-AI Cursor Hooks — Agent Workboard Enforcement
 *
 * Lifecycle events wired via .cursor/hooks.json:
 *   sessionStart   - Check unfinished claimed work or auto-claim next safe item
 *   afterFileEdit  - Track edits outside claimed write_globs
 *   subagentStart  - Log subagent governance compliance start
 *   subagentStop   - Verify subagent completed claimed work
 *   stop           - Persisted loop_limit: 3 enforcement across invocations
 *   sessionEnd     - Finalize session and reset loop state
 */

import { appendFileSync, existsSync, mkdirSync, readFileSync } from 'fs';
import { dirname, relative } from 'path';
import { fileURLToPath } from 'url';
import {
  resolvePaths,
  readJson,
  writeJson,
  nowIso,
  getActiveClaims,
  getSafeAutoStartCandidates,
  pathMatchesAnyGlob,
} from '../../scripts/governance/workboard-lib.mjs';

export const LOOP_LIMIT = 3;

function appendLog(entry, projectRoot) {
  const { claimsDir, hookLogPath } = resolvePaths(projectRoot);
  mkdirSync(claimsDir, { recursive: true });
  const record = { timestamp: nowIso(), ...entry };
  appendFileSync(hookLogPath, JSON.stringify(record) + '\n', 'utf8');
}

function readHookState(projectRoot) {
  const { hookStatePath } = resolvePaths(projectRoot);
  return readJson(hookStatePath) || { loop_count: 0 };
}

function writeHookState(state, projectRoot) {
  const { hookStatePath } = resolvePaths(projectRoot);
  mkdirSync(dirname(hookStatePath), { recursive: true });
  writeJson(hookStatePath, state);
}

function normalizeRelPath(filePath, root) {
  if (!filePath) return '';
  const rel = filePath.startsWith(root) ? relative(root, filePath) : filePath;
  return rel.replace(/\\/g, '/').replace(/^\.\//, '');
}

export function onSessionStart(payload = {}, projectRoot) {
  const agentName = payload.agent_name || payload.agent || 'cursor-agent';
  const { claimsPath, workItemsPath } = resolvePaths(projectRoot);
  const claims = readJson(claimsPath) || { claims: {}, session_id: null, started_at: null };
  claims.session_id = claims.session_id || `session-${Date.now()}`;
  claims.started_at = claims.started_at || nowIso();
  writeJson(claimsPath, claims);
  writeHookState({ loop_count: 0 }, projectRoot);

  const activeClaims = getActiveClaims(claims);
  if (activeClaims.length > 0) {
    appendLog({ event: 'sessionStart', agent: agentName, active_claims: activeClaims.map(([id]) => id) }, projectRoot);
    return { resume: true, activeClaims: activeClaims.map(([id]) => id) };
  }

  const workData = readJson(workItemsPath);
  const items = workData?.items || [];
  const candidates = getSafeAutoStartCandidates(items);
  if (candidates.length > 0) {
    const next = candidates[0];
    claims.claims = claims.claims || {};
    claims.claims[next.id] = {
      claimed_by: agentName,
      claimed_at: nowIso(),
      status: 'claimed',
      write_globs: next.scope?.write_globs || [],
    };
    next.status = 'claimed';
    next.owner = agentName;
    writeJson(workItemsPath, { ...workData, items });
    writeJson(claimsPath, claims);
    appendLog({ event: 'sessionStart', agent: agentName, auto_claimed: next.id }, projectRoot);
    return { resume: false, autoClaimed: next.id };
  }

  appendLog({ event: 'sessionStart', agent: agentName, auto_claimed: null }, projectRoot);
  return { resume: false, autoClaimed: null };
}

export function onAfterFileEdit(payload = {}, projectRoot) {
  const { root, claimsPath, workItemsPath } = resolvePaths(projectRoot);
  const rawFilePath = payload.file_path || payload.path || '';
  const filePath = normalizeRelPath(rawFilePath, root);
  const agentName = payload.agent_name || payload.agent || 'cursor-agent';
  const claimedItemIds = payload.claimed_item_ids || [];

  const claims = readJson(claimsPath) || { claims: {} };
  const items = readJson(workItemsPath)?.items || [];

  const claimedGlobs = [];
  for (const id of claimedItemIds) {
    const claim = claims.claims?.[id];
    if (claim && (claim.status === 'claimed' || claim.status === 'in_progress')) {
      claimedGlobs.push(...(claim.write_globs || []));
    }
  }
  for (const [, claim] of getActiveClaims(claims)) {
    if (!agentName || claim.claimed_by === agentName) {
      claimedGlobs.push(...(claim.write_globs || []));
    }
  }
  for (const item of items) {
    if ((item.status === 'claimed' || item.status === 'in_progress') && item.owner === agentName) {
      claimedGlobs.push(...(item.scope?.write_globs || []));
    }
  }

  const violations = [];
  if (filePath && claimedGlobs.length > 0 && !pathMatchesAnyGlob(filePath, claimedGlobs)) {
    violations.push({ file: filePath, claimed_globs: [...new Set(claimedGlobs)], agent: agentName });
  }

  if (violations.length > 0) {
    appendLog(
      { event: 'afterFileEdit', agent: agentName, file: filePath, violation: true, claimed_globs: violations[0].claimed_globs },
      projectRoot
    );
    return { allowed: false, violations };
  }

  appendLog({ event: 'afterFileEdit', agent: agentName, file: filePath, violation: false }, projectRoot);
  return { allowed: true, violations: [] };
}

export function onSubagentStart(payload = {}, projectRoot) {
  const subagentName = payload.subagent_name || payload.subagent || 'subagent';
  const taskDescription = payload.task || payload.task_description || '';
  const { claimsPath } = resolvePaths(projectRoot);
  const claims = readJson(claimsPath) || { claims: {} };
  const activeClaims = getActiveClaims(claims).map(([id]) => id);

  appendLog({ event: 'subagentStart', subagent: subagentName, task: taskDescription, active_claims: activeClaims }, projectRoot);
  return { activeClaims };
}

export function onSubagentStop(payload = {}, projectRoot) {
  const subagentName = payload.subagent_name || payload.subagent || 'subagent';
  const completedItemIds = payload.completed_item_ids || [];
  const { claimsPath, workItemsPath } = resolvePaths(projectRoot);
  const claims = readJson(claimsPath) || { claims: {} };
  const items = readJson(workItemsPath)?.items || [];

  let allResolved = true;
  for (const id of completedItemIds) {
    const claim = claims.claims?.[id];
    const item = items.find((i) => i.id === id);
    if (!claim || !item || item.status !== 'done') {
      allResolved = false;
    }
  }

  appendLog({ event: 'subagentStop', subagent: subagentName, completed_items: completedItemIds, all_resolved: allResolved }, projectRoot);
  return { allResolved };
}

export function onStop(payload = {}, projectRoot) {
  const agentName = payload.agent_name || payload.agent || 'cursor-agent';
  const reason = payload.reason || 'completed';
  const { claimsPath, workItemsPath } = resolvePaths(projectRoot);

  const state = readHookState(projectRoot);
  state.loop_count = (state.loop_count || 0) + 1;
  writeHookState(state, projectRoot);

  if (state.loop_count >= LOOP_LIMIT) {
    onSessionEnd({ agent_name: agentName }, projectRoot);
    return { stop: true, loop_limit_reached: true, loop_count: state.loop_count };
  }

  const claims = readJson(claimsPath) || { claims: {} };
  const activeClaims = getActiveClaims(claims);
  if (activeClaims.length > 0) {
    appendLog({ event: 'stop', agent: agentName, reason, loop_count: state.loop_count, action: 'continue_claimed' }, projectRoot);
    return { stop: false, continue_claimed: true, activeClaims: activeClaims.map(([id]) => id), loop_count: state.loop_count };
  }

  const workData = readJson(workItemsPath);
  const items = workData?.items || [];
  const candidates = getSafeAutoStartCandidates(items);
  if (candidates.length > 0) {
    const next = candidates[0];
    claims.claims = claims.claims || {};
    claims.claims[next.id] = {
      claimed_by: agentName,
      claimed_at: nowIso(),
      status: 'claimed',
      write_globs: next.scope?.write_globs || [],
    };
    next.status = 'claimed';
    next.owner = agentName;
    writeJson(workItemsPath, { ...workData, items });
    writeJson(claimsPath, claims);
    appendLog({ event: 'stop', agent: agentName, reason, loop_count: state.loop_count, action: 'auto_claim', item: next.id }, projectRoot);
    return { stop: false, autoClaimed: next.id, loop_count: state.loop_count };
  }

  appendLog({ event: 'stop', agent: agentName, reason, loop_count: state.loop_count, action: 'idle' }, projectRoot);
  return { stop: true, idle: true, loop_count: state.loop_count };
}

export function onSessionEnd(payload = {}, projectRoot) {
  const agentName = payload.agent_name || payload.agent || 'cursor-agent';
  const { claimsPath } = resolvePaths(projectRoot);
  const claims = readJson(claimsPath) || { claims: {} };
  const activeClaims = getActiveClaims(claims).map(([id]) => id);

  appendLog({ event: 'sessionEnd', agent: agentName, active_claims: activeClaims }, projectRoot);
  writeHookState({ loop_count: 0 }, projectRoot);
  return { session_ended: true, active_claims: activeClaims };
}

export function handleHookEvent(event, payload = {}, projectRoot) {
  switch (event) {
    case 'sessionStart':
      return onSessionStart(payload, projectRoot);
    case 'afterFileEdit':
      return onAfterFileEdit(payload, projectRoot);
    case 'subagentStart':
      return onSubagentStart(payload, projectRoot);
    case 'subagentStop':
      return onSubagentStop(payload, projectRoot);
    case 'stop':
      return onStop(payload, projectRoot);
    case 'sessionEnd':
      return onSessionEnd(payload, projectRoot);
    default:
      throw new Error(`Unknown hook event: ${event}`);
  }
}

function parseStdinJson() {
  if (process.stdin.isTTY) return {};
  try {
    const raw = readFileSync(0, 'utf8').trim();
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function buildPayloadFromArgs(event, args, stdinPayload) {
  const payload = { ...stdinPayload };
  if (event === 'afterFileEdit') {
    if (!payload.file_path && args[0]) payload.file_path = args[0];
    if (!payload.agent_name && args[1]) payload.agent_name = args[1];
    if (!payload.claimed_item_ids && args.length > 2) payload.claimed_item_ids = args.slice(2);
  } else if (event === 'subagentStart') {
    if (!payload.subagent_name && args[0]) payload.subagent_name = args[0];
    if (!payload.task && args[1]) payload.task = args[1];
  } else if (event === 'subagentStop') {
    if (!payload.subagent_name && args[0]) payload.subagent_name = args[0];
    if (!payload.completed_item_ids && args.length > 1) payload.completed_item_ids = args.slice(1);
  } else if (event === 'stop') {
    if (!payload.agent_name && args[0]) payload.agent_name = args[0];
    if (!payload.reason && args[1]) payload.reason = args[1];
  } else if (args[0] && !payload.agent_name) {
    payload.agent_name = args[0];
  }
  return payload;
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const event = process.argv[2];
  if (!event) {
    console.error('Usage: agent-workboard.mjs <event> [args...]');
    process.exit(1);
  }
  const stdinPayload = parseStdinJson();
  const payload = buildPayloadFromArgs(event, process.argv.slice(3), stdinPayload);
  try {
    const result = handleHookEvent(event, payload);
    console.log(JSON.stringify(result));
  } catch (err) {
    console.error(err.message);
    process.exit(1);
  }
}
