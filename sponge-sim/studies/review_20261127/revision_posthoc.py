"""Phân tích POST HOC trên đợt đo lại 28/11/2026 (chỉ đọc raw đã lưu, không đo mới).

    python -X utf8 sponge-sim/studies/review_20261127/revision_posthoc.py
    -> sponge-sim/results/review_20261127/revision_posthoc.json

1. e9r_nstar_vs10: ngưỡng N* của E9-R lấy mốc là N = 10 thay cho N = 0. Lý do (thấy sau khi đo): với các kernel thư viện
   tỷ số so với N = 0 gần như không đổi từ 10 đến 50 ứng viên, tức phần phát hiện được ở mức đầu là bước "không ứng viên ->
   có ứng viên", không phải tăng theo N. Cùng quy tắc với E9 (log tỷ số theo ảnh, bootstrap percentile 20 000, cận dưới
   > 1 + MDE A/A), cùng cách gộp (trung vị theo lần lặp trong mỗi ô ảnh).
2. e9r_step10: tỷ số N=10 / N=0 theo backend (mô tả bước đó).
3. e10_allocator: theo từng phiên (E10-R mặc định, E10-RM cố định ngưỡng glibc): trung vị thời gian forward (fwd_ns, đo
   trong lần gọi toàn trình) và page fault (minflt) của nhánh sạch và nhánh tấn công; tỷ lệ đơn vị ở mức chậm (forward lớn
   hơn điểm cắt 2-means của mọi đơn vị trong phiên E10-R).
4. e10_clean_total: trung vị thời gian toàn trình nhánh sạch theo backend (để quy Δt sang % khung 33,33 ms).
5. levels: hai mức thời gian (2-means, cờ như diag_posthoc) ở E9-R (N = 0, theo ảnh), E12 640 px (tỷ lệ lần gọi ở mức chậm theo
   nhánh, điểm cắt từ nhánh sạch) và số lần gọi E10-RM có page fault khác 0.
"""
from __future__ import annotations

import gzip

import importlib.util
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('diag', SIM / 'studies' / 'review_20261127' / 'diag_posthoc.py')
diag = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(diag)
RES = SIM / 'results'
REV = 'amd_revision_20261128'
E9R = f'{REV}/full-01/e9r/run/raw_P1_cpu2.jsonl'
RUNS = {'E10R': f'{REV}/full-01/e10r/run/raw_P1_cpu2.jsonl', 'E10RM': f'{REV}/full-02/e10rm/run/raw_P1_cpu2.jsonl'}
AA = 'aa_linux_20261124/x/sponge-aa-20261124/full-01/aa_{cv}/summary.json'


def read(rel):
    with open(RES / rel, encoding='utf-8') as f:
        for line in f:
            yield json.loads(line)


def boot_log_mean(logs):
    lo, hi = diag.boot_mean(logs)
    return math.exp(st.mean(logs)), [math.exp(lo), math.exp(hi)]


def e9r():
    mde = {cv: json.loads((RES / AA.format(cv=cv)).read_text(encoding='utf-8'))['profiles']['P1_cpu2']['stages']['total']['mde_ratio_pct']
           for cv in (320, 640)}
    cell = defaultdict(list)
    for r in read(E9R):
        if r['kind'] == 'cell':
            cell[(r['canvas'], r['image_id'], r['n'], r['geometry'], r['cap'], r['backend'])].append(r['total_ns'])
    med = {k: st.median(v) for k, v in cell.items()}
    out, step = {}, {}
    for cv in (320, 640):
        ids = sorted({k[1] for k in med if k[0] == cv})
        ns = sorted({k[2] for k in med if k[0] == cv and k[2] > 10})
        for be in sorted({k[5] for k in med}):
            logs = [math.log(med[(cv, i, 10, 'disjoint', None, be)] / med[(cv, i, 0, 'disjoint', None, be)]) for i in ids]
            r, ci = boot_log_mean(logs)
            step[f'{cv}|{be}'] = dict(ratio_n10_over_n0=r, ci95=ci)
            for g in ('disjoint', 'mixed', 'dense_cluster'):
                series, nstar = {}, None
                for n in ns:
                    logs = [math.log(med[(cv, i, n, g, None, be)] / med[(cv, i, 10, g, None, be)]) for i in ids]
                    r, ci = boot_log_mean(logs)
                    det = ci[0] > 1 + mde[cv] / 100
                    series[str(n)] = dict(ratio_vs_n10=r, ci95=ci, detected=det)
                    if det and nstar is None:
                        nstar = n
                out[f'{cv}|{be}|{g}|capNone'] = dict(n_star_vs_n10=nstar if nstar is not None else f'>{ns[-1]}', series=series)
    return dict(mde_total_pct=mde, cells=out), step


