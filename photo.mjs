import {buildIndex, findMatches, photoLetter} from './match.mjs';
import {photoSamples, rankImages} from './visual-match.mjs?v=5';
const el = id => document.getElementById(id);
const canvas = el('canvas');
const ctx = canvas.getContext('2d');
let source, crop, start, bank, worker;
let generation = 0;
let visualIndex, searchVersion = 0;
function clearSearch() {
  searchVersion++;
  el('results').replaceChildren();
  el('status').textContent = '';
}
el('category').onchange = clearSearch;

function draw() {
  ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
  if (crop) {
    ctx.strokeStyle = '#ff6d00';
    ctx.lineWidth = Math.max(3, canvas.width / 160);
    ctx.strokeRect(crop.left, crop.top, crop.width, crop.height);
  }
}
function point(event) {
  const rect = canvas.getBoundingClientRect();
  return [Math.max(0, Math.min(canvas.width, (event.clientX - rect.left) * canvas.width / rect.width)),
    Math.max(0, Math.min(canvas.height, (event.clientY - rect.top) * canvas.height / rect.height))];
}
canvas.onpointerdown = event => {
  clearSearch();
  start = point(event);
  canvas.setPointerCapture(event.pointerId);
};
canvas.onpointermove = event => {
  if (!start) return;
  const [x,y] = point(event);
  crop = {left: Math.min(start[0], x), top: Math.min(start[1], y), width: Math.abs(x-start[0]), height: Math.abs(y-start[1])};
  draw();
};
canvas.onpointercancel = canvas.onpointerup = () => {
  start = null;
  if (crop && Math.min(crop.width, crop.height) < 8) crop = null;
  draw();
};
el('reset').onclick = () => { clearSearch(); crop = null; draw(); };
async function selectImage(event) {
  const file = event.target.files[0];
  if (!file) return;
  const version = ++generation;
  searchVersion++;
  el('preview').hidden = true;
  el('query').value = '';
  el('results').replaceChildren();
  el('status').textContent = '';
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    if (version !== generation) return;
    source = image;
    const scale = Math.min(1, 2400 / Math.max(image.width, image.height));
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    crop = null;
    draw();
    el('preview').hidden = false;
  } catch {
    el('status').textContent = '无法读取图片，请选择 JPEG 或 PNG。';
  } finally {
    URL.revokeObjectURL(url);
    event.target.value = '';
  }
}
el('album').onchange = el('camera').onchange = selectImage;

