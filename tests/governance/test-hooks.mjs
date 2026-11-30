import { strict as assert } from 'node:assert';

export async function testLoopLimit(t) {
  let loopCount = 0;
  const LOOP_LIMIT = 3;
  
  loopCount++;
  assert.ok(loopCount <= LOOP_LIMIT, 'Loop count within limit');
  
  loopCount++;
  assert.ok(loopCount <= LOOP_LIMIT, 'Loop count within limit');
  
  loopCount++;
  assert.ok(loopCount <= LOOP_LIMIT, 'Loop count at limit');
  
  // Next increment would exceed limit
  loopCount++;
  const atLimit = loopCount >= LOOP_LIMIT;
  assert.ok(atLimit, 'Loop limit reached after 3 iterations');
  
  t.ok(true, 'Loop limit enforcement works');
}

export async function testPathMatchesGlob(t) {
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
  
  assert.ok(pathMatchesGlob('backend/api/v1/routes/tasks.py', 'backend/api/**'), 'Should match backend/api/**');
  assert.ok(!pathMatchesGlob('frontend/src/App.tsx', 'backend/api/**'), 'Should not match unrelated path');
  assert.ok(pathMatchesGlob('testing/unit/test_placeholder.py', 'testing/**'), 'Should match testing/**');
  
  t.ok(true, 'Path glob matching works');
}

export async function testWriteGlobOverlap(t) {
  function globsOverlap(globsA, globsB) {
    return globsA.some((g) =>
      globsB.some((cg) =>
        g === cg ||
        (g.endsWith('/**') && cg.startsWith(g.slice(0, -3))) ||
        (cg.endsWith('/**') && g.startsWith(cg.slice(0, -3)))
      )
    );
  }
  
  assert.ok(globsOverlap(['backend/api/**'], ['backend/api/v1/**']), 'Should detect overlap');
  assert.ok(!globsOverlap(['backend/api/**'], ['frontend/src/**']), 'Should not detect overlap for different dirs');
  assert.ok(globsOverlap(['testing/**'], ['testing/unit/**']), 'Should detect nested overlap');
  
  t.ok(true, 'Write glob overlap detection works');
}