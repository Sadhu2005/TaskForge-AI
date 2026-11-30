#!/usr/bin/env node
/**
 * TaskForge-AI Cross-Agent Governance Workboard CLI
 *
 * Commands:
 *   render              - Generate docs/generated/PROJECT_DASHBOARD.md
 *   check               - Validate governance state (claims, write_globs, dependencies)
 *   status              - Write local session dashboard under .taskforge-ai/
 *   claim <id>          - Claim a work item for the current session/agent
 *   claim-next          - Claim the next auto_start: true, safe, unblocked item
 *   resolve <id>        - Resolve a claimed item with verification evidence
 *   transition <id> <status>  - Transition an item to a new status
 *   designate-integrator <agent> - Designate an integrator agent
 *
 * Enforces non-overlapping write_globs across parallel worktrees/sessions.
 */

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';
import { join, dirname, resolve } from 'path';

const PROJECT_ROOT = resolve(process.cwd());
const WORK_ITEMS_PATH = join(PROJECT_ROOT, 'governance', 'work-items.json');
const CLAIMS_DIR = join(PROJECT_ROOT, '.taskforge-ai');
const CLAIMS_PATH = join(CLAIMS_DIR, 'claims.json');
const DASHBOARD_PATH = join(PROJECT_ROOT, 'docs', 'generated', 'PROJECT_DASHBOARD.md');
const SESSION_DASHBOARD_PATH = join(CLAIMS_DIR, 'session-dashboard.md');

const VALID_STATUSES = ['todo', 'claimed', 'in_progress', 'blocked', 'done', 'cancelled'];
const VALID_PRIORITIES = ['p0', 'p1', 'p2', 'p3'];
const VALID_RISK_TIERS = ['low', 'medium', 'high', 'critical'];
const VALID_AUTHORITIES = ['agent', 'integrator', 'human'];
const VALID_APPROVALS = ['auto', 'manual'];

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

function loadItems() {
  const data = readJson(WORK_ITEMS_PATH);
  if (!data) {
    console.error(`ERROR: work-items.json not found at ${WORK_ITEMS_PATH}`);
    process.exit(1);
  }
  return data;
}

function saveItems(data) {
  writeJson(WORK_ITEMS_PATH, data);
}

function loadClaims() {
  return readJson(CLAIMS_PATH) || { claims: {}, session_id: null, started_at: null };
}

function saveClaims(claims) {
  mkdirSync(CLAIMS_DIR, { recursive: true });
  claims.session_id = claims.session_id || `session-${Date.now()}`;
  if (!claims.started_at) claims.started_at = nowIso();
  writeJson(CLAIMS_PATH, claims);
}

// Minimal glob matcher: supports ** and * wildcards
function globToRegex(glob) {
  let regex = '';
  let i = 0;
  while (i < glob.length) {
    if (glob[i] === '*' && glob[i + 1] === '*') {
      regex += '.*';
      i += 2;
      if (glob[i] === '/') i++;
    } else if (glob[i] === '*') {
      regex += '[^/]*';
      i++;
    } else if ('.+^${}()|[]\\\\'.includes(glob[i])) {
      regex += '\\\\' + glob[i];
      i++;
    } else {
      regex += glob[i];
      i++;
    }
  }
  return new RegExp(`^${regex}$`);
}

function pathMatchesGlob(filePath, glob) {
  const normalized = filePath.replace(/\\\\/g, '/');
  return globToRegex(glob).test(normalized);
}

function pathMatchesAnyGlob(filePath, globs) {
  return globs.some((g) => pathMatchesGlob(filePath, g));
}

function getActiveClaims(claims) {
  return Object.entries(claims.claims || {}).filter(
    ([, claim]) => claim.status === 'claimed' || claim.status === 'in_progress'
  );
}

