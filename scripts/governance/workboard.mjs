#!/usr/bin/env node
/**
 * TaskForge-AI Cross-Agent Governance Workboard CLI
 *
 * Commands:
 *   render                         - Generate docs/generated/PROJECT_DASHBOARD.md
 *   check                          - Validate governance state (claims, write_globs, dependencies)
 *   status                         - Write local session dashboard under .taskforge-ai/
 *   claim <id> <agent>             - Claim a work item for the current session/agent
 *   claim-next <agent>             - Claim the next safe, unblocked auto_start item
 *   resolve <id> <evidence>        - Resolve a claimed item with verification evidence
 *   transition <id> <status>       - Transition an item to a new status
 *   designate-integrator <agent>   - Designate an integrator agent
 */

import { writeFileSync, mkdirSync } from 'fs';
import { dirname } from 'path';
import { fileURLToPath } from 'url';
import {
  VALID_STATUSES,
  VALID_PRIORITIES,
  VALID_RISK_TIERS,
  VALID_AUTHORITIES,
  VALID_APPROVALS,
  REQUIRED_ITEM_FIELDS,
  resolvePaths,
  nowIso,
  loadWorkItems,
  saveWorkItems,
  loadClaims,
  saveClaims,
  getActiveClaims,
  checkWriteGlobConflicts,
  isItemUnblocked,
  getSafeAutoStartCandidates,
  renderDashboardMarkdown,
  renderSessionMarkdown,
} from './workboard-lib.mjs';

export function cmdRender(projectRoot) {
  const data = loadWorkItems(projectRoot);
  const claims = loadClaims(projectRoot);
  const { dashboardPath } = resolvePaths(projectRoot);
  const markdown = renderDashboardMarkdown(data, claims);
  mkdirSync(dirname(dashboardPath), { recursive: true });
  writeFileSync(dashboardPath, markdown, 'utf8');
  console.log(`Dashboard rendered to ${dashboardPath}`);
  return { dashboardPath, markdown };
}

export function cmdCheck(projectRoot) {
  const data = loadWorkItems(projectRoot);
  const items = data.items;
  const claims = loadClaims(projectRoot);
  let errors = 0;
  let warnings = 0;

  console.log('=== Governance Check ===\n');

  const idSet = new Set(items.map((i) => i.id));
  for (const item of items) {
    for (const field of REQUIRED_ITEM_FIELDS) {
      if (item[field] === undefined || item[field] === null) {
        console.error(`  [ERROR] Item ${item.id}: missing required field '${field}'`);
        errors += 1;
      }
    }
    if (!VALID_STATUSES.includes(item.status)) {
      console.error(`  [ERROR] Item ${item.id}: invalid status '${item.status}'`);
      errors += 1;
    }
    if (!VALID_PRIORITIES.includes(item.priority)) {
      console.error(`  [ERROR] Item ${item.id}: invalid priority '${item.priority}'`);
      errors += 1;
    }
    if (!VALID_RISK_TIERS.includes(item.risk_tier)) {
      console.error(`  [ERROR] Item ${item.id}: invalid risk_tier '${item.risk_tier}'`);
      errors += 1;
    }
    if (!VALID_AUTHORITIES.includes(item.authority)) {
      console.error(`  [ERROR] Item ${item.id}: invalid authority '${item.authority}'`);
      errors += 1;
    }
    if (!VALID_APPROVALS.includes(item.approval)) {
      console.error(`  [ERROR] Item ${item.id}: invalid approval '${item.approval}'`);
      errors += 1;
    }
    if (!Array.isArray(item.scope?.write_globs)) {
      console.error(`  [ERROR] Item ${item.id}: scope.write_globs must be an array`);
      errors += 1;
    }
    for (const depId of item.depends_on || []) {
      if (!idSet.has(depId)) {
        console.error(`  [ERROR] Item ${item.id}: depends_on ${depId} does not exist`);
        errors += 1;
      }
    }
  }

  for (const [id] of getActiveClaims(claims)) {
    const item = items.find((i) => i.id === id);
    if (!item) continue;
    const conflicts = checkWriteGlobConflicts(item, claims, items, id);
    for (const conflict of conflicts) {
      console.error(
        `  [CONFLICT] Item ${item.id} (${item.title}) overlaps with ${conflict.claim_id} (${conflict.claim_title})`
      );
      console.error(`    Overlapping globs: ${conflict.overlapping_globs.join(', ')}`);
      errors += 1;
    }
  }

  const unclaimedAuto = getSafeAutoStartCandidates(items);
  if (unclaimedAuto.length > 0) {
    console.log(`  [INFO] ${unclaimedAuto.length} safe auto_start item(s) available:`);
    for (const item of unclaimedAuto) {
      console.log(`    - ${item.id}: ${item.title}`);
    }
  }

  for (const [id, claim] of getActiveClaims(claims)) {
    const item = items.find((i) => i.id === id);
    if (item && item.status === 'todo') {
      console.warn(`  [WARN] Item ${id} is claimed but status is still 'todo'`);
      warnings += 1;
    }
  }

  console.log(`\n=== Result: ${errors} error(s), ${warnings} warning(s) ===`);
  return { errors, warnings };
}

