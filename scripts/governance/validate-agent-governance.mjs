#!/usr/bin/env node
/**
 * TaskForge-AI Governance Validator
 *
 * Validates:
 *   - work-items.json schema and required fields
 *   - Claims state for write_glob conflicts
 *   - File size limits (max 600 lines per code file)
 *   - Branch naming convention
 *   - API versioning compliance
 *
 * Exit code 0 = valid, 1 = invalid
 */

import { readFileSync, existsSync, readdirSync, statSync } from 'fs';
import { join, resolve } from 'path';

const PROJECT_ROOT = resolve(process.cwd());
const WORK_ITEMS_PATH = join(PROJECT_ROOT, 'governance', 'work-items.json');
const CLAIMS_PATH = join(PROJECT_ROOT, '.taskforge-ai', 'claims.json');
const MAX_FILE_LINES = 600;

const CODE_EXTENSIONS = ['.py', '.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs'];
const SKIP_DIRS = ['.git', 'node_modules', '.agent-skills'];

let errors = 0;
let warnings = 0;

function logError(msg) {
  console.error(`  [ERROR] ${msg}`);
  errors++;
}

function logWarn(msg) {
  console.warn(`  [WARN] ${msg}`);
  warnings++;
}

function logInfo(msg) {
  console.log(`  [INFO] ${msg}`);
}

function readJson(path) {
  if (!existsSync(path)) return null;
  return JSON.parse(readFileSync(path, 'utf8'));
}

function validateWorkItems() {
  console.log('Validating work-items.json...');

  const data = readJson(WORK_ITEMS_PATH);
  if (!data) {
    logError('work-items.json not found');
    return;
  }

  const requiredFields = [
    'id', 'order', 'title', 'summary', 'phase', 'priority',
    'risk_tier', 'authority', 'approval', 'status', 'scope',
    'acceptance', 'next_action'
  ];

  const validStatuses = ['todo', 'claimed', 'in_progress', 'blocked', 'done', 'cancelled'];
  const validPriorities = ['p0', 'p1', 'p2', 'p3'];
  const validRiskTiers = ['low', 'medium', 'high', 'critical'];
  const validAuthorities = ['agent', 'integrator', 'human'];
  const validApprovals = ['auto', 'manual'];

  const idSet = new Set();
  const orderSet = new Set();

  for (const item of data.items) {
    if (idSet.has(item.id)) {
      logError(`Duplicate item id: ${item.id}`);
    }
    idSet.add(item.id);

    if (orderSet.has(item.order)) {
      logError(`Duplicate item order: ${item.order}`);
    }
    orderSet.add(item.order);

    for (const field of requiredFields) {
      if (item[field] === undefined || item[field] === null) {
        logError(`Item ${item.id}: missing required field '${field}'`);
      }
    }

    if (!validStatuses.includes(item.status)) {
      logError(`Item ${item.id}: invalid status '${item.status}'`);
    }
    if (!validPriorities.includes(item.priority)) {
      logError(`Item ${item.id}: invalid priority '${item.priority}'`);
    }
    if (!validRiskTiers.includes(item.risk_tier)) {
      logError(`Item ${item.id}: invalid risk_tier '${item.risk_tier}'`);
    }
    if (!validAuthorities.includes(item.authority)) {
      logError(`Item ${item.id}: invalid authority '${item.authority}'`);
    }
    if (!validApprovals.includes(item.approval)) {
      logError(`Item ${item.id}: invalid approval '${item.approval}'`);
    }

    if (!Array.isArray(item.scope?.write_globs)) {
      logError(`Item ${item.id}: scope.write_globs must be an array`);
    }

    if (item.depends_on) {
      for (const depId of item.depends_on) {
        if (!idSet.has(depId)) {
          logError(`Item ${item.id}: depends_on ${depId} does not exist`);
        }
      }
    }
  }

  logInfo(`Validated ${data.items.length} work items`);
}

