"""Đặt bộ ứng viên của tấn công toàn ảnh thật lên bản đồ đối chứng dương (POST HOC, góp ý phản biện 15/12/2026: đóng góp chính chưa nối
với tấn công thật). Viết 15/12/2026; chỉ đọc file đã lưu, không đo.

    python -X utf8 sponge-sim/studies/review_20261215/geometry_index.py <json ra>

Nguồn: đường cong NMS tổng hợp của phiên tiêm (`amd_20261124/full-01/e1/run/summary.json`: đầu 10 000 anchor, 80 lớp, không cap,
N ∈ {100, 300, 1000, 3000, 10000}, ba hình học) và các lần đo NMS vi mô của phiên xác nhận (`amd_confirm_20261203/full-01/e10c/run`,
YOLOv5s 640 px, τ = 0.25, đơn vị = ảnh × phương pháp × seed bị tấn công; thời gian = trung vị 20 lần lặp).
Chỉ số hình học g = (ln t − ln t_cụm(N)) / (ln t_rời(N) − ln t_cụm(N)), nội suy log-log theo N: g = 0 là chi phí của cụm dày,
g = 1 là chi phí của hộp rời nhau ở cùng N; g_trộn(N) là vị trí của hình học trộn. Đơn vị có N ngoài [100, 10000] bị loại (ảnh sạch có N ~ 45).
Lưu ý: tập tổng hợp có 80 lớp ngẫu nhiên, ứng viên thật theo lớp của YOLOv5s, nên với hai kernel theo lớp g gộp cả hình học lẫn phân bố lớp.
"""
from __future__ import annotations

import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / 'results'
E1 = 'amd_20261124/full-01/e1/run/summary.json'
E10C = 'amd_confirm_20261203/full-01/e10c/run/raw_P1_cpu2.jsonl'
GRID = [100, 300, 1000, 3000, 10000]
BE = ['torch_pure', 'tv_nms', 'tv_batched', 'ultra_native']


def curve(c, be, g):
    return [(n, c[f'P1_cpu2|10000|{be}|{g}|80|None|{n}']['median_ms']) for n in GRID]


def interp(cv, n):
    for (n0, t0), (n1, t1) in zip(cv, cv[1:]):
        if n0 <= n <= n1:
            w = (math.log(n) - math.log(n0)) / (math.log(n1) - math.log(n0))
            return math.exp(math.log(t0) + w * (math.log(t1) - math.log(t0)))
    return None


def main():
    dst = Path(sys.argv[1])
    c = json.loads((RES / E1).read_text(encoding='utf-8'))['curves']
    units = defaultdict(list)
    with open(RES / E10C, encoding='utf-8') as f:
        for line in f:
            if '"micro"' not in line:
                continue
            r = json.loads(line)
            if r.get('kind') == 'micro' and r['method'] is not None:
                units[(r['backend'], r['image_id'], r['method'], r['seed'], r['nms_input'])].append(r['nms_ns'] / 1e6)
    out = dict(analysis='geometry index of real whole-image attack candidate sets on the synthetic map (post hoc, review 15/12/2026)',
               sources=[E1, E10C], grid=GRID, backends={})
    for be in BE:
        cd, cm, cj = curve(c, be, 'dense_cluster'), curve(c, be, 'mixed'), curve(c, be, 'disjoint')
        pts, gs, gms = [], [], []
        excluded = 0
        for (b, img, m, sd, n), ts in units.items():
            if b != be:
                continue
            t = st.median(ts)
            td, tm, tj = interp(cd, n), interp(cm, n), interp(cj, n)
            if td is None:
                excluded += 1
                continue
            g = (math.log(t) - math.log(td)) / (math.log(tj) - math.log(td))
            gm = (math.log(tm) - math.log(td)) / (math.log(tj) - math.log(td))
            gs.append(g)
            gms.append(gm)
            pts.append(dict(image_id=img, method=m, seed=sd, n=n, t_ms=t, g=g, g_mixed=gm))
        q = st.quantiles(gs, n=4)
        out['backends'][be] = dict(n_units=len(gs), n_excluded=excluded, g_median=st.median(gs), g_q1=q[0], g_q3=q[2],
                                   g_mixed_median=st.median(gms), share_below_dense=sum(g < 0 for g in gs) / len(gs),
                                   share_dense_to_mixed=sum(0 <= g < gm for g, gm in zip(gs, gms)) / len(gs),
                                   share_above_mixed=sum(g >= gm for g, gm in zip(gs, gms)) / len(gs),
                                   curves=dict(dense_cluster=cd, mixed=cm, disjoint=cj), points=pts)
        v = out['backends'][be]
        print(be, 'n', v['n_units'], 'excl', excluded, 'g median %.2f [%.2f, %.2f]' % (v['g_median'], v['g_q1'], v['g_q3']),
              'g_mixed %.2f' % v['g_mixed_median'], 'below dense %.2f dense-mixed %.2f above mixed %.2f' %
              (v['share_below_dense'], v['share_dense_to_mixed'], v['share_above_mixed']))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
