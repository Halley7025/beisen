# -*- coding: utf-8 -*-
"""OCR 清理：删除汉字/全角标点之间的多余空格，修正白名单错字，并留痕"""
import json, re, os, sys

ROOT = r'D:/编程开发/ai文件/workbudy工作区文件/2026-11-23-16-00-17/北森题库-完整解析版'
P = os.path.join(ROOT, 'questions.json')

CJK = '\u4e00-\u9fa5'
PUNC = '\u3000-\u303f\uff01-\uff0f\uff1a-\uff20\uff3b-\uff40\uff5b-\uff65'
CLS = '[%s%s“”‘’]' % (CJK, PUNC)
SPACE_RE = re.compile('(?<=%s)[ \\t\\u00a0]+(?=%s)' % (CLS, CLS))

TYPO = [
    ('褴楼', '褴褛'),
    ('啜啼', '啜泣'),
    ('数干公里', '数千公里'),
    ('想力法', '想办法'),
    ('冷醋', '冷酷'),
    ('爱募虚荣', '爱慕虚荣'),
    ('靠确来维持', '靠碘来维持'),
]


def clean(s):
    if not s:
        return s, 0, 0
    n0 = s
    s = SPACE_RE.sub('', s)
    sp = len(n0) - len(s)
    ty = 0
    for a, b in TYPO:
        if a in s:
            ty += s.count(a)
            s = s.replace(a, b)
    return s, sp, ty


d = json.loads(open(P, 'rb').read().decode('utf-8'))
log = []
tot_sp = tot_ty = 0
for q in d:
    s, sp, ty = clean(q['stem'])
    if sp or ty:
        log.append({'id': q['id'], 'field': 'stem', 'spaces': sp, 'typos': ty,
                    'before': q['stem'][:80], 'after': s[:80]})
    q['stem'] = s
    tot_sp += sp
    tot_ty += ty
    for k, v in list(q['options'].items()):
        s2, sp2, ty2 = clean(v)
        if sp2 or ty2:
            log.append({'id': q['id'], 'field': 'options.' + k, 'spaces': sp2, 'typos': ty2,
                        'before': v[:80], 'after': s2[:80]})
        q['options'][k] = s2
        tot_sp += sp2
        tot_ty += ty2
    s3, sp3, ty3 = clean(q.get('jiexi') or '')
    if sp3 or ty3:
        log.append({'id': q['id'], 'field': 'jiexi', 'spaces': sp3, 'typos': ty3,
                    'before': (q.get('jiexi') or '')[:80], 'after': s3[:80]})
    if q.get('jiexi'):
        q['jiexi'] = s3
    tot_sp += sp3
    tot_ty += ty3

if '--write' in sys.argv:
    json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(log, open(os.path.join(ROOT, 'work', 'ocr_changes.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('已写入；删除空格 %d 处，改错字 %d 处，涉及字段 %d 个' % (tot_sp, tot_ty, len(log)))
else:
    print('[预演] 将删除空格 %d 处，改错字 %d 处，涉及字段 %d 个' % (tot_sp, tot_ty, len(log)))
    for x in log[:5]:
        print(x['id'], x['field'], x['spaces'], x['typos'])
        print('  -', x['before'])
        print('  +', x['after'])
