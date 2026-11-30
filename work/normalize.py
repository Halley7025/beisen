# -*- coding: utf-8 -*-
"""统一解析段落顺序：把【说明】统一放到【答案】之后（最末段），并清理行尾空白"""
import json, glob, os

W = os.path.dirname(os.path.abspath(__file__))
fix = 0
for p in glob.glob(os.path.join(W, 'out_*.json')):
    d = json.loads(open(p, 'rb').read().decode('utf-8-sig'))
    ch = False
    for k, v in d.items():
        lines = [l.rstrip() for l in v.split('\n') if l.strip()]
        # 资料分析统一使用全角等号，避免同一题型内符号混排
        if ('【列式】' in v or '【取数】' in v):
            lines = [l.replace('=', '＝') for l in lines]
        tag = lambda l: l[:4]
        if any(l.startswith('【说明】') for l in lines):
            note = [l for l in lines if l.startswith('【说明】')]
            rest = [l for l in lines if not l.startswith('【说明】')]
            ans = [l for l in rest if l.startswith('【答案】')]
            body = [l for l in rest if not l.startswith('【答案】')]
            new = body + ans + note
            if new != lines:
                d[k] = '\n'.join(new); ch = True; fix += 1
        elif lines != v.split('\n'):
            d[k] = '\n'.join(lines); ch = True
    if ch:
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('规范化条目', fix)
