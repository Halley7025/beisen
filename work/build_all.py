# -*- coding: utf-8 -*-
"""一键重建：覆盖定稿 → 规范化 → 合并 → OCR清理 → 内联数据 → 验收 → 说明文档"""
import os, re, io, json, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
PY = sys.executable


def run(script, *args):
    r = subprocess.run([PY, os.path.join(W, script)] + list(args),
                       capture_output=True, text=True, encoding='utf-8')
    print('---', script, ' '.join(args))
    print((r.stdout or '').strip()[-1500:])
    if r.returncode:
        print((r.stderr or '').strip()[-800:])
        raise SystemExit('失败: ' + script)


run('manual_overrides.py')
run('normalize.py')
run('merge_check.py', '--write')
run('clean_ocr.py', '--write')

# 内联数据写入 index.html（若已存在则替换）
html = os.path.join(ROOT, 'index.html')
s = io.open(html, encoding='utf-8').read()
data = io.open(os.path.join(ROOT, 'questions.json'), encoding='utf-8').read()
block = '<script id="qs-inline">window.__QS__=' + data.replace('</', '<\\/') + ';</script>'
if 'id="qs-inline"' in s:
    s = re.sub(r'<script id="qs-inline">.*?</script>', lambda m: block, s, flags=re.S)
else:
    i = s.find('<script>\nlet QS')
    s = s[:i] + block + '\n' + s[i:]
io.open(html, 'w', encoding='utf-8', newline='').write(s)
print('--- 内联数据已更新，index.html %.1f KB' % (len(s.encode('utf-8')) / 1024))

run('verify_final.py')
run('report.py')
print('全部完成')
