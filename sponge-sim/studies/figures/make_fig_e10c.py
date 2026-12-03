"""Fig. 9 sau phiên xác nhận 03/12/2026 (PREREG_AMD_CONFIRM_20261203, tag prereg-amd-confirm-20261203): E10-R (bộ cấp phát mặc định)
và E10-C (ngưỡng glibc cố định, 50 ảnh, đăng ký trước) thay cho E10-RM (thăm dò, 10 ảnh). Chỉ đọc file đã lưu, không đo.

    python3 -X utf8 sponge-sim/studies/figures/make_fig_e10c.py paper_en/figures

Bản sao có sửa của `make_figs_revision.py:fig_e10` (không sửa file cũ; sha256 của file đó được ghi vào `fig9_attacks_data.json`).
Dùng lại Svg/lin/tsub/export của file đó. Khi chạy trong WSL (máy soạn bài không có Python cho Windows), Edge của Windows được gọi qua
interop với đường dẫn Windows (`wslpath -w`); trên Windows thì dùng nguyên `export` cũ.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('fr', HERE / 'make_figs_revision.py')
fr = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fr)
Svg, lin, tsub, RES, HARM, ORANGE, BLUE = fr.Svg, fr.lin, fr.tsub, fr.RES, fr.HARM, fr.ORANGE, fr.BLUE

RUNS = {'E10R': 'amd_revision_20261128/full-01/e10r/run', 'E10C': 'amd_confirm_20261203/full-01/e10c/run'}


def winpath(p: Path) -> str:
    return subprocess.run(['wslpath', '-w', str(p)], check=True, capture_output=True, text=True).stdout.strip()


def export(svg, out_pdf: Path, data: dict):
    if sys.platform.startswith('win'):
        return fr.export(svg, out_pdf, data)
    edge = Path('/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    html = out_pdf.with_suffix('.html')
    html.write_text('<!doctype html><html><head><meta charset="utf-8"><style>'
                    f'@page{{size:{svg.w}mm {svg.h}mm;margin:0}}html,body{{margin:0;padding:0}}svg{{display:block}}'
                    '</style></head><body>' + svg.svg() + '</body></html>', encoding='utf-8')
    if out_pdf.exists():
        out_pdf.unlink()
    uri = 'file:///' + winpath(html).replace('\\', '/')
    subprocess.run([str(edge), '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={winpath(out_pdf.parent)}\\{out_pdf.name}', uri], check=True, capture_output=True)
    html.unlink()
    out_pdf.with_name(out_pdf.stem + '_data.json').write_text(json.dumps(data, indent=1), encoding='utf-8', newline='\n')
    print('wrote', out_pdf, out_pdf.stat().st_size, 'bytes')


def fig_e10c(out):
    fwd = {k: [] for k in RUNS}
    flt = {k: {'clean': [], 'attack': []} for k in RUNS}
    for k, rel in RUNS.items():
        with open(RES / rel / 'raw_P1_cpu2.jsonl', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if r['kind'] == 'pipeline':
                    grp = 'clean' if r['arm'].startswith('clean') else 'attack'
                    flt[k][grp].append(r['minflt'])
                    if grp == 'clean':
                        fwd[k].append(r['fwd_ns'] / 1e6)
    med = {k: {g: fr.st.median(v) for g, v in d.items()} for k, d in flt.items()}
    ends = {k: json.loads((RES / rel / 'e10r_new_endpoints.json').read_text(encoding='utf-8'))['cells'] for k, rel in RUNS.items()}
    s = Svg(174, 74)
    top, bot = 6, 52
    x0, x1, lo, hi = 11, 53, 255, 325
    s.rect(x0, top, x1 - x0, bot - top, sw=.3)
    bins = list(range(lo, hi + 1))
    style = {'E10R': (ORANGE, 'E10-R, default allocator'), 'E10C': (BLUE, 'E10-C, fixed thresholds')}
    dens = {}
    for k, v in fwd.items():
        cnt = [0] * (len(bins) - 1)
        for t in v:
            i = int(t) - lo
            if 0 <= i < len(cnt):
                cnt[i] += 1
        dens[k] = [c / len(v) for c in cnt]
    ymax = max(max(d) for d in dens.values()) * 1.9
    for k, d in dens.items():
        c = style[k][0]
        p = f'M{x0},{bot}'
        for i, v in enumerate(d):
            xa, xb = lin(bins[i], lo, hi, x0, x1), lin(bins[i + 1], lo, hi, x0, x1)
            y = lin(min(v, ymax), 0, ymax, bot, top)
            p += f' L{xa:.2f},{y:.2f} L{xb:.2f},{y:.2f}'
        p += f' L{x1},{bot}'
        s.path(p, stroke=c, sw=.45, fill=c if k == 'E10C' else 'none')
        if k == 'E10C':
            s.items[-1] = s.items[-1].replace('fill="' + c + '"', 'fill="' + c + '" fill-opacity="0.18"')
    for t in range(260, 326, 20):
        x = lin(t, lo, hi, x0, x1)
        s.line(x, bot, x, bot + 1, sw=.3)
        s.text(x, bot + 4, str(t), size=2.8, anchor='middle')
    s.text((x0 + x1) / 2, bot + 9, 'forward time of clean arms (ms)', size=3.0, anchor='middle')
    s.text(x0 - 2, (top + bot) / 2, 'share of calls', size=3.0, anchor='middle', rotate=-90)
    s.text(x0 + 1.2, top + 3.6, '(a)', size=3.2, weight='bold')
    for i, k in enumerate(('E10R', 'E10C')):
        c, lab = style[k]
        y = bot + 14.5 + i * 4.2
        s.rect(2, y - 2.2, 3.2, 2.2, fill=c, op=.3 if k == 'E10C' else 0, stroke=c, sw=.4)
        s.text(6.2, y - .3, f'{lab}; page faults per call, clean {med[k]["clean"]:.0f} / attack {med[k]["attack"]:.0f}', size=2.5)
    cells = [('overload', 'tv_nms'), ('overload', 'tv_batched'), ('overload', 'ultra_native'),
             ('phantom_sponges', 'tv_nms'), ('phantom_sponges', 'tv_batched'), ('phantom_sponges', 'ultra_native')]
    clab = {'overload': 'Overload', 'phantom_sponges': 'Phantom Sp.'}
    blab = {'tv_nms': 'tv nms', 'tv_batched': 'tv batched', 'ultra_native': 'Ultralytics'}
    xlo, xhi = -16, 16
    data = dict(script='sponge-sim/studies/figures/make_fig_e10c.py',
                copied_from=dict(file='sponge-sim/studies/figures/make_figs_revision.py:fig_e10',
                                 sha256=hashlib.sha256((HERE / 'make_figs_revision.py').read_bytes()).hexdigest()),
                sources={k: f'{v}/e10r_new_endpoints.json:cells' for k, v in RUNS.items()},
                minflt_median={k: med[k] for k in RUNS}, harm_ms=[HARM, 2 * HARM], cells={})
    for pi, (k, x0, x1, tag, title) in enumerate((('E10R', 86, 126, '(b)', 'E10-R: default allocator, 50 images'),
                                                  ('E10C', 130, 170, '(c)', 'E10-C: fixed thresholds, 50 images'))):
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
            tlo, thi = v['d_total_ms']['ci95']
            s.line(lin(tlo, xlo, xhi, x0, x1), y, lin(thi, xlo, xhi, x0, x1), y, stroke='#000', sw=.35)
            s.circle(lin(v['d_total_ms']['mean'], xlo, xhi, x0, x1), y, .85, fill='#000')
            nlo, nhi = v['d_nms_in_ms']['ci95']
            s.line(lin(nlo, xlo, xhi, x0, x1), y + 2.2, lin(nhi, xlo, xhi, x0, x1), y + 2.2, stroke=ORANGE, sw=.35)
            s.circle(lin(v['d_nms_in_ms']['mean'], xlo, xhi, x0, x1), y + 2.2, .7, fill='#fff', stroke=ORANGE, sw=.35)
            data['cells'][f'{k}|{m}|{be}'] = dict(d_total_ms=v['d_total_ms'], d_nms_in_ms=v['d_nms_in_ms'])
    ly = bot + 14.5
    s.circle(92, ly - 1, .85, fill='#000'); s.text(93.6, ly, 'end-to-end ' + tsub('Δt', 'total', 2.6) + ' (95% CI)', size=2.6, raw=True)
    s.circle(92, ly + 3.2, .7, fill='#fff', stroke=ORANGE, sw=.35); s.text(93.6, ly + 4.2, tsub('Δt', 'NMS', 2.6) + ' timed inside the same call', size=2.6, raw=True)
    s.line(140, ly - 1, 144, ly - 1, stroke='#333', sw=.3, dash='1.4,0.8'); s.text(145, ly, '5% and 10% of 33.3 ms', size=2.6)
    export(s, out / 'fig9_attacks.pdf', data)


if __name__ == '__main__':
    fig_e10c((Path(sys.argv[1]) if len(sys.argv) > 1 else fr.SIM.parent / 'paper_en' / 'figures').resolve())
