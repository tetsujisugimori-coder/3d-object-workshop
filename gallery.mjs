const $ = (id) => document.getElementById(id);
const text = (tag, content) => Object.assign(document.createElement(tag), {textContent: content});
const hrefFor = (area, id) => '#' + area + '/' + encodeURIComponent(id);
let catalog, viewerPromise, selectedWork = '';
function describe(row, record) {
  row.replaceChildren();
  for(const [label, value] of [['分類', record.category], ['版', record.version], ['状態', record.status]]) {
    if(value == null) continue;
    const block = document.createElement('div');
    block.append(text('dt',label),text('dd', String(value)));
    row.append(block);
  }
  for(const {label, text: value} of record.details ?? []) {
    const block = document.createElement('div');
    block.append(text('dt',String(label)),text('dd', String(value)));
    row.append(block);
  }
}
function card(record, area, linked = true) {
  const li = document.createElement('li');
  const label = linked ? text('a', record.title) : text('strong',record.title);
  if(linked) label.href = hrefFor(area, record.id);
  li.append(label,text('p', record.category + ' · ' + (record.status ?? '制作・研究候補')),text('p',record.summary));
  return li;
}
function workList() {
  const category = $('category').value;
  const filter = records => records.filter(x => !category || x.category === category);
  const items = [...filter(catalog.works).map(record=>card(record,'work')),
    ...filter(catalog.candidates??[]).map(record=>card(record,'work',false))];
  $('work-list').replaceChildren(...items);
  $('catalog-status').textContent = items.length ? '展示中 ' + filter(catalog.works).length + ' 件、制作・研究候補 ' + filter(catalog.candidates??[]).length + ' 件。' : '該当する作品はありません。';
}
function displayPath(value) {
  // Only same-directory assets. No traversal, URL schemes, query strings or escapes.
  return typeof value === 'string' && /^assets\/[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_-]+)*\.[a-zA-Z0-9]+$/.test(value) ? './'+value : null;
}
function viewerFallback(reason) {
  window.watchStudy = {status:'error',reason};
  $('view').hidden = true;
  $('load').textContent = '3Dを開始できません。参考画像をご覧ください。';
}
function beginViewer(record) {
  const display = record.display ?? {};
  const model = displayPath(display.model), index = displayPath(display.partIndex), poster = displayPath(display.poster);
  if(poster) { $('poster').src = poster; $('poster').alt = record.title + 'の表示用参考画像'; $('poster').hidden = false; }
  if(!model || !index) { viewerFallback('invalid-display-path'); return; }
  viewerPromise ??= import('./watch-viewer.mjs')
    .then(module => module.startWatchViewer({model,index,expectedParts:display.parts}))
    .catch(() => viewerFallback('viewer-unavailable'));
}
function workSources(record) {
  const rows = [];
  for(const source of record.sources ?? []) {
    try{
      const url = new URL(source.url);
      if(url.protocol!=='https:')continue;
      const anchor=text('a',source.label);anchor.href=url.href;anchor.target='_blank';anchor.rel='noopener noreferrer';
      rows.push(anchor);
    }catch { /* Leave invalid reference unlinked. */ }
  }
  for(const studyId of record.studyIds ?? []) {
    const anchor=text('a','研究記録 '+studyId);anchor.href=hrefFor('research',studyId);rows.push(anchor);
  }
  $('work-sources').replaceChildren(...rows.flatMap((row,i)=>i?[' · ',row]:[row]));
}
function workDetail(id) {
  const r = catalog.works.find(work => work.id === id);
  if(!r) return false;
  $('work-detail').hidden = false;
  // Stage 1 has one reference viewer, so swapping the asset starts a clean scene.
  if(selectedWork && selectedWork!==id){location.reload();return true;}
  if(selectedWork !== id){
    selectedWork = id;
    $('work-id').textContent = 'EXHIBIT / ' + r.id;
    $('work-title').textContent = r.title;
    $('work-summary').textContent = r.summary;
    describe($('work-meta'),r);
    workSources(r);
    beginViewer(r);
  }
  return true;
}
function comparison() {
  $('comparison').replaceChildren(...['compare-left','compare-right'].map(id => {
    const r = catalog.studies.find(study => study.id === $(id).value);
    const node = document.createElement('article');
    node.className = 'compare-card';
    if(!r) { node.append(text('p','事例なし')); return node; }
    const dl = document.createElement('dl');
    describe(dl,r);
    const link = text('a',r.title);
    link.href = hrefFor('research',r.id);
    node.append(text('p',r.id),link,text('p',r.summary),dl);
    return node;
  }));
}
function studyDetail(id) {
  const r = catalog.studies.find(study => study.id === id);
  $('study-detail').hidden = !r;
  if(!r) return;
  const dl = document.createElement('dl');
  dl.className = 'metadata';
  describe(dl,r);
  $('study-detail').replaceChildren(text('h3',r.id + ' · ' + r.title),text('p',r.summary),dl);
}
function route() {
  let [area = '', id = ''] = location.hash.slice(1).split('/');
  try { id = decodeURIComponent(id); } catch { id = ''; }
  const research = area === 'research';
  $('gallery').hidden = research;
  $('research').hidden = !research;
  $('gallery-link').toggleAttribute('aria-current', !research);
  $('research-link').toggleAttribute('aria-current',research);
  $(research?'research-link':'gallery-link').setAttribute('aria-current','page');
  if(!catalog) return;
  if(research) studyDetail(id);
  else {
    const found = workDetail(area==='work'?id:catalog.works[0]?.id);
    $('work-detail').hidden = !found;
    if(area==='work'&&!found) $('catalog-status').textContent = '作品が見つかりません。作品一覧から選択してください。';
    else workList();
  }
  if(research && id) requestAnimationFrame(() => $('study-detail').scrollIntoView({block:'nearest'}));
  if(area==='work' && !$('work-detail').hidden) requestAnimationFrame(() => $('work-detail').scrollIntoView({block:'start'}));
}
window.addEventListener('hashchange', route);
route();
(async () => {
  try {
    const response = await fetch('./data/catalog.json');
    if(!response.ok) throw new Error('not found');
    const data = await response.json();
    if(!Array.isArray(data.works) || !Array.isArray(data.studies)) throw new Error('schema');
    catalog = data;
    for(const category of new Set([...data.works,...(data.candidates??[])].map(record=>record.category))) $('category').add(new Option(category,category));
    $('category').addEventListener('change',workList);
    $('study-list').replaceChildren(...catalog.studies.map(record=>card(record,'research')));
    for(const id of ['compare-left','compare-right']) {
      const picker = $(id);
      for(const r of catalog.studies) picker.add(new Option(r.id + ' ' + r.title,r.id));
      picker.value = id==='compare-left' ? (data.studies.find(r=>r.id==='AI3D-003')??data.studies[0])?.id : data.studies[0]?.id;
      picker.addEventListener('change',comparison);
    }
    comparison();
    $('research-status').textContent = '研究記録 ' + catalog.studies.length + ' 件。';
    route();
  } catch {
    $('catalog-status').textContent = '作品台帳を読み込めません。配布フォルダーの構成を確認してください。';
    $('research-status').textContent = '研究台帳を読み込めません。配布フォルダーの構成を確認してください。';
  }
})();
