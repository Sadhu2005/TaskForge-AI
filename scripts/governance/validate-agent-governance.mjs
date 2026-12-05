#!/usr/bin/env node
/**
 * TaskForge-AI Governance Validator
 *
 * Validates:
 *   - governance/work-items.json schema, IDs, orders, and two-pass depends_on integrity
 *   - .taskforge-ai/claims.json active claim write_glob conflicts
 *   - Code file size limits (max 600 lines)
 *   - Git branch naming convention (main or <type>/<scope>-<description>)
 *   - Conditional API versioning compliance (when backend/api/ exists)
 *   - LF line-ending compliance for shell scripts, diffs, Dockerfiles, TEMPLATES/, and tasks/
 *
 * Exit code 0 = valid, 1 = invalid
 */

import { execSync } from 'child_process';
import { readFileSync, existsSync, readdirSync } from 'fs';
import { join, extname } from 'path';
import { fileURLToPath } from 'url';
import {
  VALID_STATUSES,
  VALID_PRIORITIES,
  VALID_RISK_TIERS,
  VALID_AUTHORITIES,
  VALID_APPROVALS,
  REQUIRED_ITEM_FIELDS,
  resolvePaths,
  readJson,
  getActiveClaims,
  globsOverlap,
} from './workboard-lib.mjs';

export const MAX_FILE_LINES = 600;
const CODE_EXTENSIONS = new Set(['.py', '.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs']);
const LF_EXTENSIONS = new Set(['.sh', '.diff', '.patch']);
const SKIP_DIRS = new Set([
  '.git',
  'node_modules',
  '.venv',
  'venv',
  '.agent-skills',
  '.worktrees',
  '.tmp',
  'outputs',
  'cache',
  '.pytest_cache',
  '__pycache__',
]);
const BRANCH_PATTERN =
  /^(main|(feature|fix|refactor|docs|test|chore|security)\/[a-z0-9]+-[a-z0-9-]+)$/;

function walkFiles(dir) {
  if (!existsSync(dir)) return [];
  let results = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP_DIRS.has(entry.name)) continue;
    const fullPath = join(dir, entry.name);
    if (entry.isDirectory()) {
      results = results.concat(walkFiles(fullPath));
    } else {
      results.push(fullPath);
    }
  }
  return results;
}

export function validateWorkItems(projectRoot, reporter) {
  const { workItemsPath } = resolvePaths(projectRoot);
  const data = readJson(workItemsPath);
  if (!data || !Array.isArray(data.items)) {
    reporter.error('work-items.json not found or missing items array');
    return;
  }

  const idSet = new Set();
  const orderSet = new Set();

  // Pass 1: collect IDs and validate individual fields
  for (const item of data.items) {
    if (idSet.has(item.id)) reporter.error(`Duplicate item id: ${item.id}`);
    idSet.add(item.id);

    if (orderSet.has(item.order)) reporter.error(`Duplicate item order: ${item.order}`);
    orderSet.add(item.order);

    for (const field of REQUIRED_ITEM_FIELDS) {
      if (item[field] === undefined || item[field] === null) {
        reporter.error(`Item ${item.id}: missing required field '${field}'`);
      }
    }
    if (!VALID_STATUSES.includes(item.status)) reporter.error(`Item ${item.id}: invalid status '${item.status}'`);
    if (!VALID_PRIORITIES.includes(item.priority)) reporter.error(`Item ${item.id}: invalid priority '${item.priority}'`);
    if (!VALID_RISK_TIERS.includes(item.risk_tier)) reporter.error(`Item ${item.id}: invalid risk_tier '${item.risk_tier}'`);
    if (!VALID_AUTHORITIES.includes(item.authority)) reporter.error(`Item ${item.id}: invalid authority '${item.authority}'`);
    if (!VALID_APPROVALS.includes(item.approval)) reporter.error(`Item ${item.id}: invalid approval '${item.approval}'`);
    if (!Array.isArray(item.scope?.write_globs)) reporter.error(`Item ${item.id}: scope.write_globs must be an array`);
  }

  // Pass 2: validate depends_on against complete ID set
  for (const item of data.items) {
    for (const depId of item.depends_on || []) {
      if (!idSet.has(depId)) {
        reporter.error(`Item ${item.id}: depends_on ${depId} does not exist`);
      }
    }
  }

  reporter.info(`Validated ${data.items.length} work items`);
}

