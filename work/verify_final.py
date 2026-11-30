# -*- coding: utf-8 -*-
"""交付前最终验收：数据完整性 + 解析一致性 + 图片引用 + 渲染格式"""
import json, os, re

ROOT = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版'
q = json.loads(open(os.path.join(ROOT, 'questions.json'), 'rb').read().decode('utf-8'))
OLD = {x['id']: (x.get('jiexi') or '') for x in json.loads(
    open(r'C:/Users/Administrator/Desktop/beisen-tiku-main/questions.json', 'rb').read().decode('utf-8'))}
NEW_IDS = {i for i, v in OLD.items() if len(v.strip()) < 15}

err = []
empty = [x['id'] for x in q if not (x.get('jiexi') or '').strip()]
if empty:
    err.append('空解析 %d 条: %s' % (len(empty), empty[:10]))

for x in q:
    t = x.get('jiexi') or ''
    if x['id'] in NEW_IDS:
        tags = re.findall(r'【答案】\s*([A-E])', t)
        if len(tags) != 1:
            err.append('id=%s 【答案】标记数量=%d' % (x['id'], len(tags)))
        elif tags[0] != x['answer']:
            err.append('id=%s 解析答案 %s ≠ 标准答案 %s' % (x['id'], tags[0], x['answer']))
        if len(t) < 100:
            err.append('id=%s 新写解析过短 %d 字' % (x['id'], len(t)))
    if re.search(r'\*\*|##|`|\t', t):
        err.append('id=%s 含 Markdown 符号' % x['id'])
    for f in (x.get('stem_imgs') or []) + (x.get('opt_imgs') or []) + (x.get('jiexi_imgs') or []):
        if not os.path.exists(os.path.join(ROOT, 'img', f)):
            err.append('id=%s 图片缺失 %s' % (x['id'], f))

js = open(os.path.join(ROOT, 'index.html'), 'rb').read().decode('utf-8')
for token in ('jxBlock', 'jx-toggle', 'jx-ans', "fetch('questions.json')"):
    if token not in js:
        err.append('index.html 缺少关键片段: ' + token)

segs = sum(1 for x in q if '\n' in (x.get('jiexi') or ''))
print('题目总数 %d，平均解析字数 %d，多段解析 %d 条' % (
    len(q), round(sum(len(x['jiexi']) for x in q) / len(q)), segs))
print('图片文件 %d 个' % len(os.listdir(os.path.join(ROOT, 'img'))))
print('questions.json %.1f KB' % (os.path.getsize(os.path.join(ROOT, 'questions.json')) / 1024))
if err:
    print('!! 发现 %d 个问题' % len(err))
    for e in err[:30]:
        print('  -', e)
else:
    print('验收通过：无空解析、无答案冲突、无缺图、无非法字符')