export function cmdStatus(projectRoot) {
  const data = loadWorkItems(projectRoot);
  const claims = loadClaims(projectRoot);
  const { claimsDir, sessionDashboardPath } = resolvePaths(projectRoot);
  const markdown = renderSessionMarkdown(data, claims);
  mkdirSync(claimsDir, { recursive: true });
  writeFileSync(sessionDashboardPath, markdown, 'utf8');
  console.log(`Session dashboard written to ${sessionDashboardPath}`);
  return { sessionDashboardPath, markdown };
}

export function cmdClaim(itemId, claimedBy, projectRoot) {
  const data = loadWorkItems(projectRoot);
  const item = data.items.find((i) => i.id === itemId);
  if (!item) throw new Error(`Item ${itemId} not found`);
  if (item.status !== 'todo') {
    throw new Error(`Item ${itemId} status is '${item.status}', cannot claim`);
  }
  if (!isItemUnblocked(item, data.items)) {
    const unblocked = item.depends_on
      .map((depId) => {
        const dep = data.items.find((i) => i.id === depId);
        return dep ? `${depId} (${dep.status})` : depId;
      })
      .join(', ');
    throw new Error(`Item ${itemId} is blocked by dependencies: ${unblocked}`);
  }

  const claims = loadClaims(projectRoot);
  for (const [id, claim] of getActiveClaims(claims)) {
    if (claim.claimed_by === claimedBy) {
      throw new Error(`Agent ${claimedBy} already has active claim on ${id}. Resolve or release it first.`);
    }
  }

  const conflicts = checkWriteGlobConflicts(item, claims, data.items);
  if (conflicts.length > 0) {
    const summary = conflicts.map((c) => `${c.claim_id} (${c.overlapping_globs.join(', ')})`).join('; ');
    throw new Error(`Item ${itemId} write_globs conflict with active claims: ${summary}`);
  }

  if (item.authority === 'integrator' && !data.integrator) {
    throw new Error(`Item ${itemId} requires an integrator. Run designate-integrator first.`);
  }
  if (item.approval === 'manual' && !data.integrator) {
    throw new Error(`Item ${itemId} requires manual approval but no integrator is designated.`);
  }

  claims.claims = claims.claims || {};
  claims.claims[itemId] = {
    claimed_by: claimedBy,
    claimed_at: nowIso(),
    status: 'claimed',
    write_globs: item.scope.write_globs,
  };
  item.status = 'claimed';
  item.owner = claimedBy;

  saveClaims(claims, projectRoot);
  saveWorkItems(data, projectRoot);
  console.log(`Claimed ${itemId} (${item.title}) by ${claimedBy}`);
  return item;
}