function checkWriteGlobConflicts(item, claims, excludeItemId = null) {
  const conflicts = [];
  const itemGlobs = item.scope?.write_globs || [];

  for (const [claimId, claim] of Object.entries(claims.claims || {})) {
    if (claimId === excludeItemId) continue;
    if (claim.status !== 'claimed' && claim.status !== 'in_progress') continue;

    const claimItem = loadItems().items.find((i) => i.id === claimId);
    if (!claimItem) continue;

    const claimGlobs = claimItem.scope?.write_globs || [];
    const overlapping = itemGlobs.filter((g) =>
      claimGlobs.some((cg) => {
        const gBase = g.endsWith('/**') ? g.slice(0, -3) : g;
        const cgBase = cg.endsWith('/**') ? cg.slice(0, -3) : cg;
        return g === cg || g.startsWith(cgBase) || cg.startsWith(gBase);
      })
    );

    if (overlapping.length > 0) {
      conflicts.push({
        claim_id: claimId,
        claim_title: claimItem.title,
        overlapping_globs: overlapping,
        claimant: claim.claimed_by || 'unknown',
        claimed_at: claim.claimed_at || 'unknown',
      });
    }
  }

  return conflicts;
}

function isItemUnblocked(item, items) {
  if (!item.depends_on || item.depends_on.length === 0) return true;
  return item.depends_on.every((depId) => {
    const dep = items.find((i) => i.id === depId);
    return dep && dep.status === 'done';
  });
}

function cmdRender() {
  const data = loadItems();
  const items = data.items.sort((a, b) => a.order - b.order);

  const lines = [];
  lines.push('# TaskForge-AI Governance Dashboard');
  lines.push('');
  lines.push(`Generated: ${nowIso()}`);
  lines.push(`Project: ${data.project} v${data.version}`);
  lines.push(`Integrator: ${data.integrator || 'None designated'}`);
  lines.push('');

  const byStatus = {};
  for (const item of items) {
    byStatus[item.status] = (byStatus[item.status] || 0) + 1;
  }
  lines.push('## Summary');
  lines.push('');
  for (const [status, count] of Object.entries(byStatus)) {
    lines.push(`- ${status}: ${count}`);
  }
  lines.push('');

  lines.push('## Work Items');
  lines.push('');
  lines.push('| ID | Title | Phase | Priority | Risk | Status | Owner | Auto-Start |');
  lines.push('|----|-------|-------|----------|------|--------|-------|------------|');
  for (const item of items) {
    lines.push(
      `| ${item.id} | ${item.title} | ${item.phase} | ${item.priority} | ${item.risk_tier} | ${item.status} | ${item.owner || '—'} | ${item.auto_start ? 'yes' : 'no'} |`
    );
  }
  lines.push('');

  const claims = loadClaims();
  const activeClaims = getActiveClaims(claims);
  if (activeClaims.length > 0) {
    lines.push('## Active Claims');
    lines.push('');
    lines.push('| Item | Claimed By | Claimed At | Status |');
    lines.push('|------|------------|------------|--------|');
    for (const [id, claim] of activeClaims) {
      const item = items.find((i) => i.id === id);
      lines.push(
        `| ${id} ${item ? item.title : ''} | ${claim.claimed_by || 'unknown'} | ${claim.claimed_at || 'unknown'} | ${claim.status} |`
      );
    }
    lines.push('');
  }

  const blocked = items.filter((i) => i.status === 'blocked');
  if (blocked.length > 0) {
    lines.push('## Blocked Items');
    lines.push('');
    for (const item of blocked) {
      lines.push(`- ${item.id}: ${item.title}`);
    }
    lines.push('');
  }

  const nextAuto = items.filter(
    (i) => i.auto_start && i.status === 'todo' && isItemUnblocked(i, items)
  );
  if (nextAuto.length > 0) {
    lines.push('## Next Auto-Start Items (safe to claim)');
    lines.push('');
    for (const item of nextAuto) {
      lines.push(`- ${item.id}: ${item.title} (${item.priority}, ${item.risk_tier})`);
    }
    lines.push('');
  }

  mkdirSync(dirname(DASHBOARD_PATH), { recursive: true });
  writeFileSync(DASHBOARD_PATH, lines.join('\\n') + '\\n', 'utf8');
  console.log(`Dashboard rendered to ${DASHBOARD_PATH}`);
}

