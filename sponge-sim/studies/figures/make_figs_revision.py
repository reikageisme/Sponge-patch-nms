"""Hình cho bản sửa sau góp ý 27/11/2026 và đợt đo lại 28/11/2026. Chỉ đọc file đã lưu, không đo.

    python -X utf8 sponge-sim/studies/figures/make_figs_revision.py paper_en/figures

Máy soạn bài không có matplotlib/LaTeX và quy tắc cấm cài gói, nên hình được dựng bằng SVG thuần (thư viện chuẩn Python)
rồi in ra PDF vector bằng Microsoft Edge chạy nền (--headless --print-to-pdf). Font: Times New Roman (gần STIX của cas-dc).
Ghi kèm `<tên>_data.json` cạnh mỗi PDF: đúng các số đã vẽ và file nguồn của chúng.

fig1_pipeline.pdf      sơ đồ pipeline: công đoạn, bộ đếm giờ, trung vị sạch 320 px (A/A Linux), điểm vào của tấn công và đối chứng dương.
fig4_pipeline_nstar.pdf E9-R: thời gian toàn trình tăng thêm theo N tiêm (rời nhau, không cap) so với ngưỡng phát hiện và ngưỡng gây hại.
fig9_attacks.pdf       E10-R (bộ cấp phát mặc định) và E10-RM (ngưỡng glibc cố định, thăm dò): phân bố forward sạch và Δt theo ô.
"""
from __future__ import annotations

import json
import math
import statistics as st
import subprocess
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
RES = SIM / 'results'
EDGE = Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
FONT = 'Times New Roman'
BLUE, ORANGE = '#2f5e96', '#c46210'
COL = {'torch_pure': '#D55E00', 'tv_nms': '#0072B2', 'tv_batched': '#009E73', 'ultra_native': '#CC79A7'}
NAME = {'torch_pure': 'pure PyTorch loop', 'tv_nms': 'torchvision nms', 'tv_batched': 'torchvision batched_nms', 'ultra_native': 'Ultralytics native'}
AA = 'aa_linux_20261124/x/sponge-aa-20261124/full-01/aa_{cv}/summary.json'
REV = 'amd_revision_20261128'
HARM = 0.05 * 1000 / 30


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []

    def add(self, s):
        self.items.append(s)

    def rect(self, x, y, w, h, fill='none', stroke='#000', sw=.3, rx=0, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, stroke='#000', sw=.3, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        a = ' marker-end="url(#arr)"' if arrow else ''
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" stroke-width="{sw}"{d}{a}/>')

    def path(self, d, stroke='#000', sw=.3, fill='none', dash=None, arrow=False):
        dd = f' stroke-dasharray="{dash}"' if dash else ''
        a = ' marker-end="url(#arr)"' if arrow else ''
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dd}{a}/>')

    def circle(self, x, y, r, fill='#000', stroke='none', sw=.25):
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=3.2, anchor='start', fill='#000', weight='normal', style='normal', raw=False, rotate=None):
        body = s if raw else esc(s)
        rot = f' transform="rotate({rotate} {x:.2f} {y:.2f})"' if rotate is not None else ''
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}" font-style="{style}"{rot}>{body}</text>')

    def svg(self):
        defs = ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
                '<path d="M0,1 L10,5 L0,9 z" fill="context-stroke"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}">{defs}' + ''.join(self.items) + '</svg>')


def ntau(size=3.2):
    """N_tau in mixed italic for SVG text bodies (raw)."""
    return f'<tspan font-style="italic">N</tspan><tspan font-style="italic" font-size="{size * .7:.2f}" dy="0.8">τ</tspan><tspan dy="-0.8"></tspan>'


def tsub(base, sub, size=3.2):
    return (f'<tspan font-style="italic">{base}</tspan><tspan font-size="{size * .7:.2f}" dy="0.8">{sub}</tspan><tspan dy="-0.8"></tspan>')


