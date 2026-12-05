#!/usr/bin/env node
/**
 * TaskForge-AI Governance Workboard Library
 *
 * Shared pure helpers and persistence utilities for workboard.mjs,
 * Cursor hooks, and governance validation.
 */

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';
import { join, dirname, resolve } from 'path';

export const VALID_STATUSES = ['todo', 'claimed', 'in_progress', 'blocked', 'done', 'cancelled'];
export const VALID_PRIORITIES = ['p0', 'p1', 'p2', 'p3'];
export const VALID_RISK_TIERS = ['low', 'medium', 'high', 'critical'];
export const VALID_AUTHORITIES = ['agent', 'integrator', 'human'];
export const VALID_APPROVALS = ['auto', 'manual'];

export const REQUIRED_ITEM_FIELDS = [
  'id',
  'order',
  'title',
  'summary',
  'phase',
  'priority',
  'risk_tier',
  'authority',
  'approval',
  'status',
  'scope',
  'acceptance',
  'next_action',
];

export function resolvePaths(projectRoot = process.env.TASKFORGE_PROJECT_ROOT || process.cwd()) {
  const root = resolve(projectRoot);
  const claimsDir = join(root, '.taskforge-ai');
  return {
    root,
    workItemsPath: join(root, 'governance', 'work-items.json'),
    claimsDir,
    claimsPath: join(claimsDir, 'claims.json'),
    hookLogPath: join(claimsDir, 'hook-log.jsonl'),
    hookStatePath: join(claimsDir, 'hook-state.json'),
    dashboardPath: join(root, 'docs', 'generated', 'PROJECT_DASHBOARD.md'),
    sessionDashboardPath: join(claimsDir, 'session-dashboard.md'),
  };
}

export function readJson(filePath) {
  if (!existsSync(filePath)) return null;
  return JSON.parse(readFileSync(filePath, 'utf8'));
}

export function writeJson(filePath, data) {
  mkdirSync(dirname(filePath), { recursive: true });
  writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n', 'utf8');
}

export function nowIso() {
  return new Date().toISOString();
}

export function loadWorkItems(projectRoot) {
  const { workItemsPath } = resolvePaths(projectRoot);
  const data = readJson(workItemsPath);
  if (!data) {
    throw new Error(`work-items.json not found at ${workItemsPath}`);
  }
  return data;
}

export function saveWorkItems(data, projectRoot) {
  const { workItemsPath } = resolvePaths(projectRoot);
  writeJson(workItemsPath, data);
}

export function loadClaims(projectRoot) {
  const { claimsPath } = resolvePaths(projectRoot);
  return readJson(claimsPath) || { claims: {}, session_id: null, started_at: null };
}

export function saveClaims(claims, projectRoot) {
  const { claimsDir, claimsPath } = resolvePaths(projectRoot);
  mkdirSync(claimsDir, { recursive: true });
  claims.session_id = claims.session_id || `session-${Date.now()}`;
  if (!claims.started_at) claims.started_at = nowIso();
  writeJson(claimsPath, claims);
}

export function globToRegex(glob) {
  const normalizedGlob = glob.replace(/\\/g, '/');
  let regex = '';
  let i = 0;
  while (i < normalizedGlob.length) {
    const ch = normalizedGlob[i];
    if (ch === '*' && normalizedGlob[i + 1] === '*') {
      regex += '.*';
      i += 2;
      if (normalizedGlob[i] === '/') i += 1;
    } else if (ch === '*') {
      regex += '[^/]*';
      i += 1;
    } else if ('.+^${}()|[]\\?'.includes(ch)) {
      regex += '\\' + ch;
      i += 1;
    } else {
      regex += ch;
      i += 1;
    }
  }
  return new RegExp(`^${regex}$`);
}