def e10():
    alloc, clean_total = {}, {}
    for name, rel in RUNS.items():
        units = defaultdict(lambda: defaultdict(list))
        for r in read(rel):
            if r['kind'] == 'pipeline':
                u = units[(r['image_id'], r['arm'], r['seed'])]
                u['fwd'].append(r['fwd_ns'] / 1e6)
                u['flt'].append(r['minflt'])
                u[r['backend']].append(r['total_ns'] / 1e6)
        fwd = {u: st.median(v['fwd']) for u, v in units.items()}
        flt = {u: st.median(v['flt']) for u, v in units.items()}
        if name == 'E10R':
            cut = diag.two_means(list(fwd.values()))['cut_ms']
        res = {}
        for grp in ('clean', 'attack'):
            us = [u for u in units if u[1].startswith('clean') == (grp == 'clean')]
            res[grp] = dict(n_units=len(us), fwd_median_ms=st.median(fwd[u] for u in us), minflt_median=st.median(flt[u] for u in us),
                            share_slow=sum(fwd[u] > cut for u in us) / len(us))
        alloc[name] = dict(slow_cut_fwd_ms=cut, **res)
        clean_total[name] = {be: st.median(st.median(v[be]) for u, v in units.items() if u[1].startswith('clean'))
                             for be in ('tv_nms', 'tv_batched', 'ultra_native')}
    return alloc, clean_total


def levels():
    out = {}
    g = defaultdict(list)
    for r in read(E9R):
        if r['kind'] == 'cell' and r['n'] == 0:
            g[(r['canvas'], r['image_id'])].append(r['total_ns'] / 1e6)
    for cv in (320, 640):
        vals = [x for k, v in g.items() if k[0] == cv for x in v]
        tm = diag.two_means(vals)
        mixed = sum(1 for k, v in g.items() if k[0] == cv and 0 < sum(x > tm['cut_ms'] for x in v) < len(v))
        out[f'e9r_n0_{cv}'] = dict(split=tm, bimodal_flag=diag.bimodal(tm), images_with_both_levels=mixed,
                                   n_images=sum(1 for k in g if k[0] == cv))
    rows = []
    with gzip.open(RES / 'amd_20261124/full-01/e12/run/raw_P1_cpu2.jsonl.gz', 'rt', encoding='utf-8') as f:
        for line in f:
            if '"pipeline"' in line:
                r = json.loads(line)
                if r['canvas'] == 640:
                    rows.append(r)
    allclean = [r['total_ns'] / 1e6 for r in rows if r['arm'].startswith('clean')]
    tm = diag.two_means(allclean)
    out['e12_640_clean'] = dict(split=tm, bimodal_flag=diag.bimodal(tm))
    for be in sorted({r['backend'] for r in rows}):
        cut = diag.two_means([r['total_ns'] / 1e6 for r in rows if r['backend'] == be and r['arm'].startswith('clean')])['cut_ms']
        by = defaultdict(list)
        for r in rows:
            if r['backend'] == be:
                by[r['arm']].append(r['total_ns'] / 1e6 > cut)
        out[f'e12_640_share_slow|{be}'] = {a: sum(v) / len(v) for a, v in sorted(by.items())}
    f = [r['minflt'] for r in read(RUNS['E10RM']) if r['kind'] == 'pipeline']
    out['e10rm_pipeline_calls'] = len(f)
    out['e10rm_calls_with_faults'] = sum(1 for x in f if x)
    out['e10rm_max_faults'] = max(f)
    return out


def main():
    nst, step = e9r()
    alloc, ct = e10()
    out = dict(analysis='Post hoc on the 28/11 re-measurement (saved records only)', sources=dict(e9r=E9R, **RUNS),
               bootstrap_seed=diag.SEED, n_boot=diag.N_BOOT, frame_ms=diag.FRAME_MS,
               e9r_nstar_vs10=nst, e9r_step10=step, e10_allocator=alloc, e10_clean_total_ms=ct, levels=levels())
    dest = RES / 'review_20261127' / 'revision_posthoc.json'
    dest.write_text(json.dumps(out, indent=1, default=str), encoding='utf-8', newline='\n')
    for k, v in nst['cells'].items():
        print(k, 'N*_vs10 =', v['n_star_vs_n10'])
    for k, v in step.items():
        print('step', k, round(v['ratio_n10_over_n0'], 4), [round(x, 4) for x in v['ci95']])
    print(json.dumps(alloc, indent=1))
    print(json.dumps(ct, indent=1))
    print(json.dumps(out['levels'], indent=1, default=str)[:3000])


if __name__ == '__main__':
    main()