export function cmdClaimNext(claimedBy, projectRoot) {
  const data = loadWorkItems(projectRoot);
  const candidates = getSafeAutoStartCandidates(data.items);
  if (candidates.length === 0) {
    console.log('No safe auto_start items available to claim.');
    return null;
  }
  return cmdClaim(candidates[0].id, claimedBy, projectRoot);
}

export function cmdResolve(itemId, evidence, projectRoot) {
  const data = loadWorkItems(projectRoot);
  const item = data.items.find((i) => i.id === itemId);
  if (!item) throw new Error(`Item ${itemId} not found`);

  const claims = loadClaims(projectRoot);
  const claim = claims.claims?.[itemId];
  if (!claim || (claim.status !== 'claimed' && claim.status !== 'in_progress')) {
    throw new Error(`Item ${itemId} is not claimed or in progress`);
  }
  if (!evidence || !String(evidence).trim()) {
    throw new Error(`Verification evidence required to resolve ${itemId}`);
  }

  const resolvedAt = nowIso();
  item.status = 'done';
  item.owner = null;
  item.resolved_at = resolvedAt;
  item.resolution_evidence = evidence;

  claim.status = 'resolved';
  claim.resolved_at = resolvedAt;
  claim.evidence = evidence;

  saveClaims(claims, projectRoot);
  saveWorkItems(data, projectRoot);
  console.log(`Resolved ${itemId} (${item.title}) with evidence: ${evidence}`);
  return item;
}

export function cmdTransition(itemId, newStatus, projectRoot) {
  if (!VALID_STATUSES.includes(newStatus)) {
    throw new Error(`Invalid status '${newStatus}'. Valid: ${VALID_STATUSES.join(', ')}`);
  }
  const data = loadWorkItems(projectRoot);
  const item = data.items.find((i) => i.id === itemId);
  if (!item) throw new Error(`Item ${itemId} not found`);
  item.status = newStatus;
  if (newStatus === 'todo' || newStatus === 'done' || newStatus === 'cancelled') {
    item.owner = null;
  }
  saveWorkItems(data, projectRoot);
  console.log(`Transitioned ${itemId} to '${newStatus}'`);
  return item;
}

export function cmdDesignateIntegrator(agentName, projectRoot) {
  const data = loadWorkItems(projectRoot);
  data.integrator = agentName;
  saveWorkItems(data, projectRoot);
  console.log(`Designated ${agentName} as integrator`);
  return data.integrator;
}

function runCli(argv) {
  const [command, arg1, ...rest] = argv;
  const arg2 = rest.join(' ');
  try {
    switch (command) {
      case 'render':
        cmdRender();
        break;
      case 'check': {
        const { errors } = cmdCheck();
        process.exit(errors > 0 ? 1 : 0);
        break;
      }
      case 'status':
        cmdStatus();
        break;
      case 'claim':
        if (!arg1 || !arg2) throw new Error('Usage: workboard.mjs claim <item-id> <agent-name>');
        cmdClaim(arg1, arg2);
        break;
      case 'claim-next':
        if (!arg1) throw new Error('Usage: workboard.mjs claim-next <agent-name>');
        cmdClaimNext(arg1);
        break;
      case 'resolve':
        if (!arg1 || !arg2) throw new Error('Usage: workboard.mjs resolve <item-id> <evidence>');
        cmdResolve(arg1, arg2);
        break;
      case 'transition':
        if (!arg1 || !arg2) throw new Error('Usage: workboard.mjs transition <item-id> <status>');
        cmdTransition(arg1, arg2);
        break;
      case 'designate-integrator':
        if (!arg1) throw new Error('Usage: workboard.mjs designate-integrator <agent-name>');
        cmdDesignateIntegrator(arg1);
        break;
      default:
        throw new Error(
          'Unknown command. Usage: workboard.mjs <render|check|status|claim|claim-next|resolve|transition|designate-integrator>'
        );
    }
  } catch (err) {
    console.error(`ERROR: ${err.message}`);
    process.exit(1);
  }
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  runCli(process.argv.slice(2));
}