export function pathMatchesGlob(filePath, glob) {
  const normalized = filePath.replace(/\\/g, '/').replace(/^\.\//, '');
  return globToRegex(glob).test(normalized);
}

export function pathMatchesAnyGlob(filePath, globs) {
  return (globs || []).some((g) => pathMatchesGlob(filePath, g));
}

export function globsOverlap(globsA, globsB) {
  const aList = globsA || [];
  const bList = globsB || [];
  return aList.filter((g) =>
    bList.some((cg) => {
      const gBase = g.endsWith('/**') ? g.slice(0, -3) : g;
      const cgBase = cg.endsWith('/**') ? cg.slice(0, -3) : cg;
      return (
        g === cg ||
        g === cgBase ||
        cg === gBase ||
        g.startsWith(cgBase + '/') ||
        cg.startsWith(gBase + '/')
      );
    })
  );
}

export function getActiveClaims(claims) {
  return Object.entries(claims?.claims || {}).filter(
    ([, claim]) => claim.status === 'claimed' || claim.status === 'in_progress'
  );
}

export function checkWriteGlobConflicts(item, claims, allItems, excludeItemId = null) {
  const conflicts = [];
  const itemGlobs = item.scope?.write_globs || [];

  for (const [claimId, claim] of getActiveClaims(claims)) {
    if (claimId === excludeItemId) continue;
    const claimItem = allItems.find((i) => i.id === claimId);
    if (!claimItem) continue;

    const overlapping = globsOverlap(itemGlobs, claimItem.scope?.write_globs || []);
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

export function isItemUnblocked(item, items) {
  if (!item.depends_on || item.depends_on.length === 0) return true;
  return item.depends_on.every((depId) => {
    const dep = items.find((i) => i.id === depId);
    return Boolean(dep && dep.status === 'done');
  });
}

export function getSafeAutoStartCandidates(items) {
  return items
    .filter(
      (i) =>
        i.auto_start &&
        i.status === 'todo' &&
        isItemUnblocked(i, items) &&
        i.authority === 'agent' &&
        (i.risk_tier === 'low' || i.risk_tier === 'medium')
    )
    .sort((a, b) => a.order - b.order);
}

export function renderDashboardMarkdown(data, claims) {
  const items = [...data.items].sort((a, b) => a.order - b.order);
  const lines = [
    '# TaskForge-AI Governance Dashboard',
    '',
    `Generated: ${nowIso()}`,
    `Project: ${data.project} v${data.version}`,
    `Integrator: ${data.integrator || 'None designated'}`,
    '',
  ];

  const byStatus = {};
  for (const item of items) {
    byStatus[item.status] = (byStatus[item.status] || 0) + 1;
  }

  lines.push('## Summary', '');
  for (const [status, count] of Object.entries(byStatus)) {
    lines.push(`- ${status}: ${count}`);
  }
  lines.push('');

  lines.push(
    '## Work Items',
    '',
    '| ID | Title | Phase | Priority | Risk | Status | Owner | Auto-Start |',
    '|----|-------|-------|----------|------|--------|-------|------------|'
  );
  for (const item of items) {
    lines.push(
      `| ${item.id} | ${item.title} | ${item.phase} | ${item.priority} | ${item.risk_tier} | ${item.status} | ${item.owner || '—'} | ${item.auto_start ? 'yes' : 'no'} |`
    );
  }
  lines.push('');

  const activeClaims = getActiveClaims(claims);
  if (activeClaims.length > 0) {
    lines.push(
      '## Active Claims',
      '',
      '| Item | Claimed By | Claimed At | Status |',
      '|------|------------|------------|--------|'
    );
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
    lines.push('## Blocked Items', '');
    for (const item of blocked) {
      lines.push(`- ${item.id}: ${item.title}`);
    }
    lines.push('');
  }

  const nextAuto = getSafeAutoStartCandidates(items);
  if (nextAuto.length > 0) {
    lines.push('## Next Auto-Start Items (safe to claim)', '');
    for (const item of nextAuto) {
      lines.push(`- ${item.id}: ${item.title} (${item.priority}, ${item.risk_tier})`);
    }
    lines.push('');
  }

  return lines.join('\n') + '\n';
}

export function renderSessionMarkdown(data, claims) {
  const items = data.items;
  const activeClaims = getActiveClaims(claims);
  const lines = [
    '# TaskForge-AI Session Dashboard',
    '',
    `Session: ${claims.session_id || 'none'}`,
    `Started: ${claims.started_at || 'none'}`,
    `Generated: ${nowIso()}`,
    '',
  ];

  if (activeClaims.length > 0) {
    lines.push('## Active Claims', '');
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
    lines.push('## Active Claims: None', '');
  }

  const nextAuto = getSafeAutoStartCandidates(items);
  if (nextAuto.length > 0) {
    lines.push('## Next Auto-Start Items', '');
    for (const item of nextAuto) {
      lines.push(`- ${item.id}: ${item.title} (${item.priority}, ${item.risk_tier})`);
    }
    lines.push('');
  }

  return lines.join('\n') + '\n';
}
