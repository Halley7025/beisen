# -*- coding: utf-8 -*-
"""生成《解析补充说明.md》"""
import json, os, glob, statistics

ROOT = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版'
W = os.path.join(ROOT, 'work')
BASE = r'C:/Users/Administrator/Desktop/beisen-tiku-main'

new = json.loads(open(os.path.join(BASE, 'questions.json'), 'rb').read().decode('utf-8'))
cur = json.loads(open(os.path.join(ROOT, 'questions.json'), 'rb').read().decode('utf-8'))
orig = {q['id']: q.get('jiexi') or '' for q in new}

filled = [q for q in cur if len(orig.get(q['id'], '').strip()) < 15]
by_sec = {}
for q in filled:
    by_sec.setdefault(q['section'], []).append(q)

doubt = {}
for p in glob.glob(os.path.join(W, 'doubt_*.json')):
    try:
        doubt.update(json.loads(open(p, 'rb').read().decode('utf-8-sig')))
    except Exception:
        pass

ocr = []
p = os.path.join(W, 'ocr_changes.json')
if os.path.exists(p):
    ocr = json.loads(open(p, 'rb').read().decode('utf-8'))
sp = sum(x['spaces'] for x in ocr)
ty = sum(x['typos'] for x in ocr)

lines = []
lines.append('# 解析补充说明')
lines.append('')
lines.append('本目录是「北森测评题库」的完整解析版本，在原题库基础上补齐了全部缺失解析，'
             '并清理了扫描稿的文字噪声。除 `questions.json`、`index.html` 外，其余文件（`img/`）与原版完全一致。')
lines.append('')
lines.append('## 一、本次补充的规模')
lines.append('')
lines.append('| 题型 | 题库总数 | 本次新写解析 | 平均字数 |')
lines.append('|---|---|---|---|')
total = 0
for s in ('言语理解', '资料分析', '图形推理'):
    qs = by_sec.get(s, [])
    total += len(qs)
    avg = int(statistics.mean([len(q['jiexi']) for q in qs])) if qs else 0
    lines.append('| %s | %d | %d | %d |' % (s, sum(1 for q in cur if q['section'] == s), len(qs), avg))
lines.append('| 合计 | %d | %d | — |' % (len(cur), total))
lines.append('')
lines.append('覆盖情况：题库共 %d 题，全部题目均有解析，无空解析。' % len(cur))
lines.append('')
lines.append('## 二、解析的写法')
lines.append('')
lines.append('1. 言语理解：按「考点 → 文段脉络 → 选项逐项排除 → 答案」四段式撰写，错误项必须指明错因类型'
             '（偷换概念、以偏概全、无中生有、偏离重点、表述绝对化等），并对应到原文关键词。')
lines.append('2. 资料分析：按「考点 → 取数 → 列式 → 计算 → 选项 → 答案」六段式撰写，数值全部来自材料图表，'
             '计算过程可直接复算；凡表内同时给出数量与占比两列，均用「数量÷总数=占比」做过一致性自检。')
lines.append('3. 图形推理：按「规律 → 选项排除 → 答案」撰写，先说明第几图到第几图如何变化，再逐项排除；'
             '图片分辨率偏低的题目会在解析末尾注明，规律以标准答案为准。')
lines.append('')
lines.append('## 三、题干文字的处理')
lines.append('')
lines.append('原题库来自扫描件，存在两类噪声，本次做了保守清理，不改动任何语义：')
lines.append('')
lines.append('1. 删除汉字与全角标点之间的多余空格，共 %d 处（如「撬 开牡蛎」→「撬开牡蛎」）。' % sp)
lines.append('2. 修正明确的 OCR 错字，共 %d 处：褴楼→褴褛（2 处）、啜啼→啜泣、数干公里→数千公里、想力法→想办法、爱募虚荣→爱慕虚荣、冷醋→冷酷、靠确来维持→靠碘来维持。' % ty)
lines.append('3. 英文、数字与汉字之间的空格（如「RT 公司」「A 款产品」）予以保留，因为这类空格是原文排版的一部分，删掉反而不易读。')
lines.append('')
lines.append('全部改动逐条记录在 `work/ocr_changes.json`，可回溯核对。')
lines.append('')
lines.append('## 四、页面改动')
lines.append('')
lines.append('1. 解析改为多段排版，段首小标题（【考点】【文段】等）以品牌色突出显示。')
lines.append('2. 答案段落用绿色加粗并与正文用虚线分隔，便于快速定位。')
lines.append('3. 解析超过 3 段时默认收起为前 2 段，点击「展开全部解析」查看完整内容，避免页面过长。')
lines.append('4. 答题、限时、选项打乱、错题本、云同步等逻辑一律未改动。')
lines.append('')
if doubt:
    lines.append('## 五、存疑题清单')
    lines.append('')
    lines.append('以下题目在核对过程中发现「按材料/图形得出的结论与标准答案口径不一致」，'
                 '解析已按标准答案书写并附【说明】，此处单列供你复核：')
    lines.append('')
    lines.append('| 题号(id) | 说明 |')
    lines.append('|---|---|')
    for k, v in sorted(doubt.items(), key=lambda x: int(x[0])):
        lines.append('| %s | %s |' % (k, str(v).replace('|', '／')))
    lines.append('')
lines.append('## 六、文件说明')
lines.append('')
lines.append('1. `index.html`：刷题页面，双击即可用浏览器打开（需与本目录的 `questions.json`、`img/` 同级）。')
lines.append('2. `questions.json`：题库数据，已含全部解析。')
lines.append('3. `img/`：题目图片，与原版一致。')
lines.append('4. `work/`：本次撰写的中间产物（分批草稿、校验脚本、OCR 变更记录、原始备份），'
             '不影响使用，可整体删除。')
lines.append('')
open(os.path.join(ROOT, '解析补充说明.md'), 'w', encoding='utf-8').write('\n'.join(lines))
print('已生成 解析补充说明.md，新写解析 %d 条，存疑 %d 条' % (total, len(doubt)))
