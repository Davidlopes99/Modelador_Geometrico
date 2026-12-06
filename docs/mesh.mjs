export const maxSamples = 100_000;

function insideRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, ay] = ring[j];
    const [bx, by] = ring[i];
    if ((ay > y) !== (by > y) && ax + ((y - ay) * (bx - ax)) / (by - ay) > x) {
      inside = !inside;
    }
  }
  return inside;
}

export function generateMesh(regions, spacing) {
  if (!Number.isFinite(spacing) || spacing <= 0) {
    throw new Error('Enter a finite spacing greater than zero.');
  }
  const coords = [];
  const links = [];
  const ids = new Map();
  let remaining = maxSamples;
  for (const { outline, holes = [] } of regions) {
    if (outline.length < 3 || outline.some(point => point.length !== 2 || !point.every(Number.isFinite))) {
      throw new Error('An outline needs at least three finite XY points.');
    }
    const xs = outline.map(([x]) => x);
    const ys = outline.map(([, y]) => y);
    const left = Math.min(...xs);
    const bottom = Math.min(...ys);
    const width = Math.ceil((Math.max(...xs) - left) / spacing);
    const height = Math.ceil((Math.max(...ys) - bottom) / spacing);
    remaining -= width * height;
    if (!Number.isFinite(remaining) || remaining < 0 || Math.max(width, height) > maxSamples) {
      throw new Error('Increase spacing. The grid can test at most 100,000 positions.');
    }
    if ((width > 1 && left + spacing === left) || (height > 1 && bottom + spacing === bottom)) {
      throw new Error('The spacing is below coordinate precision.');
    }
    const cells = new Map();
    for (let i = 0; i < width; i++) {
      for (let j = 0; j < height; j++) {
        const x = left + i * spacing;
        const y = bottom + j * spacing;
        if (!insideRing(x, y, outline) || holes.some(hole => insideRing(x, y, hole))) continue;
        const key = `${x},${y}`;
        let id = ids.get(key);
        if (id === undefined) {
          id = coords.push([x, y]);
          ids.set(key, id);
          links.push(new Map());
        }
        cells.set(i * height + j, id);
        const previous = [
          [i > 0 ? cells.get((i - 1) * height + j) : undefined, 'west', 'east'],
          [j > 0 ? cells.get(i * height + j - 1) : undefined, 'south', 'north'],
        ];
        for (const [other, direction, reverse] of previous) {
          if (other === undefined || other === id) continue;
          const currentLinks = links[id - 1];
          const otherLinks = links[other - 1];
          if (!currentLinks.has(direction) && !otherLinks.has(reverse)) {
            currentLinks.set(direction, other);
            otherLinks.set(reverse, id);
          }
        }
      }
    }
  }
  return {
    connection_map: links.map(node => [
      node.size, ...Array.from(node.values()).sort((a, b) => b - a), ...Array(4 - node.size).fill(0),
    ]),
    forces: coords.map(() => [0, 0]),
    restrs: coords.map(() => [0, 0]),
    coords,
  };
}
export function triangulate(outline) {
  const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  const active = outline.map((_, i) => i);
  const triangles = [];
  let cursor = 0;
  let rejected = 0;

  while (active.length >= 3) {
    const previous = (cursor + active.length - 1) % active.length;
    const next = (cursor + 1) % active.length;
    const indices = [active[previous], active[cursor], active[next]];
    const [a, b, c] = indices.map(index => outline[index]);
    const ear = cross(a, b, c) > 0 && !active.some(index => {
      if (indices.includes(index)) return false;
      const point = outline[index];
      return cross(a, b, point) >= 0 && cross(b, c, point) >= 0 && cross(c, a, point) >= 0;
    });

    if (ear) {
      triangles.push(indices);
      active.splice(cursor, 1);
      rejected = 0;
    } else {
      cursor++;
      if (++rejected >= active.length) return [];
    }
    cursor %= active.length;
  }
  return triangles;
}

export function parsePolygon(text) {
  const lines = text.trim().split(/\n+/);
  if (lines.length < 3 || lines.length > 48) throw new Error('Use 3 to 48 vertices.');
  const outline = lines.map(line => {
    const columns = line.split(',').map(value => value.trim());
    if (columns.length !== 2 || columns.some(value => !value)) throw new Error('Use one X, Y pair per line.');
    const point = columns.map(Number);
    if (!point.every(value => Number.isFinite(value) && Math.abs(value) <= 100_000)) {
      throw new Error('Use finite coordinates from −100,000 to 100,000.');
    }
    return point;
  });
  if (new Set(outline.map(point => point.join(','))).size !== outline.length) {
    throw new Error('Each vertex must be distinct. The outline closes automatically.');
  }

  const cross = (a,b,c) => (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]);
  const onSegment = (a,b,p) =>
    p[0] >= Math.min(a[0],b[0]) && p[0] <= Math.max(a[0],b[0]) &&
    p[1] >= Math.min(a[1],b[1]) && p[1] <= Math.max(a[1],b[1]);
  function intersects(a,b,c,d) {
    const u = cross(a,b,c), v = cross(a,b,d), w = cross(c,d,a), z = cross(c,d,b);
    return (u === 0 && onSegment(a,b,c)) || (v === 0 && onSegment(a,b,d)) ||
      (w === 0 && onSegment(c,d,a)) || (z === 0 && onSegment(c,d,b)) ||
      (Math.sign(u) * Math.sign(v) < 0 && Math.sign(w) * Math.sign(z) < 0);
  }

  let twiceArea = 0;
  for (let i = 0; i < outline.length; i++) {
    const next = (i + 1) % outline.length;
    const a = outline[i], b = outline[next];
    twiceArea += a[0]*b[1] - a[1]*b[0];
    for (let j = i + 2; j < outline.length; j++) {
      const after = (j + 1) % outline.length;
      if (after !== i && intersects(a,b,outline[j],outline[after])) {
        throw new Error('The polygon edges must not cross or touch each other.');
      }
    }
  }
  if (twiceArea === 0) throw new Error('The polygon must enclose an area.');
  if (twiceArea < 0) outline.reverse();
  if (triangulate(outline).length !== outline.length - 2) {
    throw new Error('Use a simple outline with non-overlapping edges.');
  }
  return outline;
}