function cmdCheck() {
  const data = loadItems();
  const items = data.items;
  const claims = loadClaims();
  let errors = 0;
  let warnings = 0;

  console.log('=== Governance Check ===\\n');

  const requiredFields = [
    'id', 'order', 'title', 'summary', 'phase', 'priority',
    'risk_tier', 'authority', 'approval', 'status', 'scope',
    'acceptance', 'next_action'
  ];
  for (const item of items) {
    for (const field of requiredFields) {
      if (item[field] === undefined || item[field] === null) {
        console.error(`  [ERROR] Item ${item.id}: missing required field '${field}'`);
        errors++;
      }
    }
    if (!VALID_STATUSES.includes(item.status)) {
      console.error(`  [ERROR] Item ${item.id}: invalid status '${item.status}'`);
      errors++;
    }
    if (!VALID_PRIORITIES.includes(item.priority)) {
      console.error(`  [ERROR] Item ${item.id}: invalid priority '${item.priority}'`);
      errors++;
    }
    if (!VALID_RISK_TIERS.includes(item.risk_tier)) {
      console.error(`  [ERROR] Item ${item.id}: invalid risk_tier '${item.risk_tier}'`);
      errors++;
    }
    if (!VALID_AUTHORITIES.includes(item.authority)) {
      console.error(`  [ERROR] Item ${item.id}: invalid authority '${item.authority}'`);
      errors++;
    }
    if (!VALID_APPROVALS.includes(item.approval)) {
      console.error(`  [ERROR] Item ${item.id}: invalid approval '${item.approval}'`);
      errors++;
    }
    if (!Array.isArray(item.scope?.write_globs)) {
      console.error(`  [ERROR] Item ${item.id}: scope.write_globs must be an array`);
      errors++;
    }
  }

  const idSet = new Set(items.map((i) => i.id));
  for (const item of items) {
    if (item.depends_on) {
      for (const depId of item.depends_on) {
        if (!idSet.has(depId)) {
          console.error(`  [ERROR] Item ${item.id}: depends_on ${depId} does not exist`);
          errors++;
        }
      }
    }
  }

  const activeClaims = getActiveClaims(claims);
  for (const [id] of activeClaims) {
    const item = items.find((i) => i.id === id);
    if (!item) continue;
    const conflicts = checkWriteGlobConflicts(item, claims, id);
    for (const conflict of conflicts) {
      console.error(
        `  [CONFLICT] Item ${item.id} (${item.title}) write_globs overlap with claimed item ${conflict.claim_id} (${conflict.claim_title})`
      );
      console.error(`    Overlapping globs: ${conflict.overlapping_globs.join(', ')}`);
      console.error(`    Claimed by: ${conflict.claimant} at ${conflict.claimed_at}`);
      errors++;
    }
  }

  const unclaimedAuto = items.filter(
    (i) => i.auto_start && i.status === 'todo' && isItemUnblocked(i, items)
  );
  if (unclaimedAuto.length > 0) {
    console.log(`  [INFO] ${unclaimedAuto.length} auto_start item(s) unclaimed and unblocked:`);
    for (const item of unclaimedAuto) {
      console.log(`    - ${item.id}: ${item.title}`);
    }
  }

  for (const [id, claim] of Object.entries(claims.claims || {})) {
    if (claim.status === 'claimed' || claim.status === 'in_progress') {
      const item = items.find((i) => i.id === id);
      if (item && item.status === 'todo') {
        console.warn(`  [WARN] Item ${id} is claimed but status is still 'todo'`);
        warnings++;
      }
    }
  }

  console.log(`\\n=== Result: ${errors} error(s), ${warnings} warning(s) ===`);
  process.exit(errors > 0 ? 1 : 0);
}

