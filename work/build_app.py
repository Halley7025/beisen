# -*- coding: utf-8 -*-
"""把 questions.json 内联进 app_template.html，产出 index.html（单文件、双击即可用）"""
import io, json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(BASE, 'work', 'app_template.html')
QP = os.path.join(BASE, 'questions.json')
OUT = os.path.join(BASE, 'index.html')

tpl = io.open(TPL, encoding='utf-8').read()
qs = json.load(io.open(QP, encoding='utf-8'))
payload = json.dumps(qs, ensure_ascii=False, separators=(',', ':'))
assert '__QS_JSON__' in tpl
html = tpl.replace('__QS_JSON__', payload)
io.open(OUT, 'w', encoding='utf-8').write(html)

print('index.html 生成完成：%d 题，%.1f MB' % (len(qs), os.path.getsize(OUT) / 1048576))