def export(svg, out_pdf: Path, data: dict):
    html = out_pdf.with_suffix('.html')
    html.write_text('<!doctype html><html><head><meta charset="utf-8"><style>'
                    f'@page{{size:{svg.w}mm {svg.h}mm;margin:0}}html,body{{margin:0;padding:0}}svg{{display:block}}'
                    '</style></head><body>' + svg.svg() + '</body></html>', encoding='utf-8')
    if out_pdf.exists():
        out_pdf.unlink()
    subprocess.run([str(EDGE), '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={out_pdf}', html.resolve().as_uri()], check=True, capture_output=True)
    html.unlink()
    out_pdf.with_name(out_pdf.stem + '_data.json').write_text(json.dumps(data, indent=1), encoding='utf-8', newline='\n')
    print('wrote', out_pdf, out_pdf.stat().st_size, 'bytes')


# ------------------------------------------------------------------ Fig. 1: pipeline
def fig_pipeline(out):
    aa = json.loads((RES / AA.format(cv=320)).read_text(encoding='utf-8'))['profiles']['P1_cpu2']['stages']
    med = {k: aa[k]['median_of_image_medians_ms'] for k in ('pre', 'forward', 'decode', 'tau', 'nms_tv_nms', 'nms_torch_pure', 'total')}
    s = Svg(174, 74)
    bw, bh, y0 = 23, 14, 27
    xs = {'pre': 21, 'fwd': 48, 'dec': 75, 'flt': 107, 'nms': 134}
    # groups
    s.rect(17, y0 - 4, 85, 39, fill=BLUE, op=.05, stroke=BLUE, sw=.25, rx=2)
    s.rect(104, y0 - 4, 57, 39, fill=ORANGE, op=.06, stroke=ORANGE, sw=.25, rx=2)
    s.text(19, y0 + 33.2, 'cost independent of ' + ntau(2.9), size=2.9, fill=BLUE, style='italic', raw=True)
    s.text(159, y0 + 33.2, 'cost grows with ' + ntau(2.9) + ' (geometry, classes, cap)', size=2.9, fill=ORANGE, style='italic', anchor='end', raw=True)
    # boxes
    labels = {'pre': ['Resize'], 'fwd': ['Forward pass'], 'dec': ['Decode head'], 'flt': ['Score filter ' + '<tspan font-style="italic">τ</tspan>', '+ top-<tspan font-style="italic">k</tspan> cap'], 'nms': ['NMS']}
    for k, x in xs.items():
        c = BLUE if k in ('pre', 'fwd', 'dec') else ORANGE
        s.rect(x, y0, bw, bh, fill='#ffffff', stroke=c, sw=.45, rx=1.5)
        s.rect(x, y0, bw, bh, fill=c, op=.12, stroke='none', rx=1.5)
        ls = labels[k]
        for i, l in enumerate(ls):
            s.text(x + bw / 2, y0 + bh / 2 + 1.2 + (i - (len(ls) - 1) / 2) * 4, l, size=3.4, anchor='middle', raw=True)
    # flow arrows
    s.text(9, y0 + bh / 2 - 0.4, 'image', size=3.2, anchor='middle')
    s.text(9, y0 + bh / 2 + 3.2, 'tensor', size=3.2, anchor='middle')
    s.line(14.5, y0 + bh / 2, xs['pre'] - .6, y0 + bh / 2, sw=.4, arrow=True)
    order = ['pre', 'fwd', 'dec', 'flt', 'nms']
    for a, b in zip(order, order[1:]):
        s.line(xs[a] + bw + .3, y0 + bh / 2, xs[b] - .6, y0 + bh / 2, sw=.4, arrow=True)
    s.line(xs['nms'] + bw + .3, y0 + bh / 2, 164.5, y0 + bh / 2, sw=.4, arrow=True)
    s.text(169.5, y0 + bh / 2 - .4, 'detec-', size=3.2, anchor='middle')
    s.text(169.5, y0 + bh / 2 + 3.2, 'tions', size=3.2, anchor='middle')
    # timers and clean medians (bars on a common linear scale: forward = full box width)
    tlab = {'pre': tsub('t', 'pre'), 'fwd': tsub('t', 'fwd'), 'dec': tsub('t', 'dec'), 'flt': tsub('t', 'τ'), 'nms': tsub('t', 'NMS')}
    vals = {'pre': med['pre'], 'fwd': med['forward'], 'dec': med['decode'], 'flt': med['tau'], 'nms': med['nms_torch_pure']}
    vtxt = {'pre': f'{med["pre"]:.2f} ms', 'fwd': f'{med["forward"]:.1f} ms', 'dec': f'{med["decode"]:.2f} ms', 'flt': f'{med["tau"]:.3f} ms',
            'nms': f'{med["nms_tv_nms"]:.3f}-{med["nms_torch_pure"]:.2f} ms'}
    for k, x in xs.items():
        c = BLUE if k in ('pre', 'fwd', 'dec') else ORANGE
        s.text(x + bw / 2, y0 + bh + 4.3, tlab[k], size=3.2, anchor='middle', raw=True)
        s.rect(x, y0 + bh + 6, bw, 2.2, fill='#eeeeee', stroke='none')
        s.rect(x, y0 + bh + 6, max(bw * vals[k] / med['forward'], .25), 2.2, fill=c, stroke='none')
        s.text(x + bw / 2, y0 + bh + 11.6, vtxt[k], size=2.9, anchor='middle', fill='#444')
    s.text(1.5, y0 + bh + 7.9, 'clean median,', size=2.5, fill='#555')
    s.text(1.5, y0 + bh + 10.6, '320 px', size=2.5, fill='#555')
    # end-to-end timer
    yb = 68.5
    s.path(f'M{xs["pre"]},{yb - 1.5} L{xs["pre"]},{yb} L{xs["nms"] + bw},{yb} L{xs["nms"] + bw},{yb - 1.5}', sw=.35)
    s.text((xs['pre'] + xs['nms'] + bw) / 2, yb + 4,
           tsub('t', 'total') + f': one timer around the whole call ({med["total"]:.1f} ms clean at 320 px; never a sum of stage medians)', size=3.1, anchor='middle', raw=True)
    # real attacks (through the image) and the positive control (replaces the decoded output)
    s.rect(1.5, 2, 58, 12, fill='#ffffff', stroke='#555', sw=.3, rx=1.2)
    s.text(30.5, 6.6, 'real attacks act on the input image', size=3.0, anchor='middle', weight='bold')
    s.text(30.5, 10.7, 'Sponge Patch (local) · whole-image perturbations', size=2.8, anchor='middle')
    s.path(f'M9,14 L9,{y0 + 1.5}', sw=.35, arrow=True, stroke='#555')
    s.text(10.5, 20, 'raise ' + ntau(2.8), size=2.8, fill='#555', raw=True)
    s.rect(70, 2, 60, 12, fill='#ffffff', stroke=ORANGE, sw=.35, rx=1.2, dash='1.2,0.8')
    s.text(100, 6.6, 'positive control', size=3.0, anchor='middle', weight='bold', fill=ORANGE)
    s.text(100, 10.7, 'synthetic candidates: set ' + ntau(2.8) + ', geometry, classes', size=2.8, anchor='middle', raw=True)
    s.path(f'M118.5,14 L118.5,{y0 - .6}', sw=.4, arrow=True, stroke=ORANGE, dash='1.2,0.8')
    s.text(120, 20, 'replaces the decoded output', size=2.7, fill=ORANGE)
    export(s, out / 'fig1_pipeline.pdf', dict(source=AA.format(cv=320), stage_median_ms=med,
                                             selector='profiles.P1_cpu2.stages.<stage>.median_of_image_medians_ms'))


