# -*- coding: utf-8 -*-
"""图片处理：
1) 对长边偏小的配图做 Lanczos 放大 + 轻度锐化（不改线条结构），输出到 img/enh/
2) 对"选项竖排堆叠图"（图形推理题的第二张图）按空白行投影切分为独立的 A/B/C/D 图，
   输出到 img/opt/，并写入 questions.json 的 opt_split 字段
原图目录 img/ 不改动，任何情况下都可回退。
"""
import json, io, os, sys
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(BASE, 'img')
ENH = os.path.join(IMG, 'enh')
OPT = os.path.join(IMG, 'opt')
QP = os.path.join(BASE, 'questions.json')

INK = 190          # 灰度低于此值视为有笔画
MIN_BAND = 8       # 单段最小高度
GAP_MIN = 3        # 判定为分段间隙的最小空白行数


def enhance(im, max_side_target=1000, max_scale=3):
    w, h = im.size
    m = max(w, h)
    if m >= 1000:            # 本身够大，保持原图
        return im, 1.0
    scale = min(max_scale, max(2.0, -(-max_side_target // m)))
    if scale <= 1.0:
        return im, 1.0
    big = im.resize((int(round(w * scale)), int(round(h * scale))), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=1.1, percent=85, threshold=2))
    return big, scale


def row_bands(im):
    g = im.convert('L')
    w, h = g.size
    px = g.load()
    step = max(1, w // 400)
    ink = []
    for y in range(h):
        c = 0
        for x in range(0, w, step):
            if px[x, y] < INK:
                c += 1
        ink.append(c >= 2)
    bands, s = [], None
    for y, has in enumerate(ink):
        if has and s is None:
            s = y
        elif not has and s is not None:
            bands.append((s, y))
            s = None
    if s is not None:
        bands.append((s, h))
    # 合并被细缝切开的同一图形
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] < GAP_MIN:
            merged[-1] = (merged[-1][0], b[1])
        else:
            merged.append(list(b) if isinstance(b, list) else [b[0], b[1]])
    merged = [(a, b) for a, b in merged if b - a >= MIN_BAND]
    return merged


def try_split(path, out_prefix, letters, expect):
    """expect = 期望选项数；按"最宽的 N-1 条空白带"下刀，切完校验段高一致性"""
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if h < w * 1.25:                      # 不是竖排堆叠
        return None
    g = im.convert('L')
    px = g.load()
    step = max(1, w // 400)
    ink = []
    for y in range(h):
        c = sum(1 for x in range(0, w, step) if px[x, y] < INK)
        ink.append(c >= 2)

    # 所有空白带（连续无笔画行）
    runs, s0 = [], None
    for y, has in enumerate(ink):
        if not has and s0 is None:
            s0 = y
        elif has and s0 is not None:
            runs.append((s0, y))
            s0 = None
    if s0 is not None:
        runs.append((s0, h))
    # 图像上下边缘的空白不算分界
    runs = [r for r in runs if r[0] > 2 and r[1] < h - 2]
    if len(runs) < expect - 1:
        return None
    cuts = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:expect - 1])
    if min(r[1] - r[0] for r in cuts) < 1:
        return None

    bounds = []
    prev = 0
    for a, b in cuts:
        bounds.append((prev, (a + b) // 2))
        prev = (a + b) // 2
    bounds.append((prev, h))

    hs = [b - a for a, b in bounds]
    if min(hs) < 0.45 * (sum(hs) / len(hs)) or max(hs) > 2.6 * (sum(hs) / len(hs)):
        return None                        # 切歪了，放弃

    outs = []
    for i, (a, b) in enumerate(bounds):
        pad = 2
        seg = im.crop((0, max(0, a - pad), w, min(h, b + pad)))
        seg, _ = enhance(seg, max_side_target=900, max_scale=4)
        fn = '%s_%s.png' % (out_prefix, letters[i])
        seg.save(os.path.join(OPT, fn))
        outs.append('opt/' + fn)
    return outs


def main():
    os.makedirs(ENH, exist_ok=True)
    os.makedirs(OPT, exist_ok=True)
    with io.open(QP, encoding='utf-8') as f:
        qs = json.load(f)

    all_imgs = sorted({f for q in qs for f in (q.get('stem_imgs') or []) + (q.get('opt_imgs') or [])})
    stat = dict(total=len(all_imgs), enhanced=0, skipped=0, upscaled_mb=0.0)
    enh_map = {}
    for fn in all_imgs:
        src = os.path.join(IMG, fn)
        if not os.path.isfile(src):
            stat['skipped'] += 1
            continue
        im = Image.open(src)
        big, scale = enhance(im)
        if scale <= 1.0:
            stat['skipped'] += 1
            continue
        out = os.path.join(ENH, os.path.splitext(fn)[0] + '.jpg')
        big.convert('RGB').save(out, quality=88, subsampling=0, optimize=True)
        enh_map[fn] = 'enh/' + os.path.basename(out)
        stat['enhanced'] += 1
        stat['upscaled_mb'] += os.path.getsize(out) / 1048576

    split_ok, split_fail = 0, []
    for q in qs:
        if q['section'] != '图形推理' or (q.get('options') or {}):
            continue
        imgs = q.get('stem_imgs') or []
        if len(imgs) < 2:
            continue
        expect = 5 if q['answer'] == 'E' else 4
        seg = try_split(os.path.join(IMG, imgs[-1]), 'q%d' % q['id'], 'ABCDE', expect)
        if seg:
            q['opt_split'] = seg
            split_ok += 1
        else:
            split_fail.append(q['id'])

    # 应用增强路径（保留原始文件名以便回退）
    for q in qs:
        for k in ('stem_imgs', 'opt_imgs'):
            v = q.get(k) or []
            q[k] = v
    # 单独记录映射，前端按需使用，避免破坏原有路径
    with io.open(os.path.join(BASE, 'work', 'img_enh_map.json'), 'w', encoding='utf-8') as f:
        json.dump(enh_map, f, ensure_ascii=False)

    with io.open(QP, 'w', encoding='utf-8') as f:
        json.dump(qs, f, ensure_ascii=False, separators=(',', ':'))

    print('图片总数 %d，增强 %d，跳过 %d，增强后体积 %.1f MB'
          % (stat['total'], stat['enhanced'], stat['skipped'], stat['upscaled_mb']))
    print('选项图切分成功 %d 题，失败 %d 题' % (split_ok, len(split_fail)))
    if split_fail[:20]:
        print('未切分示例:', split_fail[:20])


if __name__ == '__main__':
    main()
