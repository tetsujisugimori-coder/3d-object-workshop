import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const $ = (s) => document.querySelector(s);
const statusEl = $('#status');
const telemetryEl = $('#telemetry');
const viewportEl = $('#viewport');
const fallbackImg = $('#fallback-img');
const modelSelect = $('#model-select');
const variantSelect = $('#variant-select');
const partSelect = $('#part-select');
const matModeEl = $('#material-mode');
const bgModeEl = $('#bg-mode');
const cardsEl = $('#model-cards');

const [catalog, crateCompare, yamanakaFit, execLog] = await Promise.all([
  fetch('../data/models-catalog.json').then(r => { if (!r.ok) throw Error('台帳読込失敗'); return r.json(); }),
  fetch('../data/comparison-hobj001.json').then(r => r.ok ? r.json() : null).catch(() => null),
  fetch('../data/yamanaka-fit.json').then(r => r.ok ? r.json() : null).catch(() => null),
  fetch('../data/execution-log.json').then(r => r.ok ? r.json() : null).catch(() => null),
]);

const byId = new Map(catalog.models.map(m => [m.id, m]));
const scene = new THREE.Scene();
const BG_COLORS = { workshop: 0x2a332b, gallery: 0xd9ded8, night: 0x171d26 };
scene.background = new THREE.Color(BG_COLORS.workshop);

const camera = new THREE.PerspectiveCamera(40, 1, 0.02, 60);
let renderer, gl, debugExt;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'default' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.2;
  viewportEl.append(renderer.domElement);
  gl = renderer.getContext();
  debugExt = gl.getExtension('WEBGL_debug_renderer_info');
} catch (err) {
  statusEl.dataset.state = 'error';
  statusEl.textContent = 'WebGL初期化に失敗しました（静止画で確認可能）: ' + err.message;
  throw err;
}

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.55;
controls.minDistance = 0.15;
controls.maxDistance = 12;