function cmdStatus() {
  const data = loadItems();
  const items = data.items;
  const claims = loadClaims();
  const activeClaims = getActiveClaims(claims);

  const lines = [];
  lines.push('# TaskForge-AI Session Dashboard');
  lines.push('');
  lines.push(`Session: ${claims.session_id || 'none'}`);
  lines.push(`Started: ${claims.started_at || 'none'}`);
  lines.push(`Generated: ${nowIso()}`);
  lines.push('');

  if (activeClaims.length > 0) {
    lines.push('## Active Claims');
    lines.push('');
    for (const [id, claim] of activeClaims) {
      const item = items.find((i) => i.id === id);
      lines.push(`### ${id}: ${item ? item.title : 'unknown'}`);
      lines.push(`- Claimed by: ${claim.claimed_by || 'unknown'}`);
      lines.push(`- Claimed at: ${claim.claimed_at || 'unknown'}`);
      lines.push(`- Status: ${claim.status}`);
      lines.push(`- Write globs: ${(item?.scope?.write_globs || []).join(', ')}`);
      lines.push(`- Next action: ${item?.next_action || 'none'}`);
      lines.push('');
    }
  } else {
    lines.push('## Active Claims: None');
    lines.push('');
  }

  const nextAuto = items.filter(
    (i) => i.auto_start && i.status === 'todo' && isItemUnblocked(i, items)
  );
  if (nextAuto.length > 0) {
    lines.push('## Next Auto-Start Items');
    lines.push('');
    for (const item of nextAuto) {
      lines.push(`- ${item.id}: ${item.title} (${item.priority}, ${item.risk_tier})`);
    }
    lines.push('');
  }

  mkdirSync(CLAIMS_DIR, { recursive: true });
  writeFileSync(SESSION_DASHBOARD_PATH, lines.join('\\n') + '\\n', 'utf8');
  console.log(`Session dashboard written to ${SESSION_DASHBOARD_PATH}`);
}

