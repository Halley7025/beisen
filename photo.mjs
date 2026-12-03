import {buildIndex, findMatches, photoLetter} from './match.mjs';
const el = id => document.getElementById(id);
const canvas = el('canvas');
const ctx = canvas.getContext('2d');
let source, crop, start, bank, worker;
let generation = 0;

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
el('reset').onclick = () => { crop = null; draw(); };
async function selectImage(event) {
  const file = event.target.files[0];
  if (!file) return;
  const version = ++generation;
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
async function search() {
  const query = el('query').value.trim();
  el('results').replaceChildren();
  try {
    bank ??= fetch('./questions.json').then(async response => {
      if (!response.ok) throw Error();
      return buildIndex(await response.json());
    });
    const matches = findMatches(await bank, query);
    if (el('query').value.trim() !== query) return;
    el('status').textContent = matches.length ? '请核对候选原题的问法和数字，点开查看答案。' : '未找到可靠匹配，请补充题干或选项。';
    for (const {q} of matches) {
      const card = add(el('results'), 'details', '');
      add(card, 'summary', q.section + ' · ' + q.stem);
      for (const file of q.stem_imgs || []) {
        const img = add(card, 'img', '');
        img.src = './img/' + file;
        img.alt = '原题配图';
        img.style.maxWidth = '100%';
      }
      const answer = q.options?.[q.answer];
      const letter = photoLetter(query, answer);
      add(card, 'strong', (letter ? '照片选项 ' + letter : '题库原序 ' + q.answer) + (answer ? ' · ' + answer : ''));
      add(card, 'p', q.jiexi || '暂无解析');
    }
  } catch {
    bank = null;
    el('status').textContent = '题库加载失败，请重新搜索。';
  }
}
el('search').onclick = search;
el('read').onclick = async () => {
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
    el('status').textContent = '正在识别题目…';
    const {data} = await worker.recognize(image);
    if (version !== generation) return;
    el('query').value = data.text;
    await search();
  } catch {
    if (version === generation) el('status').textContent = '图片识别失败，请检查网络后重试，或粘贴题干搜索。';
  } finally {
    el('read').disabled = false;
  }
};
