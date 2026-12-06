import { generateMesh, parsePolygon, triangulate } from './mesh.mjs';

const byId = id => document.getElementById(id);
const presetInput = byId('preset');
const custom = byId('custom');
const spacingInput = byId('spacing');
const canvas = byId('canvas');
const context = canvas.getContext('2d');
const status = byId('status');
const download = byId('download');
const wire = byId('wire');
const showTriangles = byId('triangles');
let presets;
let scene;
let camera = { yaw: -0.30, pitch: 0.64, zoom: 1 };
let drag;

function render() {
  if (!scene || !context) return;
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const ratio = Math.min(devicePixelRatio || 1, 2);
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);

  const { mesh, outlines, bounds, triangles } = scene;
  const [left, right, bottom, top] = bounds;
  const cx = (left + right) / 2;
  const cy = (bottom + top) / 2;
  const scale = Math.min(width, height) * .88 / Math.hypot(right - left, top - bottom) * camera.zoom;
  const sineYaw = Math.sin(camera.yaw), cosineYaw = Math.cos(camera.yaw);
  const cosinePitch = Math.cos(camera.pitch);
  const project = ([x, y]) => {
    const dx = x - cx, dy = y - cy;
    return [
      width / 2 + scale * (cosineYaw * dx - sineYaw * dy),
      height / 2 - scale * (sineYaw * dx + cosineYaw * dy) * cosinePitch,
    ];
  };
  function trace(ring, close = false) {
    ring.forEach((point, index) => {
      const [x, y] = project(point);
      if (index === 0) context.moveTo(x, y);
      else context.lineTo(x, y);
    });
    if (close) context.closePath();
  }

  context.fillStyle = '#0b141e';
  context.fillRect(0, 0, width, height);
  context.strokeStyle = '#1d3242';
  context.lineWidth = 1;
  context.beginPath();
  const margin = Math.max(right - left, top - bottom) / 3;
  for (let i = 0; i <= 16; i++) {
    const x = left - margin + i * (right - left + 2 * margin) / 16;
    const y = bottom - margin + i * (top - bottom + 2 * margin) / 16;
    trace([[x, bottom - margin], [x, top + margin]]);
    trace([[left - margin, y], [right + margin, y]]);
  }
  context.stroke();

  context.fillStyle = '#123749';
  context.strokeStyle = '#70d4ec';
  context.lineWidth = 2;
  for (const ring of outlines) {
    context.beginPath();
    trace(ring, true);
    context.fill();
    context.stroke();
  }
  if (showTriangles.checked) {
    context.strokeStyle = '#ffc779';
    context.lineWidth = 1;
    context.setLineDash([4, 3]);
    context.beginPath();
    triangles.forEach(ring => trace(ring, true));
    context.stroke();
    context.setLineDash([]);
  }

  if (!wire.checked) return;
  const nodes = mesh.coords.map(project);
  context.strokeStyle = '#568595';
  context.lineWidth = 1;
  context.beginPath();
  mesh.connection_map.forEach(([count, ...neighbors], i) => {
    for (const neighbor of neighbors.slice(0, count)) {
      if (neighbor <= i + 1) continue;
      context.moveTo(...nodes[i]);
      context.lineTo(...nodes[neighbor - 1]);
    }
  });
  context.stroke();
  context.fillStyle = '#a0f5cb';
  const dot = Math.max(1, Math.min(2, scale * .035));
  for (const [x, y] of nodes) context.fillRect(x - dot, y - dot, dot * 2, dot * 2);
}