function cmdClaim(itemId, claimedBy) {
  const data = loadItems();
  const item = data.items.find((i) => i.id === itemId);
  if (!item) {
    console.error(`ERROR: Item ${itemId} not found`);
    process.exit(1);
  }

  if (item.status !== 'todo') {
    console.error(`ERROR: Item ${itemId} status is '${item.status}', cannot claim`);
    process.exit(1);
  }

  if (!isItemUnblocked(item, data.items)) {
    const unblocked = item.depends_on
      .map((depId) => {
        const dep = data.items.find((i) => i.id === depId);
        return dep ? `${depId} (${dep.status})` : depId;
      })
      .join(', ');
    console.error(`ERROR: Item ${itemId} is blocked by dependencies: ${unblocked}`);
    process.exit(1);
  }

  const claims = loadClaims();

  for (const [id, claim] of Object.entries(claims.claims || {})) {
    if (claim.claimed_by === claimedBy && (claim.status === 'claimed' || claim.status === 'in_progress')) {
      console.error(`ERROR: Agent ${claimedBy} already has active claim on ${id}. Resolve or release it first.`);
      process.exit(1);
    }
  }

  const conflicts = checkWriteGlobConflicts(item, claims);
  if (conflicts.length > 0) {
    console.error(`ERROR: Item ${itemId} write_globs conflict with active claims:`);
    for (const c of conflicts) {
      console.error(`  - ${c.claim_id} (${c.claim_title}) claimed by ${c.claimant}`);
    }
    process.exit(1);
  }

  if (item.authority === 'integrator' && !data.integrator) {
    console.error(`ERROR: Item ${itemId} requires an integrator but none is designated. Run designate-integrator first.`);
    process.exit(1);
  }

  if (item.approval === 'manual' && !data.integrator) {
    console.error(`ERROR: Item ${itemId} requires manual approval but no integrator is designated.`);
    process.exit(1);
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

  saveClaims(claims);
  saveItems(data);

  console.log(`Claimed ${itemId} (${item.title}) by ${claimedBy}`);
}

function cmdClaimNext(claimedBy) {
  const data = loadItems();
  const items = data.items;
  const claims = loadClaims();

  const candidates = items.filter(
    (i) =>
      i.auto_start &&
      i.status === 'todo' &&
      isItemUnblocked(i, items) &&
      i.authority === 'agent' &&
      (i.risk_tier === 'low' || i.risk_tier === 'medium')
  );

  if (candidates.length === 0) {
    console.log('No safe auto_start items available to claim.');
    process.exit(0);
  }

  candidates.sort((a, b) => a.order - b.order);
  const next = candidates[0];

  cmdClaim(next.id, claimedBy);
}

function cmdResolve(itemId, evidence) {
  const data = loadItems();
  const item = data.items.find((i) => i.id === itemId);
  if (!item) {
    console.error(`ERROR: Item ${itemId} not found`);
    process.exit(1);
  }

  const claims = loadClaims();
  const claim = claims.claims?.[itemId];
  if (!claim || (claim.status !== 'claimed' && claim.status !== 'in_progress')) {
    console.error(`ERROR: Item ${itemId} is not claimed or in progress`);
    process.exit(1);
  }

  if (!evidence) {
    console.error(`ERROR: Verification evidence required to resolve ${itemId}`);
    process.exit(1);
  }

  item.status = 'done';
  item.owner = null;
  item.resolved_at = nowIso();
  item.resolution_evidence = evidence;

  claim.status = 'resolved';
  claim.resolved_at = nowIso();
  claim.evidence = evidence;

  saveClaims(claims);
  saveItems(data);

  console.log(`Resolved ${itemId} (${item.title}) with evidence: ${evidence}`);
}

function cmdTransition(itemId, newStatus) {
  if (!VALID_STATUSES.includes(newStatus)) {
    console.error(`ERROR: Invalid status '${newStatus}'. Valid: ${VALID_STATUSES.join(', ')}`);
    process.exit(1);
  }

  const data = loadItems();
  const item = data.items.find((i) => i.id === itemId);
  if (!item) {
    console.error(`ERROR: Item ${itemId} not found`);
    process.exit(1);
  }

  item.status = newStatus;
  saveItems(data);

  console.log(`Transitioned ${itemId} to '${newStatus}'`);
}

function cmdDesignateIntegrator(agentName) {
  const data = loadItems();
  data.integrator = agentName;
  saveItems(data);
  console.log(`Designated ${agentName} as integrator`);
}

// Main
const command = process.argv[2];
const arg1 = process.argv[3];
const arg2 = process.argv[4];

switch (command) {
  case 'render':
    cmdRender();
    break;
  case 'check':
    cmdCheck();
    break;
  case 'status':
    cmdStatus();
    break;
  case 'claim':
    if (!arg1 || !arg2) {
      console.error('Usage: workboard.mjs claim <item-id> <agent-name>');
      process.exit(1);
    }
    cmdClaim(arg1, arg2);
    break;
  case 'claim-next':
    if (!arg1) {
      console.error('Usage: workboard.mjs claim-next <agent-name>');
      process.exit(1);
    }
    cmdClaimNext(arg1);
    break;
  case 'resolve':
    if (!arg1 || !arg2) {
      console.error('Usage: workboard.mjs resolve <item-id> <evidence>');
      process.exit(1);
    }
    cmdResolve(arg1, arg2);
    break;
  case 'transition':
    if (!arg1 || !arg2) {
      console.error('Usage: workboard.mjs transition <item-id> <status>');
      process.exit(1);
    }
    cmdTransition(arg1, arg2);
    break;
  case 'designate-integrator':
    if (!arg1) {
      console.error('Usage: workboard.mjs designate-integrator <agent-name>');
      process.exit(1);
    }
    cmdDesignateIntegrator(arg1);
    break;
  default:
    console.error('Unknown command. Usage: workboard.mjs <render|check|status|claim|claim-next|resolve|transition|designate-integrator>');
    process.exit(1);
}