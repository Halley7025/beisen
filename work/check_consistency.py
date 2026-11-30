# -*- coding: utf-8 -*-
"""检查解析正文里“当选”的选项字母是否与标准答案一致"""
import json, glob, re, os

W = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版/work'
sl = {}
for p in glob.glob(os.path.join(W, 'slice_*.json')):
    for q in json.load(open(p, encoding='utf-8')):
        sl[str(q['id'])] = q

issues = []
for p in sorted(glob.glob(os.path.join(W, 'out_*.json'))):
    for k, v in json.loads(open(p, 'rb').read().decode('utf-8-sig')).items():
        k = str(k).strip()
        if k not in sl:
            continue
        ans = sl[k]['answer']
        seg = v.split('【答案】')[0]
        # 最后一个“当选”前面最近的 X项
        last = None
        for m in re.finditer(r'([A-E])项', seg):
            tail = seg[m.end():m.end() + 60]
            if '当选' in tail:
                last = m.group(1)
        if last and last != ans:
            issues.append((k, ans, last, os.path.basename(p)))
        # 答案字母在正文中完全没被正面表述
        if not re.search(r'%s项[^A-E]{0,40}?(当选|吻合|一致|符合|成立|正确)' % ans, seg):
            issues.append((k, ans, 'NO_POSITIVE', os.path.basename(p)))

print('问题条数', len(issues))
for x in issues:
    print(x)