function add(parent, tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  parent.append(node);
  return node;
}
function showImage(parent, file, label) {
  const img = add(parent, 'img', '');
  img.src = './img/' + file;
  img.alt = label;
}
function renderQuestion(parent, q, query, open = false) {
  const card = add(parent, 'details', '');
  card.open = open;
  add(card, 'summary', q.section + ' · ' + q.stem);
  for (const file of [...q.stem_imgs, ...q.opt_imgs]) showImage(card, file, '原题配图');
  const answer = q.options?.[q.answer];
  const letter = photoLetter(query, answer);
  add(card, 'strong', (letter ? '照片选项 ' + letter : '题库原序 ' + q.answer) + (answer ? ' · ' + answer : ''));
  const answerFile = q.opt_split?.['ABCDE'.indexOf(q.answer)];
  if (answerFile) showImage(card, answerFile, '正确选项图');
  add(card, 'p', q.jiexi || '暂无解析');
  for (const file of q.jiexi_imgs) showImage(card, file, '解析配图');
}
async function jsonFile(file) {
  const response = await fetch(file);
  if (!response.ok) throw Error(file);
  return response.json();
}
function loadBank() {
  return bank ??= jsonFile('./questions.json').then(buildIndex).catch(error => {
    bank = null;
    throw error;
  });
}
async function search() {
  const ticket = ++searchVersion;
  const query = el('query').value.trim();
  el('results').replaceChildren();
  try {
    const matches = findMatches(await loadBank(), query);
    if (ticket !== searchVersion || el('query').value.trim() !== query) return;
    el('status').textContent = matches.length ? '请核对候选原题的问法和数字，点开查看答案。' : '未找到可靠匹配，请补充题干或选项。';
    for (const {q} of matches) renderQuestion(el('results'), q, query);
  } catch {
    if (ticket !== searchVersion) return;
    el('status').textContent = '题库加载失败，请重新搜索。';
  }
}
el('search').onclick = search;
el('visual').onclick = async () => {
  const ticket = ++searchVersion;
  const results = el('results');
  results.replaceChildren();
  el('status').textContent = '正在比对题图…';
  try {
    const area = crop || {left:0, top:0, width:canvas.width, height:canvas.height};
    const small = document.createElement('canvas');
    const scale = Math.min(1, 800 / Math.max(area.width, area.height));
    small.width = Math.max(1, Math.round(area.width * scale));
    small.height = Math.max(1, Math.round(area.height * scale));
    const context = small.getContext('2d');
    const sx = source.width / canvas.width, sy = source.height / canvas.height;
    context.fillStyle = 'white';
    context.fillRect(0, 0, small.width, small.height);
    context.drawImage(source, area.left*sx, area.top*sy, area.width*sx, area.height*sy, 0, 0, small.width, small.height);
    const rgba = context.getImageData(0, 0, small.width, small.height).data;
    const gray = new Uint8ClampedArray(small.width * small.height);
    for (let i = 0; i < gray.length; i++) gray[i] = .299*rgba[4*i] + .587*rgba[4*i+1] + .114*rgba[4*i+2];
    visualIndex ??= jsonFile('./image-index.json?v=4').catch(error => { visualIndex = null; throw error; });
    const [records, questions] = await Promise.all([visualIndex, loadBank()]);
    if (ticket !== searchVersion) return;
    const allowed = new Set(questions.filter(({q}) => q.section === el('category').value).map(({q}) => q.id));
    const scoped = records.map(([file, ids, ...features]) =>
      [file, ids.filter(id => allowed.has(id)), ...features]).filter(record => record[1].length);
    const matches = rankImages(photoSamples(gray, small.width, small.height), scoped);
    const preview = add(results, 'figure', '');
    add(preview, 'figcaption', '本次比对区域 · ' + el('category').value);
    small.style.maxHeight = '110px';
    preview.append(small);
    el('status').textContent = matches.length ? '请选择与照片一致的原图，核对后查看答案。' : '未找到相近题图，请重新框选或改用文字搜索。';
    const grid = add(results, 'div', '');
    grid.className = 'candidates';
    const selected = add(results, 'div', '');
    for (const [i, match] of matches.entries()) {
      const button = add(grid, 'button', '候选 ' + (i+1));
      showImage(button, match.file, '候选原图 ' + (i+1));
      if (match.file.startsWith('opt/')) add(button, 'small', '匹配到选项图，点开看答案');
      button.onclick = () => {
        selected.replaceChildren();
        if (match.ids.length > 1) add(selected, 'p', '这些小题共用该图，请按问句选择。');
        for (const {q} of questions.filter(({q}) => match.ids.includes(q.id))) {
          renderQuestion(selected, q, '', match.ids.length === 1);
        }
      };
    }
  } catch {
    if (ticket === searchVersion) el('status').textContent = '题图加载失败，请重试。';
  }
};
el('read').onclick = async () => {
  const ticket = ++searchVersion;
  const version = generation;
  el('read').disabled = true;
  el('status').textContent = '正在加载中文识别资源…';
  try {
    const area = crop || {left:0, top:0, width:canvas.width, height:canvas.height};
    const image = document.createElement('canvas');
    image.width = Math.round(area.width);
    image.height = Math.round(area.height);
    image.getContext('2d').drawImage(source, area.left * source.width / canvas.width,
      area.top * source.height / canvas.height, area.width * source.width / canvas.width,
      area.height * source.height / canvas.height, 0, 0, image.width, image.height);
    if (!worker) {
      const {default: ocr} = await import('https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.esm.min.js');
      worker = await ocr.createWorker('chi_sim+eng', 1);
    }
    if (ticket !== searchVersion) return;
    el('status').textContent = '正在识别题目…';
    const {data} = await worker.recognize(image);
    if (version !== generation || ticket !== searchVersion) return;
    el('query').value = data.text;
    await search();
  } catch {
    if (version === generation && ticket === searchVersion) el('status').textContent = '图片识别失败，请检查网络后重试，或粘贴题干搜索。';
  } finally {
    el('read').disabled = false;
  }
};