# ------------------------------------------------------------------ axes helpers
def logpos(v, lo, hi, a, b):
    return a + (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (b - a)


def lin(v, lo, hi, a, b):
    return a + (v - lo) / (hi - lo) * (b - a)


def sup(base, e):
    return f'{base}<tspan dy="-1.2" font-size="2.1">{e}</tspan><tspan dy="1.2"></tspan>'


# ------------------------------------------------------------------ Fig. 4: E9-R
def fig_e9r(out):
    harm = json.loads((RES / f'{REV}/analysis/e9r_n_harm.json').read_text(encoding='utf-8'))['B3_e9r_n_harm']
    mde = {cv: json.loads((RES / AA.format(cv=cv)).read_text(encoding='utf-8'))['profiles']['P1_cpu2']['stages']['total']['mde_ratio_pct'] for cv in (320, 640)}
    # clean t_total of E9-R (N = 0): median over images of the per-image median, mean over backends
    cell = {}
    with open(RES / f'{REV}/full-01/e9r/run/raw_P1_cpu2.jsonl', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['kind'] == 'cell' and r['n'] == 0:
                cell.setdefault((r['canvas'], r['backend'], r['image_id']), []).append(r['total_ns'] / 1e6)
    t0 = {cv: st.mean(st.median(st.median(v) for k, v in cell.items() if k[0] == cv and k[1] == be) for be in COL) for cv in (320, 640)}
    det = {cv: mde[cv] / 100 * t0[cv] for cv in (320, 640)}
    s = Svg(174, 70)
    ylo, yhi = 0.01, 1000
    panels = [(320, 2100, 14, 84), (640, 8400, 100, 170)]
    top, bot = 4, 58
    data = dict(source=f'{REV}/analysis/e9r_n_harm.json:B3_e9r_n_harm.<cv>|<backend>|disjoint|capNone.series', clean_total_ms=t0,
                aa_mde_pct=mde, detect_threshold_ms=det, harm_ms=[HARM, 2 * HARM], points={})
    for cv, nmax, x0, x1 in panels:
        # frame and grid
        s.rect(x0, top, x1 - x0, bot - top, stroke='#000', sw=.3)
        for e in range(-2, 4):
            y = logpos(10 ** e, ylo, yhi, bot, top)
            s.line(x0, y, x1, y, stroke='#e3e3e3', sw=.2)
            s.line(x0 - 1, y, x0, y, sw=.3)
            s.text(x0 - 1.6, y + 1, sup('10', e), size=2.8, anchor='end', raw=True)
        for n in (10, 100, 1000, 10000):
            if n > nmax * 1.2:
                continue
            x = logpos(n, 10, nmax * 1.15, x0, x1)
            s.line(x, bot, x, bot + 1, sw=.3)
            s.text(x, bot + 4, sup('10', int(math.log10(n))), size=2.8, anchor='middle', raw=True)
        s.text((x0 + x1) / 2, bot + 9, f'injected candidates ' + ntau(3.0) + f' ({cv} px, disjoint, no cap)', size=3.0, anchor='middle', raw=True)
        # thresholds
        for v, dash, lab in ((2 * HARM, '0.6,0.6', 'harmful, 10% of a 33.3 ms frame'), (HARM, None, 'harmful, 5% of a 33.3 ms frame'),
                             (det[cv], '1.6,0.9', f'detectable (A/A MDE × {tsub("t", "total")})')):
            y = logpos(v, ylo, yhi, bot, top)
            s.line(x0, y, x1, y, stroke='#333' if v >= HARM else '#888', sw=.35, dash=dash)
        for be, c in COL.items():
            ser = harm[f'{cv}|{be}|disjoint|capNone']['series']
            pts = []
            for n, v in sorted(ser.items(), key=lambda kv: int(kv[0])):
                n = int(n)
                x = logpos(n, 10, nmax * 1.15, x0, x1)
                m = max(v['delta_total_ms'], ylo)
                lo, hi = max(v['ci95'][0], ylo), max(v['ci95'][1], ylo)
                pts.append((x, logpos(m, ylo, yhi, bot, top)))
                s.line(x, logpos(lo, ylo, yhi, bot, top), x, logpos(hi, ylo, yhi, bot, top), stroke=c, sw=.3)
                data['points'][f'{cv}|{be}|{n}'] = v
            s.path('M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts), stroke=c, sw=.5)
            for x, y in pts:
                s.circle(x, y, .75, fill=c)
        s.text(x0 + 1.5, top + 4, f'{cv} px', size=3.2, weight='bold')
    s.text(4, (top + bot) / 2, 'added end-to-end time (ms)', size=3.0, anchor='middle', rotate=-90)
    # legends: implementations (left panel), thresholds (right panel)
    ly = top + 8
    for i, (be, c) in enumerate(COL.items()):
        y = ly + i * 3.6
        s.line(16, y - 1, 21, y - 1, stroke=c, sw=.6)
        s.circle(18.5, y - 1, .75, fill=c)
        s.text(22.5, y, NAME[be], size=2.7)
    for i, (dash, colr, lab) in enumerate((('0.6,0.6', '#333', 'harmful: 10% of a 33.3 ms frame (3.33 ms)'),
                                           (None, '#333', 'harmful: 5% of a 33.3 ms frame (1.67 ms)'),
                                           ('1.6,0.9', '#888', 'detectable: A/A MDE × ' + tsub('t', 'total', 2.7) + f' ({det[320]:.3f} / {det[640]:.3f} ms)'))):
        y = ly + i * 3.6
        s.line(102, y - 1, 108, y - 1, stroke=colr, sw=.4, dash=dash)
        s.text(109.5, y, lab, size=2.7, raw=True)
    export(s, out / 'fig4_pipeline_nstar.pdf', data)


# ------------------------------------------------------------------ Fig. 9: E10-R vs E10-RM
def fig_e10(out):
    runs = {'E10R': f'{REV}/full-01/e10r/run', 'E10RM': f'{REV}/full-02/e10rm/run'}
    fwd = {k: [] for k in runs}
    for k, rel in runs.items():
        with open(RES / rel / 'raw_P1_cpu2.jsonl', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if r['kind'] == 'pipeline' and r['arm'].startswith('clean'):
                    fwd[k].append(r['fwd_ns'] / 1e6)
    ends = {k: json.loads((RES / rel / 'e10r_new_endpoints.json').read_text(encoding='utf-8'))['cells'] for k, rel in runs.items()}
    post = json.loads((RES / 'review_20261127/revision_posthoc.json').read_text(encoding='utf-8'))['e10_allocator']
    s = Svg(174, 70)
    top, bot = 6, 52
    # (a) histogram of clean forward times
    x0, x1, lo, hi = 11, 53, 255, 325
    s.rect(x0, top, x1 - x0, bot - top, sw=.3)
    bins = list(range(lo, hi + 1))
    style = {'E10R': (ORANGE, 'E10-R, default allocator'), 'E10RM': (BLUE, 'E10-RM, fixed glibc thresholds')}
    dens = {}
    for k, v in fwd.items():
        cnt = [0] * (len(bins) - 1)
        for t in v:
            i = int(t) - lo
            if 0 <= i < len(cnt):
                cnt[i] += 1
        dens[k] = [c / len(v) for c in cnt]
    ymax = max(max(d) for d in dens.values()) * 1.1
    for k, d in dens.items():
        c = style[k][0]
        p = f'M{x0},{bot}'
        for i, v in enumerate(d):
            xa, xb = lin(bins[i], lo, hi, x0, x1), lin(bins[i + 1], lo, hi, x0, x1)
            y = lin(v, 0, ymax, bot, top)
            p += f' L{xa:.2f},{y:.2f} L{xb:.2f},{y:.2f}'
        p += f' L{x1},{bot}'
        s.path(p, stroke=c, sw=.45, fill=c if k == 'E10RM' else 'none')
        if k == 'E10RM':
            s.items[-1] = s.items[-1].replace('fill="' + c + '"', 'fill="' + c + '" fill-opacity="0.18"')
    for t in range(260, 326, 20):
        x = lin(t, lo, hi, x0, x1)
        s.line(x, bot, x, bot + 1, sw=.3)
        s.text(x, bot + 4, str(t), size=2.8, anchor='middle')
    s.text((x0 + x1) / 2, bot + 9, 'forward time of clean arms (ms)', size=3.0, anchor='middle')
    s.text(x0 - 2, (top + bot) / 2, 'share of calls', size=3.0, anchor='middle', rotate=-90)
    s.text(x0 + 1.2, top + 3.6, '(a)', size=3.2, weight='bold')
    for i, k in enumerate(('E10R', 'E10RM')):
        c, lab = style[k]
        y = top + 8 + i * 7.2
        s.rect(x0 + 13, y - 2.2, 3.2, 2.2, fill=c, op=.3 if k == 'E10RM' else 0, stroke=c, sw=.4)
        s.text(x0 + 17, y - .4, lab, size=2.4)
        a = post[k]
        s.text(x0 + 17, y + 2.5, f'page faults/call: clean {a["clean"]["minflt_median"]:.0f}, attack {a["attack"]["minflt_median"]:.0f}', size=2.2, fill='#555')
    # (b), (c): Δt per cell
    cells = [('overload', 'tv_nms'), ('overload', 'tv_batched'), ('overload', 'ultra_native'),
             ('phantom_sponges', 'tv_nms'), ('phantom_sponges', 'tv_batched'), ('phantom_sponges', 'ultra_native')]
    clab = {'overload': 'Overload', 'phantom_sponges': 'Phantom Sp.'}
    blab = {'tv_nms': 'tv nms', 'tv_batched': 'tv batched', 'ultra_native': 'Ultralytics'}
    xlo, xhi = -16, 16
    data = dict(sources={k: f'{v}/e10r_new_endpoints.json:cells' for k, v in runs.items()}, harm_ms=[HARM, 2 * HARM], cells={})
    for pi, (k, x0, x1, tag, title) in enumerate((('E10R', 86, 126, '(b)', 'E10-R: default allocator, 50 images'),
                                                  ('E10RM', 130, 170, '(c)', 'E10-RM: fixed thresholds, 10 images'))):
        s.rect(x0, top, x1 - x0, bot - top, sw=.3)
        for v, dash in ((0, None), (HARM, '1.4,0.8'), (2 * HARM, '0.6,0.6')):
            x = lin(v, xlo, xhi, x0, x1)
            s.line(x, top, x, bot, stroke='#999' if v == 0 else '#333', sw=.3, dash=dash)
        for t in (-10, 0, 10):
            x = lin(t, xlo, xhi, x0, x1)
            s.line(x, bot, x, bot + 1, sw=.3)
            s.text(x, bot + 4, str(t), size=2.8, anchor='middle')
        s.text((x0 + x1) / 2, bot + 9, 'added time per frame (ms)', size=3.0, anchor='middle')
        s.text(x0 + 1.2, top + 3.6, tag, size=3.2, weight='bold')
        s.text((x0 + x1) / 2 + 2, top - 1.6, title, size=2.8, anchor='middle', fill=ORANGE if k == 'E10R' else BLUE)
        for i, (m, be) in enumerate(cells):
            y = top + 7 + i * 7.2
            v = ends[k][f'{m}|{be}']
            if pi == 0:
                s.text(x0 - 1.5, y + .6, f'{clab[m]}, {blab[be]}', size=2.6, anchor='end')
            # total with CI
            tlo, thi = v['d_total_ms']['ci95']
            s.line(lin(tlo, xlo, xhi, x0, x1), y, lin(thi, xlo, xhi, x0, x1), y, stroke='#000', sw=.35)
            s.circle(lin(v['d_total_ms']['mean'], xlo, xhi, x0, x1), y, .85, fill='#000')
            nlo, nhi = v['d_nms_in_ms']['ci95']
            s.line(lin(nlo, xlo, xhi, x0, x1), y + 2.2, lin(nhi, xlo, xhi, x0, x1), y + 2.2, stroke=ORANGE, sw=.35)
            s.circle(lin(v['d_nms_in_ms']['mean'], xlo, xhi, x0, x1), y + 2.2, .7, fill='#fff', stroke=ORANGE, sw=.35)
            data['cells'][f'{k}|{m}|{be}'] = dict(d_total_ms=v['d_total_ms'], d_nms_in_ms=v['d_nms_in_ms'])
    # legend for (b)/(c)
    ly = bot + 14.5
    s.circle(66, ly - 1, .85, fill='#000'); s.text(67.6, ly, 'end-to-end ' + tsub('Δt', 'total', 2.6) + ' (95% CI)', size=2.6, raw=True)
    s.circle(102, ly - 1, .7, fill='#fff', stroke=ORANGE, sw=.35); s.text(103.6, ly, tsub('Δt', 'NMS', 2.6) + ' timed inside the same call', size=2.6, raw=True)
    s.line(143, ly - 1, 147, ly - 1, stroke='#333', sw=.3, dash='1.4,0.8'); s.text(148, ly, '5% and 10% of 33.3 ms', size=2.6)
    export(s, out / 'fig9_attacks.pdf', data)


def main():
    out = (Path(sys.argv[1]) if len(sys.argv) > 1 else SIM.parent / 'paper_en' / 'figures').resolve()  # Edge needs an absolute path
    fig_pipeline(out)
    fig_e9r(out)
    fig_e10(out)


if __name__ == '__main__':
    main()