function buildScene() {
  try {
    const rings = presetInput.value === 'custom'
      ? [parsePolygon(byId('points').value)]
      : presets[presetInput.value].rings;
    const mesh = generateMesh(rings.map(outline => ({ outline })), spacingInput.valueAsNumber);
    const xs = rings.flat().map(point => point[0]);
    const ys = rings.flat().map(point => point[1]);
    scene = {
      mesh, outlines: rings, preset: presetInput.value,
      triangles: rings.flatMap(ring => triangulate(ring).map(triangle => triangle.map(index => ring[index]))),
      bounds: [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)],
    };
    byId('vertices').textContent = mesh.coords.length.toLocaleString('en');
    byId('edges').textContent = (mesh.connection_map.reduce((sum, row) => sum + row[0], 0) / 2).toLocaleString('en');
    byId('faces').textContent = String(rings.length);
    download.disabled = mesh.coords.length === 0;
    status.textContent = mesh.coords.length ? 'Mesh ready to inspect or export.' : 'This grid has no vertices. Try a smaller step.';
    status.classList.remove('error');
    render();
  } catch (error) {
    status.textContent = error.message;
    status.classList.add('error');
  }
}

function zoom(factor) {
  camera.zoom = Math.max(.35, Math.min(6, camera.zoom * factor));
  render();
}
function orbit(dx, dy) {
  camera.yaw += dx;
  camera.pitch = Math.max(-1.43, Math.min(1.43, camera.pitch + dy));
  render();
}

byId('generate-form').addEventListener('submit', event => { event.preventDefault(); buildScene(); });
spacingInput.addEventListener('keydown', event => {
  if (event.key === 'Enter') { event.preventDefault(); buildScene(); }
});
presetInput.addEventListener('change', () => {
  custom.hidden = presetInput.value !== 'custom';
  if (custom.hidden) spacingInput.value = presets[presetInput.value].spacing;
  buildScene();
});
wire.addEventListener('change', render);
showTriangles.addEventListener('change', render);
byId('top').addEventListener('click', () => { camera = { yaw: 0, pitch: 0, zoom: camera.zoom }; render(); });
byId('reset').addEventListener('click', () => { camera = { yaw: -.30, pitch: .64, zoom: 1 }; render(); });
byId('plus').addEventListener('click', () => zoom(1.2));
byId('minus').addEventListener('click', () => zoom(1 / 1.2));
canvas.addEventListener('wheel', event => {
  event.preventDefault();
  zoom(event.deltaY < 0 ? 1.12 : 1 / 1.12);
}, { passive: false });
canvas.addEventListener('pointerdown', event => {
  if (!event.isPrimary) return;
  canvas.focus();
  canvas.setPointerCapture(event.pointerId);
  drag = [event.clientX, event.clientY];
});
canvas.addEventListener('pointermove', event => {
  if (!event.isPrimary || !drag) return;
  orbit((event.clientX - drag[0]) * .008, (event.clientY - drag[1]) * .008);
  drag = [event.clientX, event.clientY];
});
for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
  canvas.addEventListener(event, () => { drag = undefined; });
}
canvas.addEventListener('keydown', event => {
  const directions = { ArrowLeft:[-.1,0], ArrowRight:[.1,0], ArrowUp:[0,-.1], ArrowDown:[0,.1] };
  if (event.key in directions) orbit(...directions[event.key]);
  else if (event.key === '+' || event.key === '=') zoom(1.2);
  else if (event.key === '-') zoom(1 / 1.2);
  else return;
  event.preventDefault();
});
download.addEventListener('click', () => {
  if (!scene?.mesh.coords.length) return;
  const data = new Blob([JSON.stringify(scene.mesh, null, 2) + '\n'], { type: 'application/json' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(data);
  link.download = `${scene.preset}-mesh.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
});
new ResizeObserver(render).observe(canvas);

try {
  const response = await fetch('./presets.json');
  if (!response.ok) throw new Error('Could not load the geometry examples.');
  presets = await response.json();
  for (const [key, preset] of Object.entries(presets)) presetInput.add(new Option(preset.label, key));
  presetInput.add(new Option('Custom polygon', 'custom'));
  spacingInput.value = presets[presetInput.value].spacing;
  buildScene();
} catch {
  status.textContent = 'The geometry examples could not be loaded. Reload the page and try again.';
  status.classList.add('error');
}