export function validateClaims(projectRoot, reporter) {
  const { workItemsPath, claimsPath } = resolvePaths(projectRoot);
  const claims = readJson(claimsPath);
  if (!claims) {
    reporter.info('No claims file found (no active claims)');
    return;
  }
  const data = readJson(workItemsPath);
  if (!data?.items) return;

  const activeClaims = getActiveClaims(claims);
  reporter.info(`Active claims: ${activeClaims.length}`);

  for (let i = 0; i < activeClaims.length; i++) {
    const [itemId, claim] = activeClaims[i];
    const item = data.items.find((x) => x.id === itemId);
    if (!item) {
      reporter.error(`Claim references unknown item: ${itemId}`);
      continue;
    }
    for (let j = i + 1; j < activeClaims.length; j++) {
      const [otherId] = activeClaims[j];
      const otherItem = data.items.find((x) => x.id === otherId);
      if (!otherItem) continue;
      const overlapping = globsOverlap(item.scope?.write_globs, otherItem.scope?.write_globs);
      if (overlapping.length > 0) {
        reporter.error(`Write_glob conflict: ${itemId} overlaps with ${otherId}: ${overlapping.join(', ')}`);
      }
    }
    if (claim.status === 'claimed' && item.status !== 'claimed') {
      reporter.warn(`Item ${itemId} is claimed but status is '${item.status}'`);
    }
  }
}

export function validateFileSizes(projectRoot, reporter) {
  const { root } = resolvePaths(projectRoot);
  const files = walkFiles(root).filter((f) => CODE_EXTENSIONS.has(extname(f)));
  let oversized = 0;

  for (const file of files) {
    const content = readFileSync(file, 'utf8');
    const lines = content.split('\n').length;
    if (lines > MAX_FILE_LINES) {
      reporter.error(`File exceeds ${MAX_FILE_LINES} lines: ${file} (${lines} lines)`);
      oversized += 1;
    }
  }
  reporter.info(`Checked ${files.length} code files, ${oversized} oversized`);
}

export function validateAPIVersioning(projectRoot, reporter) {
  const { root } = resolvePaths(projectRoot);
  const apiDir = join(root, 'backend', 'api');
  if (!existsSync(apiDir)) {
    reporter.info('No backend/api directory found (CLI-first mode), skipping HTTP API versioning check');
    return;
  }
  if (!existsSync(join(apiDir, 'v0'))) reporter.warn('No /api/v0/ directory found (experimental API)');
  if (!existsSync(join(apiDir, 'v1'))) reporter.error('No /api/v1/ directory found (stable API is required)');
  reporter.info('API versioning check complete');
}

export function validateBranchName(projectRoot, reporter, explicitBranch = null) {
  let branch = explicitBranch;
  if (!branch) {
    try {
      branch = execSync('git rev-parse --abbrev-ref HEAD', {
        cwd: resolvePaths(projectRoot).root,
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'ignore'],
      }).trim();
    } catch {
      reporter.info('Not in a git repository; skipping branch name check');
      return;
    }
  }
  if (!branch || branch === 'HEAD') {
    reporter.info('Detached HEAD detected; skipping branch name check');
    return;
  }
  if (!BRANCH_PATTERN.test(branch)) {
    reporter.error(`Branch '${branch}' does not match convention <type>/<scope>-<description>`);
  } else {
    reporter.info(`Branch '${branch}' matches convention`);
  }
}

export function validateLineEndings(projectRoot, reporter) {
  const { root } = resolvePaths(projectRoot);
  const candidates = walkFiles(root).filter((file) => {
    const norm = file.replace(/\\/g, '/');
    const ext = extname(file);
    return (
      LF_EXTENSIONS.has(ext) ||
      norm.includes('/TEMPLATES/') ||
      norm.includes('/tasks/') ||
      norm.endsWith('/Dockerfile') ||
      norm.endsWith('.template')
    );
  });

  let crlfCount = 0;
  for (const file of candidates) {
    const buf = readFileSync(file);
    if (buf.includes('\r\n')) {
      reporter.error(`CRLF line endings detected (must be LF): ${file}`);
      crlfCount += 1;
    }
  }
  reporter.info(`Checked ${candidates.length} LF-sensitive files, ${crlfCount} with CRLF`);
}

export function validateGovernance(projectRoot, options = {}) {
  const errors = [];
  const warnings = [];
  const infos = [];
  const reporter = {
    error: (msg) => {
      errors.push(msg);
      if (!options.silent) console.error(`  [ERROR] ${msg}`);
    },
    warn: (msg) => {
      warnings.push(msg);
      if (!options.silent) console.warn(`  [WARN] ${msg}`);
    },
    info: (msg) => {
      infos.push(msg);
      if (!options.silent) console.log(`  [INFO] ${msg}`);
    },
  };

  if (!options.silent) console.log('=== TaskForge-AI Governance Validator ===\n');
  validateWorkItems(projectRoot, reporter);
  validateClaims(projectRoot, reporter);
  validateFileSizes(projectRoot, reporter);
  validateAPIVersioning(projectRoot, reporter);
  if (!options.skipBranchCheck) {
    validateBranchName(projectRoot, reporter, options.branch || null);
  }
  validateLineEndings(projectRoot, reporter);

  if (!options.silent) {
    console.log(`\n=== Result: ${errors.length} error(s), ${warnings.length} warning(s) ===`);
  }
  return { errors, warnings, infos };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const skipBranchCheck = process.argv.includes('--skip-branch-check');
  const { errors } = validateGovernance(undefined, { skipBranchCheck });
  process.exit(errors.length > 0 ? 1 : 0);
}