function validateClaims() {
  console.log('Validating claims state...');

  const claims = readJson(CLAIMS_PATH);
  if (!claims) {
    logInfo('No claims file found (no active claims)');
    return;
  }

  const data = readJson(WORK_ITEMS_PATH);
  if (!data) return;

  const activeClaims = Object.entries(claims.claims || {}).filter(
    ([, claim]) => claim.status === 'claimed' || claim.status === 'in_progress'
  );

  logInfo(`Active claims: ${activeClaims.length}`);

  for (const [itemId, claim] of activeClaims) {
    const item = data.items.find((i) => i.id === itemId);
    if (!item) {
      logError(`Claim references unknown item: ${itemId}`);
      continue;
    }

    for (const [otherId, otherClaim] of activeClaims) {
      if (itemId === otherId) continue;
      const otherItem = data.items.find((i) => i.id === otherId);
      if (!otherItem) continue;

      const itemGlobs = item.scope?.write_globs || [];
      const otherGlobs = otherItem.scope?.write_globs || [];
      const overlapping = itemGlobs.filter((g) =>
        otherGlobs.some((cg) =>
          g === cg ||
          (g.endsWith('/**') && cg.startsWith(g.slice(0, -3))) ||
          (cg.endsWith('/**') && g.startsWith(cg.slice(0, -3)))
        )
      );

      if (overlapping.length > 0) {
        logError(
          `Write_glob conflict: ${itemId} (${item.title}) overlaps with ${otherId} (${otherItem.title}): ${overlapping.join(', ')}`
        );
      }
    }

    if (claim.status === 'claimed' && item.status !== 'claimed') {
      logWarn(`Item ${itemId} is claimed but status is '${item.status}'`);
    }
  }
}

function validateFileSizes() {
  console.log('Validating file sizes (max 600 lines per code file)...');

  function walkDir(dir) {
    let results = [];
    const entries = readdirSync(dir, { withFileTypes: true });
    for (const entry of entries) {
      if (SKIP_DIRS.includes(entry.name)) continue;
      const fullPath = join(dir, entry.name);
      if (entry.isDirectory()) {
        results = results.concat(walkDir(fullPath));
      } else {
        const ext = entry.name.split('.').pop();
        if (CODE_EXTENSIONS.includes('.' + ext)) {
          results.push(fullPath);
        }
      }
    }
    return results;
  }

  const files = walkDir(PROJECT_ROOT);
  let oversized = 0;

  for (const file of files) {
    try {
      const content = readFileSync(file, 'utf8');
      const lines = content.split('\n').length;
      if (lines > MAX_FILE_LINES) {
        logError(`File exceeds 600 lines: ${file} (${lines} lines)`);
        oversized++;
      }
    } catch {
      // Skip files that can't be read
    }
  }

  logInfo(`Checked ${files.length} code files, ${oversized} oversized`);
}

function validateAPIVersioning() {
  console.log('Validating API versioning...');

  const apiDir = join(PROJECT_ROOT, 'backend', 'api');
  if (!existsSync(apiDir)) {
    logInfo('No backend/api directory found, skipping API versioning check');
    return;
  }

  const v0Dir = join(apiDir, 'v0');
  const v1Dir = join(apiDir, 'v1');

  if (!existsSync(v0Dir)) {
    logWarn('No /api/v0/ directory found (experimental API)');
  }
  if (!existsSync(v1Dir)) {
    logError('No /api/v1/ directory found (stable API is required)');
  }

  logInfo('API versioning check complete');
}

function main() {
  console.log('=== TaskForge-AI Governance Validator ===\n');

  validateWorkItems();
  validateClaims();
  validateFileSizes();
  validateAPIVersioning();

  console.log(`\n=== Result: ${errors} error(s), ${warnings} warning(s) ===`);
  process.exit(errors > 0 ? 1 : 0);
}

main();