# -*- coding: utf-8 -*-
"""合并 249 条解析并做硬性校验"""
import json, os, re, sys, glob

BASE = r'C:/Users/Administrator/Desktop/beisen-tiku-main'
ROOT = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版'
W = os.path.join(ROOT, 'work')

orig = json.loads(open(os.path.join(BASE, 'questions.json'), 'rb').read().decode('utf-8'))
target_ids = [q['id'] for q in orig if len((q.get('jiexi') or '').strip()) < 15]
ans = {q['id']: q['answer'] for q in orig}

merged = {}
dups = []
for p in sorted(glob.glob(os.path.join(W, 'out_*.json'))):
    try:
        obj = json.loads(open(p, 'rb').read().decode('utf-8-sig'))
    except Exception as e:
        print('[FATAL] JSON 解析失败', p, e); sys.exit(1)
    for k, v in obj.items():
        k = str(k).strip()
        if k in merged:
            dups.append((k, p))
        merged[k] = v

problems = {'missing': [], 'bad_answer_tag': [], 'answer_mismatch': [], 'too_short': [],
            'forbidden': [], 'not_str': [], 'dup': dups}

for i in target_ids:
    k = str(i)
    if k not in merged:
        problems['missing'].append(i); continue
    t = merged[k]
    if not isinstance(t, str):
        problems['not_str'].append(i); continue
    t = t.strip()
    tags = re.findall(r'【答案】\s*([A-E])', t)
    if len(tags) != 1:
        problems['bad_answer_tag'].append((i, tags)); continue
    if tags[0] != ans[i]:
        problems['answer_mismatch'].append((i, tags[0], ans[i]))
    if len(t) < 100:
        problems['too_short'].append((i, len(t)))
    if re.search(r'[*#`]|\*\*|\t|\n\n', t) or '"' in t:
        problems['forbidden'].append(i)

extra = [k for k in merged if int(k) not in ans]

print('目标条数', len(target_ids), '合并条数', len(merged))
for k, v in problems.items():
    if v:
        print('!!', k, len(v), v[:8])
if not any(problems.values()) and not extra:
    print('校验通过')
print('多余键', extra[:10])

if '--write' in sys.argv and not problems['missing'] and not problems['bad_answer_tag']:
    out = []
    for q in orig:
        q = dict(q)
        k = str(q['id'])
        if k in merged:
            q['jiexi'] = merged[k].strip()
            q['jiexi_imgs'] = q.get('jiexi_imgs') or []
        out.append(q)
    json.dump(out, open(os.path.join(ROOT, 'questions.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('已写入 questions.json')
