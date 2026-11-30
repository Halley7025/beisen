# -*- coding: utf-8 -*-
"""把成品复制到桌面「北森题库-完整解析版」，剔除临时图像目录"""
import os, shutil

SRC = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版'
DST = r'C:/Users/Administrator/Desktop/北森题库-完整解析版'
SKIP_DIR = {'crops', 'zoom', '_up', '__pycache__'}

if os.path.exists(DST):
    shutil.rmtree(DST)
os.makedirs(DST)

# 顶层文件
for name in os.listdir(SRC):
    s = os.path.join(SRC, name)
    d = os.path.join(DST, name)
    if os.path.isdir(s):
        if name == 'work':
            os.makedirs(d)
            for w in os.listdir(s):
                ws, wd = os.path.join(s, w), os.path.join(d, w)
                if w in SKIP_DIR or w.startswith('slice_'):
                    continue
                if os.path.isdir(ws):
                    shutil.copytree(ws, wd)
                else:
                    shutil.copy2(ws, wd)
        else:
            shutil.copytree(s, d)
    else:
        shutil.copy2(s, d)

n = sum(len(f) for _, _, f in os.walk(DST))
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DST) for f in fs)
print('已复制到 %s' % DST)
print('文件数 %d，总大小 %.1f MB' % (n, size / 1024 / 1024))
for name in sorted(os.listdir(DST)):
    print('  -', name)
