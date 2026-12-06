import { readFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import test from 'node:test';

import { generateMesh, triangulate } from './docs/mesh.mjs';

const presets = JSON.parse(await readFile(new URL('./docs/presets.json', import.meta.url), 'utf8'));
const fixtures = [
  ...Object.values(presets),
  { ...presets.rectangle, label:'Decimal spacing', spacing:.3 },
  { ...presets.concave, label:'Coarse concave spacing', spacing:2 },
  { ...presets.rectangle, label:'Interior hole', holes:[[[2,2],[4,2],[4,4],[2,4]]] },
];
const python = spawnSync(process.env.MODELER_PYTHON || 'python', ['mesh_reference.py'], {
  input:JSON.stringify(fixtures), encoding:'utf8',
});
assert.equal(python.status, 0, python.stderr || String(python.error));
const reference = JSON.parse(python.stdout);

function normalized(mesh) {
  const keys = mesh.coords.map(([x,y]) => `${x.toFixed(8)},${y.toFixed(8)}`);
  assert.equal(new Set(keys).size, keys.length);
  return keys.map((key,index) => {
    const [degree,...neighbors] = mesh.connection_map[index];
    assert.equal(neighbors.length, 4);
    assert.ok(neighbors.slice(degree).every(id => id === 0));
    return [key, neighbors.slice(0,degree).map(id => keys[id-1]).sort(), mesh.forces[index], mesh.restrs[index]];
  }).sort(([a],[b]) => a.localeCompare(b));
}

for (const [index, fixture] of fixtures.entries()) {
  test(fixture.label + ' matches Python node coordinates, connectivity and triangles', () => {
    const regions = fixture.rings.map(outline => ({outline,holes:fixture.holes}));
    const mesh = generateMesh(regions,fixture.spacing);
    assert.deepEqual(normalized(mesh), normalized(reference[index].mesh));
    assert.deepEqual(fixture.rings.map(triangulate), reference[index].triangles);
  });
}

test('invalid and excessive spacing is rejected', () => {
  const regions = presets.rectangle.rings.map(outline => ({outline}));
  for (const value of [0,-1,NaN,Infinity]) assert.throws(() => generateMesh(regions,value), /finite spacing/);
  assert.throws(() => generateMesh(regions,1e-8), /100,000/);
});
