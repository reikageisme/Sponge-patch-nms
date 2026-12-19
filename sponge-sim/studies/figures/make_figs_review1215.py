"""Hai hình thêm sau góp ý phản biện 15/12/2026. Chỉ đọc file đã lưu, không đo.

    python3 -X utf8 sponge-sim/studies/figures/make_figs_review1215.py paper_en/figures

  fig11_threads.pdf       phiên nhiều lõi (`amd_multicore_20261204/analysis/levels_summary.json`): forward/toàn trình sạch, thời gian
                          tăng thêm (toàn trình và NMS trong lần gọi) và mức tăng tương đối theo số lõi.
  fig12_geometry_map.pdf  bộ ứng viên của tấn công toàn ảnh thật trên đường cong NMS tổng hợp (`review_20261215/geometry_index.json`).
Dùng lại Svg / logpos / lin / sup / ntau và export (WSL qua Edge) của `make_fig_e10c.py` và `make_figs_revision.py` (không sửa hai file đó).
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('fc', HERE / 'make_fig_e10c.py')
fc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fc)
fr = fc.fr
Svg, logpos, lin, sup, ntau, tsub, RES, COL, NAME = fr.Svg, fr.logpos, fr.lin, fr.sup, fr.ntau, fr.tsub, fr.RES, fr.COL, fr.NAME
MC = 'amd_multicore_20261204/analysis/levels_summary.json'
GI = 'review_20261215/geometry_index.json'
GEO = {'disjoint': ('#444', None, 'disjoint'), 'mixed': ('#444', '1.6,0.9', 'mixed'), 'dense_cluster': ('#444', '0.6,0.6', 'dense cluster')}


def axes_lin(s, x0, x1, top, bot, ylo, yhi, yticks, cores, ylabel):
    s.rect(x0, top, x1 - x0, bot - top, sw=.3)
    for v in yticks:
        y = lin(v, ylo, yhi, bot, top)
        s.line(x0, y, x1, y, stroke='#e3e3e3', sw=.2)
        s.line(x0 - 1, y, x0, y, sw=.3)
        s.text(x0 - 1.6, y + 1, f'{v:g}', size=2.8, anchor='end')
    for k in cores:
        x = lin(k, 0.5, 5.5, x0, x1)
        s.line(x, bot, x, bot + 1, sw=.3)
        s.text(x, bot + 4, str(k), size=2.8, anchor='middle')
    s.text((x0 + x1) / 2, bot + 8.5, 'cores (PyTorch threads)', size=3.0, anchor='middle')
    s.text(x0 - 9, (top + bot) / 2, ylabel, size=3.0, anchor='middle', rotate=-90)


def fig_threads(out):
    lv = json.loads((RES / MC).read_text(encoding='utf-8'))['levels']
    names = sorted(lv, key=lambda n: int(n[5:]))
    cores = [int(n[5:]) for n in names]
    s = Svg(174, 62)
    top, bot = 5, 46
    data = dict(source=MC, levels={})
    # (a) clean forward and total, Ultralytics arm
    x0, x1 = 14, 60
    axes_lin(s, x0, x1, top, bot, 0, 300, [0, 100, 200, 300], cores, 'clean time per frame (ms)')
    for key, dash, lab in (('total_median_ms', None, 'end to end'), ('fwd_median_ms', '1.6,0.9', 'forward pass')):
        pts = [(lin(k, .5, 5.5, x0, x1), lin(lv[n]['e10cmc_clean']['ultra_native'][key], 0, 300, bot, top)) for k, n in zip(cores, names)]
        s.path('M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts), stroke='#0072B2', sw=.5, dash=dash)
        for x, y in pts:
            s.circle(x, y, .75, fill='#0072B2')
        s.text(pts[-1][0] - 1, pts[-1][1] - 2.2 if dash is None else pts[-1][1] + 4, lab, size=2.6, anchor='end')
    s.text(x1 - 1.5, top + 4, '(a)', size=3.2, weight='bold', anchor='end')
    # (b) added time: range over the six cells (end to end and NMS inside the call)
    x0, x1 = 76, 122
    axes_lin(s, x0, x1, top, bot, 0, 15, [0, 5, 10, 15], cores, 'added time per frame (ms)')
    hy = lin(fr.HARM, 0, 15, bot, top)
    s.line(x0, hy, x1, hy, stroke='#333', sw=.35)
    s.text(x1 - 1, hy - 1, '1.67 ms', size=2.5, anchor='end')
    for off, key, colr, lab in ((-.12, 'd_total_ms', '#D55E00', 'end to end'), (.12, 'd_nms_in_ms', '#009E73', 'NMS inside the call')):
        for k, n in zip(cores, names):
            vals = [c[key]['mean'] for c in lv[n]['e10cmc_cells'].values()]
            x = lin(k + off, .5, 5.5, x0, x1)
            s.line(x, lin(min(vals), 0, 15, bot, top), x, lin(max(vals), 0, 15, bot, top), stroke=colr, sw=.9)
            s.circle(x, lin(sum(vals) / len(vals), 0, 15, bot, top), .7, fill='#fff', stroke=colr, sw=.35)
            data['levels'].setdefault(n, {})[key] = vals
    for i, (colr, lab) in enumerate((('#D55E00', 'end to end'), ('#009E73', 'NMS inside the call'))):
        y = bot - 16 + i * 3.6
        s.line(x0 + 2, y - 1, x0 + 6, y - 1, stroke=colr, sw=.9)
        s.text(x0 + 7.5, y, lab, size=2.6)
    s.text(x1 - 1.5, top + 4, '(b)', size=3.2, weight='bold', anchor='end')
    # (c) relative end-to-end increase
    x0, x1 = 138, 170
    axes_lin(s, x0, x1, top, bot, 0, 12, [0, 4, 8, 12], cores, 'relative increase (%)')
    for k, n in zip(cores, names):
        vals = [100 * (r['mean'] - 1) for r in lv[n]['e10cmc_total_ratio'].values()]
        x = lin(k, .5, 5.5, x0, x1)
        s.line(x, lin(min(vals), 0, 12, bot, top), x, lin(max(vals), 0, 12, bot, top), stroke='#CC79A7', sw=.9)
        s.circle(x, lin(sum(vals) / len(vals), 0, 12, bot, top), .7, fill='#fff', stroke='#CC79A7', sw=.35)
        data['levels'].setdefault(n, {})['increase_pct'] = vals
    s.text(x0 + 1.5, top + 4, '(c)', size=3.2, weight='bold')
    fc.export(s, out / 'fig11_threads.pdf', data)


def fig_geometry(out):
    gi = json.loads((RES / GI).read_text(encoding='utf-8'))['backends']
    s = Svg(174, 64)
    top, bot = 5, 52
    xlo, xhi = 80, 12000
    data = dict(source=GI, summary={be: {k: v for k, v in gi[be].items() if k not in ('points', 'curves')} for be in gi})
    for be, (x0, x1) in (('torch_pure', (16, 84)), ('tv_nms', (102, 170))):
        g = gi[be]
        ts = [t for cv in g['curves'].values() for _, t in cv] + [p['t_ms'] for p in g['points']]
        ylo, yhi = 10 ** math.floor(math.log10(min(ts))), 10 ** math.ceil(math.log10(max(ts)))
        s.rect(x0, top, x1 - x0, bot - top, sw=.3)
        for e in range(int(math.log10(ylo)), int(math.log10(yhi)) + 1):
            y = logpos(10 ** e, ylo, yhi, bot, top)
            s.line(x0, y, x1, y, stroke='#e3e3e3', sw=.2)
            s.line(x0 - 1, y, x0, y, sw=.3)
            s.text(x0 - 1.6, y + 1, sup('10', e), size=2.8, anchor='end', raw=True)
        for e in (2, 3, 4):
            x = logpos(10 ** e, xlo, xhi, x0, x1)
            s.line(x, bot, x, bot + 1, sw=.3)
            s.text(x, bot + 4, sup('10', e), size=2.8, anchor='middle', raw=True)
        s.text((x0 + x1) / 2, bot + 9, 'candidates entering NMS, ' + ntau(3.0), size=3.0, anchor='middle', raw=True)
        s.text(x0 - 9, (top + bot) / 2, 'NMS time (ms)', size=3.0, anchor='middle', rotate=-90)
        for p in g['points']:
            s.circle(logpos(p['n'], xlo, xhi, x0, x1), logpos(p['t_ms'], ylo, yhi, bot, top), .45, fill=COL[be])
        for geo, (colr, dash, lab) in GEO.items():
            cv = g['curves'][geo]
            s.path('M' + ' L'.join(f'{logpos(n, xlo, xhi, x0, x1):.2f},{logpos(t, ylo, yhi, bot, top):.2f}' for n, t in cv),
                   stroke=colr, sw=.5, dash=dash)
            n, t = cv[-1]
            s.text(x1 - 1, logpos(t, ylo, yhi, bot, top) + {'disjoint': -1.5, 'mixed': 3.6, 'dense_cluster': -1.5}[geo], lab, size=2.6, anchor='end')
        s.text(x0 + 1.5, top + 4, NAME[be], size=3.0, weight='bold')
    fc.export(s, out / 'fig12_geometry_map.pdf', data)


def main():
    out = Path(sys.argv[1])
    fig_threads(out)
    fig_geometry(out)


if __name__ == '__main__':
    main()
