"""Đối chiếu số làm chậm đã công bố với quan hệ Amdahl của bài (POST HOC, góp ý phản biện 15/12/2026). Viết 15/12/2026; không đo.

    python -X utf8 sponge-sim/studies/review_20261215/published_reconcile.py <json ra>

Đầu vào: `results/review_20261215/published_slowdowns.json` (số chép tay từ bảng của Phantom Sponges, Overload, có ghi vị trí) và số đo của
bài: phiên xác nhận (`amd_confirm_20261203/full-01/e10c/run`) và mức 5 lõi (`amd_multicore_20261204/full-01/cores5/e10cmc/run`).
Mỗi dòng công bố: Δt = t_tấn_công − t_sạch, tỷ số, và khi bài gốc có thời gian NMS: ΔNMS, phần của Δt nằm ở NMS và dự đoán
R = 1 + ΔNMS / t_sạch (dạng cộng của mô hình Amdahl, Mục 3.4). Thêm R_ours = 1 + Δt_ours / t_sạch: thời gian tăng thêm đo được ở phiên xác nhận
đặt lên khung sạch của bài gốc (chỉ để so bậc độ lớn; NMS của họ chạy trên nền tảng khác).
Dòng của bài: t_sạch = trung vị toàn trình của nhánh sạch, Δt và ΔNMS (trong lần gọi) là trung bình theo ô (e10r_new_endpoints.json),
N = trung vị số ứng viên ở τ = 0.25 của các đơn vị bị tấn công.
"""
from __future__ import annotations

import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / 'results'
PUB = 'review_20261215/published_slowdowns.json'
OURS = {'confirm_1core': 'amd_confirm_20261203/full-01/e10c/run', 'multicore_5cores': 'amd_multicore_20261204/full-01/cores5/e10cmc/run'}


def ours(run: Path) -> dict:
    clean = defaultdict(list)
    n = defaultdict(set)
    with open(run / 'raw_P1_cpu2.jsonl', encoding='utf-8') as f:
        for line in f:
            if '"pipeline"' not in line:
                continue
            r = json.loads(line)
            if r.get('kind') != 'pipeline':
                continue
            if r['arm'].startswith('clean'):
                clean[r['backend']].append(r['total_ns'] / 1e6)
            else:
                n[r['method']].add((r['image_id'], r['seed'], r['n_by_tau']['0.25']))
    cells = json.loads((run / 'e10r_new_endpoints.json').read_text(encoding='utf-8'))['cells']
    tc = {be: st.median(v) for be, v in clean.items()}
    out = dict(t_clean_median=tc, cells={})
    for k, c in cells.items():
        m, be = k.split('|')
        out['cells'][k] = dict(d_total=c['d_total_ms']['mean'], d_nms=c['d_nms_in_ms']['mean'], ratio=1 + c['d_total_ms']['mean'] / tc[be],
                               r_amdahl=1 + c['d_nms_in_ms']['mean'] / tc[be], nms_share_of_delta=c['d_nms_in_ms']['mean'] / c['d_total_ms']['mean'])
    out['n_tau025_median'] = {m: st.median(x[2] for x in v) for m, v in n.items()}
    return out


def main():
    dst = Path(sys.argv[1])
    pub = json.loads((RES / PUB).read_text(encoding='utf-8'))
    me = {k: ours(RES / v) for k, v in OURS.items()}
    d_ours = [c['d_total'] for c in me['confirm_1core']['cells'].values()]
    rows = []
    for r in pub['rows']:
        dt = r['t_attack'] - r['t_clean']
        row = dict(r, d_total=dt, ratio=r['t_attack'] / r['t_clean'],
                   r_ours_min=1 + min(d_ours) / r['t_clean'], r_ours_max=1 + max(d_ours) / r['t_clean'])
        if r['nms_clean'] is not None:
            dn = r['nms_attack'] - r['nms_clean']
            row.update(d_nms=dn, nms_share_of_delta=dn / dt, r_amdahl=1 + dn / r['t_clean'], clean_nms_share=r['nms_clean'] / r['t_clean'])
        rows.append(row)
        print(r['key'], 'dt %.1f ratio %.2f' % (dt, row['ratio']), 'R_amdahl %.3f' % row['r_amdahl'] if 'r_amdahl' in row else '',
              'R_ours %.2f-%.2f' % (row['r_ours_min'], row['r_ours_max']))
    for k, v in me.items():
        c = v['cells'].values()
        print(k, 't_clean', {b: round(x, 1) for b, x in v['t_clean_median'].items()}, 'dt %.2f-%.2f' % (min(x['d_total'] for x in c), max(x['d_total'] for x in c)),
              'ratio %.3f-%.3f' % (min(x['ratio'] for x in c), max(x['ratio'] for x in c)),
              'R_amdahl %.3f-%.3f' % (min(x['r_amdahl'] for x in c), max(x['r_amdahl'] for x in c)), 'N', v['n_tau025_median'])
    dst.write_text(json.dumps(dict(analysis='published slowdowns read through the additive Amdahl relation (post hoc, review 15/12/2026)',
                                   published=rows, sources=pub['sources'], ours=me, ours_sources=OURS), indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