scene.add(new THREE.HemisphereLight(0xfff1dc, 0x4c5950, 1.85));
for (const [x, y, z, inten] of [[2.5, 4.0, 3.5, 2.4], [-3.0, 2.5, -2.5, 1.4], [0.0, 3.0, -4.0, 1.1]]) {
  const dl = new THREE.DirectionalLight(0xfff2dc, inten);
  dl.position.set(x, y, z);
  scene.add(dl);
}
const floor = new THREE.Mesh(
  new THREE.CircleGeometry(2.5, 48),
  new THREE.MeshStandardMaterial({ color: 0x4b534a, roughness: 0.92 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.002;
scene.add(floor);
const grid = new THREE.GridHelper(4.0, 16, 0x8f998a, 0x5c665a);
grid.position.y = -0.001;
scene.add(grid);

const clayMat = new THREE.MeshStandardMaterial({ color: 0xd4cfc4, roughness: 0.78, metalness: 0.05 });
const normalMat = new THREE.MeshNormalMaterial();

const loader = new GLTFLoader();
let currentRoot = null;
let currentCenter = new THREE.Vector3(0, 0.4, 0);
let currentRadius = 1.0;
let wireframe = false;
let exploded = false;
let loadSeq = 0;

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function gpuLabel() {
  if (!debugExt) return 'WebGL';
  return gl.getParameter(debugExt.UNMASKED_RENDERER_WEBGL) || 'WebGL';
}

function disposeTree(tree) {
  if (!tree) return;
  tree.traverse(o => {
    if (o.isMesh) {
      o.geometry?.dispose();
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) {
        if (m && m !== clayMat && m !== normalMat) m.dispose();
      }
    }
  });
}

function applyDisplayOptions() {
  if (!currentRoot) return;
  const partFilter = partSelect.value;
  const matMode = matModeEl.value;
  const model = byId.get(modelSelect.value);
  const groups = model?.partGroups || [];

  currentRoot.traverse(o => {
    if (o.isMesh) {
      if (!o.userData.origMat) o.userData.origMat = o.material;
      if (!o.userData.homePos) o.userData.homePos = o.position.clone();

      // Determine belonging group via ancestor name
      let grpName = null;
      let cur = o;
      while (cur && cur !== currentRoot) {
        if (groups.includes(cur.name)) { grpName = cur.name; break; }
        cur = cur.parent;
      }
      o.visible = partFilter === 'ALL' || grpName === partFilter || o.name.startsWith(partFilter);

      let chosen = matMode === 'clay' ? clayMat : matMode === 'normals' ? normalMat : o.userData.origMat;
      o.material = chosen;
      for (const m of (Array.isArray(chosen) ? chosen : [chosen])) {
        if (m) m.wireframe = wireframe;
      }
    }
  });

  // Exploded view offset per part group
  if (groups.length > 0) {
    currentRoot.traverse(o => {
      if (o.isMesh) {
        o.position.copy(o.userData.homePos);
        if (exploded) {
          let gIdx = 0;
          let cur = o;
          while (cur && cur !== currentRoot) {
            const found = groups.indexOf(cur.name);
            if (found >= 0) { gIdx = found; break; }
            cur = cur.parent;
          }
          const ang = gIdx * 1.15;
          const dist = gIdx === 0 ? 0 : 0.14 + (gIdx % 3) * 0.08;
          o.position.x += Math.cos(ang) * dist;
          o.position.z += Math.sin(ang) * dist;
          o.position.y += (gIdx % 2) * 0.04;
        }
      }
    });
  }
  updateTelemetry();
}

function setCameraView(mode) {
  const d = Math.max(0.45, currentRadius * 2.55);
  const c = currentCenter;
  if (mode === 'front') camera.position.set(c.x, c.y + d * 0.08, c.z + d);
  else if (mode === 'back') camera.position.set(c.x, c.y + d * 0.08, c.z - d);
  else if (mode === 'side') camera.position.set(c.x + d, c.y + d * 0.08, c.z);
  else camera.position.set(c.x + d * 0.68, c.y + d * 0.44, c.z + d * 0.72);
  controls.target.copy(c);
  controls.update();
}

function zoomBy(factor) {
  const off = camera.position.clone().sub(controls.target).multiplyScalar(factor);
  if (off.length() >= 0.12 && off.length() <= 14) {
    camera.position.copy(controls.target).add(off);
    controls.update();
  }
}

function updateTelemetry() {
  renderer.render(scene, camera);
  telemetryEl.textContent = `描画呼出: ${renderer.info.render.calls} | 三角形: ${renderer.info.render.triangles.toLocaleString()} | GPU: ${gpuLabel()}`;
}

function renderTabs(model) {
  const v = variantSelect.value;
  const stat = v === 'display' ? model.display : v === 'light' ? model.light : model.v1;
  $('#tab-specs').innerHTML = `
    <table>
      <tr><th>項目</th><th>値</th></tr>
      <tr><td>作品ID / 分類</td><td><code>${esc(model.id)}</code> / ${esc(model.category)}</td></tr>
      <tr><td>選択中の版</td><td><code>${esc(stat.file)}</code> (${v})</td></tr>
      <tr><td>頂点数 / 三角形数</td><td>${stat.vertices.toLocaleString()} / ${stat.triangles.toLocaleString()}</td></tr>
      <tr><td>マテリアル数 / 内蔵画像</td><td>${stat.materials} / ${stat.images}</td></tr>
      <tr><td>ファイル容量 / SHA-256</td><td>${stat.bytes.toLocaleString()} B / <code>${esc(stat.sha256)}</code></td></tr>
      <tr><td>軽量化効果 (v2→light)</td><td>三角形 ${model.triReductionPct}% 減 / 容量 ${model.byteReductionPct}% 減</td></tr>
      <tr><td>Blender正本 (.blend)</td><td><code>${esc(model.blend.file)}</code> (${model.blend.bytes.toLocaleString()} B)</td></tr>
      <tr><td>外形寸法 (X,Y,Z m) / minY</td><td>${stat.extentsM.join(' × ')} m / minY = ${stat.boundsMinM[1]} m</td></tr>
      <tr><td>原点・軸 / 縮尺</td><td>${esc(model.originAxis)} / ${esc(model.scale)}</td></tr>
      <tr><td>制作手法 / 使用AI・ツール</td><td>${esc(model.method)} / ${esc(model.aiTool)}</td></tr>
    </table>`;

  $('#tab-sources').innerHTML = `
    <p><strong>史料適合状況：</strong>${esc(model.historicalStatus)}</p>
    <p><strong>制作上の推定箇所：</strong></p>
    <ul>${model.conjectures.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <p><strong>既知の不具合・制約：</strong></p>
    <ul>${model.knownIssues.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <p><strong>一次出典・博物館資料：</strong></p>
    <ul>${model.sources.map(s => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)}</a></li>`).join('')}</ul>`;

  $('#tab-logs').innerHTML = `
    <p><strong>初版(v1)→修正版(v2)の改善差分：</strong>${esc(model.v1ToV2Diff)}</p>
    <p><strong>実行環境：</strong>${esc(catalog.environment)}</p>
    <p><strong>安全境界：</strong>${esc(catalog.safetyNote)}</p>
    ${execLog ? `<pre>${esc(JSON.stringify(execLog, null, 2))}</pre>` : ''}`;

  $('#tab-qa').innerHTML = `
    <p><strong>メッシュ・座標検証：</strong>法線正常=${stat.normalsValid ? 'PASS' : 'FAIL'} / 外部参照なし=${stat.selfContained ? 'PASS' : 'FAIL'} / 接地minY=${stat.boundsMinM[1]}m</p>
    <div class="angle-grid">
      ${['front', 'side', 'back', 'oblique'].map(ang => `
        <figure>
          <img src="../renders/v2/${esc(model.id)}-${ang}.png" alt="${esc(model.title)} ${ang}">
          <figcaption>${ang === 'front' ? '正面' : ang === 'side' ? '側面' : ang === 'back' ? '背面' : '斜視'} (v2 Cycles)</figcaption>
        </figure>`).join('')}
      <figure>
        <img src="../renders/v1/${esc(model.id)}-v1-oblique.png" alt="${esc(model.title)} v1">
        <figcaption>初版 v1 斜視 (比較用)</figcaption>
      </figure>
    </div>`;
}

async function loadSelected() {
  const seq = ++loadSeq;
  const model = byId.get(modelSelect.value);
  const variant = variantSelect.value;
  if (!model) return;

  for (const btn of cardsEl.querySelectorAll('.card-btn')) {
    btn.classList.toggle('active', btn.dataset.id === model.id);
  }

  // Update part filter dropdown
  partSelect.innerHTML = '<option value="ALL">全部品を表示</option>';
  for (const grp of model.partGroups) {
    partSelect.add(new Option(grp, grp));
  }

  const stat = variant === 'display' ? model.display : variant === 'light' ? model.light : model.v1;
  const relPath = variant === 'v1' ? `../models/v1/${stat.file}` : `../models/v2/${stat.file}`;

  statusEl.dataset.state = 'loading';
  statusEl.textContent = `${model.title} (${variant}) を読み込み中…`;
  fallbackImg.hidden = true;
  renderer.domElement.hidden = false;
  renderTabs(model);

  try {
    const gltf = await loader.loadAsync(relPath);
    if (seq !== loadSeq) { disposeTree(gltf.scene); return; }
    if (currentRoot) { scene.remove(currentRoot); disposeTree(currentRoot); }
    currentRoot = gltf.scene;
    scene.add(currentRoot);

    const box = new THREE.Box3().setFromObject(currentRoot);
    if (box.isEmpty()) throw Error('有効な3D形状がありません');
    currentCenter = box.getCenter(new THREE.Vector3());
    currentRadius = box.getSize(new THREE.Vector3()).length() * 0.5;
    setCameraView('oblique');
    applyDisplayOptions();
    statusEl.dataset.state = 'ready';
    statusEl.textContent = `表示中: ${model.title}｜${stat.triangles.toLocaleString()}三角形・${(stat.bytes / 1024).toFixed(1)} KiB`;
  } catch (err) {
    if (seq !== loadSeq) return;
    if (currentRoot) { scene.remove(currentRoot); disposeTree(currentRoot); currentRoot = null; }
    renderer.domElement.hidden = true;
    fallbackImg.src = `../renders/v2/${model.id}-thumb.png`;
    fallbackImg.hidden = false;
    statusEl.dataset.state = 'error';
    statusEl.textContent = `3Dモデル読込失敗（代替静止画を表示中）: ${err.message}`;
  }
}

// Populate model cards & dropdown
for (const m of catalog.models) {
  modelSelect.add(new Option(`${m.id}｜${m.title}`, m.id));
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'card-btn';
  btn.dataset.id = m.id;
  btn.innerHTML = `<img src="../renders/v2/${esc(m.id)}-thumb.png" alt="${esc(m.title)}"><strong>${esc(m.title)}</strong><span>${esc(m.category)} · ${m.display.triangles.toLocaleString()}→${m.light.triangles.toLocaleString()}▽</span>`;
  btn.onclick = () => { modelSelect.value = m.id; loadSelected(); };
  cardsEl.append(btn);
}

// Render Crate comparison table
if (crateCompare) {
  const rows = [
    ['既存工房 HOBJ-001 (通常)', crateCompare.existing_HOBJ001_display],
    ['既存工房 HOBJ-001 (軽量)', crateCompare.existing_HOBJ001_light],
    ['Antigravity 初版 v1', crateCompare.antigravity_v1],
    ['Antigravity 修正版 v2 (通常)', crateCompare.antigravity_v2_display],
    ['Antigravity 修正版 v2 (軽量)', crateCompare.antigravity_v2_light],
  ].filter(r => r[1]);
  $('#crate-compare-table').innerHTML = `<table><thead><tr><th>モデル</th><th>三角形数</th><th>容量 (B)</th><th>内蔵画像</th><th>寸法 (m)</th><th>minY</th></tr></thead><tbody>${rows.map(([label, d]) => `<tr><td>${esc(label)}</td><td>${d.triangles.toLocaleString()}</td><td>${d.bytes.toLocaleString()}</td><td>${d.images}</td><td>${d.extentsM.join(' × ')}</td><td>${d.boundsMinM[1]} m</td></tr>`).join('')}</tbody></table>`;
}

// Render Yamanaka compatibility table
if (yamanakaFit) {
  $('#yamanaka-table').innerHTML = `<table><thead><tr><th>候補場面</th><th>R7施設ID</th><th>対象資産</th><th>総軽量▽</th><th>総容量</th><th>軒高余裕 / 地盤注記</th><th>史料区分</th></tr></thead><tbody>${yamanakaFit.scenarios.map(s => `<tr><td>${esc(s.name)}</td><td><code>${esc(s.facilityId)}</code></td><td>${s.assets.map(a => `<code>${esc(a)}</code>`).join(', ')}</td><td>${s.totalLightTriangles.toLocaleString()}</td><td>${(s.totalLightBytes / 1024).toFixed(1)} KiB</td><td>${s.eavesClearanceBudgetM ? `軒高${s.eavesClearanceBudgetM}m内収容` : `屋外DEM高低差 ${s.demGroundSlopeRangeM}m (要整地評価)`}</td><td>${esc(s.historicalBasis)}</td></tr>`).join('')}</tbody></table>`;
}

// Events
modelSelect.onchange = loadSelected;
variantSelect.onchange = loadSelected;
partSelect.onchange = applyDisplayOptions;
matModeEl.onchange = applyDisplayOptions;
bgModeEl.onchange = () => { scene.background = new THREE.Color(BG_COLORS[bgModeEl.value] ?? BG_COLORS.workshop); updateTelemetry(); };
$('#wireframe-btn').onclick = (e) => { wireframe = !wireframe; e.currentTarget.setAttribute('aria-pressed', String(wireframe)); applyDisplayOptions(); };
$('#explode-btn').onclick = (e) => { exploded = !exploded; e.currentTarget.setAttribute('aria-pressed', String(exploded)); applyDisplayOptions(); };
document.querySelectorAll('[data-cam]').forEach(b => { b.onclick = () => { setCameraView(b.dataset.cam); updateTelemetry(); }; });
$('#reset-cam').onclick = () => { setCameraView('oblique'); updateTelemetry(); };
$('#zoom-in').onclick = () => { zoomBy(0.78); updateTelemetry(); };
$('#zoom-out').onclick = () => { zoomBy(1.25); updateTelemetry(); };

document.querySelectorAll('[role="tab"]').forEach(tab => {
  tab.onclick = () => {
    document.querySelectorAll('[role="tab"]').forEach(t => t.setAttribute('aria-selected', String(t === tab)));
    document.querySelectorAll('.tab-panel').forEach(p => { p.hidden = p.id !== 'tab-' + tab.dataset.tab; });
  };
});

function resize() {
  const w = Math.max(240, viewportEl.clientWidth);
  const h = Math.max(240, viewportEl.clientHeight);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
}
new ResizeObserver(resize).observe(viewportEl);
resize();
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });

window.__antExhibit = {
  loadModel: (id, variant = 'display') => { modelSelect.value = id; variantSelect.value = variant; return loadSelected(); },
  setView: (mode) => { setCameraView(mode); updateTelemetry(); },
  setPart: (p) => { partSelect.value = p; applyDisplayOptions(); },
  setWireframe: (on) => { wireframe = on; $('#wireframe-btn').setAttribute('aria-pressed', String(on)); applyDisplayOptions(); },
  setMaterialMode: (m) => { matModeEl.value = m; applyDisplayOptions(); },
  getState: () => ({
    model: modelSelect.value,
    variant: variantSelect.value,
    status: statusEl.dataset.state,
    statusText: statusEl.textContent,
    calls: renderer.info.render.calls,
    triangles: renderer.info.render.triangles,
    gpu: gpuLabel(),
  }),
};

await loadSelected();
