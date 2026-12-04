"""Tóm tắt endpoint của phiên GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026 trước mọi số đo GPU.
Cùng định nghĩa với `studies/multicore/levels_summary.py` (dùng lại các hàm của nó), chỉ khác tên thư mục thí nghiệm (e9g, e10g):

    python -X utf8 sponge-sim/studies/gpu/gpu_summary.py <thư mục RUN_ID> <thư mục analysis> <json ra>

  - Chính (1): tỷ phần NMS trong một khung sạch (E10G, trung bình theo ảnh của nms_in/total, KTC 95% bootstrap theo ảnh), từng backend,
    kèm trung vị forward/NMS/toàn trình sạch.
  - Chính (2): Δt_total của tấn công (ms, KTC 95% hai tầng) từng ô, tỷ số toàn trình, MDE trong phiên; MDE A/A 320/640.
  - Phụ: tỷ số E9G ở N = 1000 và 2100 (320 px) và 3000, 8400 (640 px) so với N = 0, rời nhau, không cap; N_harm; số lần gọi có page fault;
    trôi tham chiếu GPU lớn nhất.
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

_spec = importlib.util.spec_from_file_location('ls', Path(__file__).resolve().parents[1] / 'multicore' / 'levels_summary.py')
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)


def summarize(root: Path, ana: Path) -> dict:
    out = {}
    raw = root / 'e10g' / 'run' / 'raw_P1_cpu2.jsonl'
    if raw.exists():
        share = defaultdict(lambda: defaultdict(list))
        comp = defaultdict(lambda: defaultdict(list))
        faults = [0, 0]
        for r in ls.jl(raw):
            faults[0] += 1
            faults[1] += bool(r['minflt'])
            if r['arm'].startswith('clean'):
                share[r['backend']][r['image_id']].append(r['nms_in_ns'] / r['total_ns'])
                for k in ('fwd_ns', 'nms_in_ns', 'total_ns'):
                    comp[r['backend']][k].append(r[k] / 1e6)
        rng = random.Random(ls.SEED)
        out['e10g_clean'] = {}
        for be in sorted(share):
            per_img = [sum(v) / len(v) for _, v in sorted(share[be].items())]
            out['e10g_clean'][be] = dict(nms_share_pct=100 * sum(per_img) / len(per_img),
                                         nms_share_ci95_pct=[100 * x for x in ls.boot_mean(per_img, rng)], n_images=len(per_img),
                                         **{k.replace('_ns', '_median_ms'): ls.med(v) for k, v in comp[be].items()})
        out['e10g_calls'], out['e10g_calls_with_faults'] = faults
        ne = json.loads((root / 'e10g' / 'run' / 'e10r_new_endpoints.json').read_text(encoding='utf-8'))
        out['e10g_cells'] = {k: dict(d_total_ms=v['d_total_ms'], d_nms_in_ms=v['d_nms_in_ms'], d_fwd_ms=v['d_fwd_ms'], rest_in_ms=v['rest_in_ms'],
                                     above_harm=v['above_harm']) for k, v in ne['cells'].items()}
        es = json.loads((ana / 'e10g_summary.json').read_text(encoding='utf-8'))
        out['e10g_in_session_mde_pct'] = es['in_session_mde_pct']
        out['e10g_total_ratio'] = {k: dict(mean=v['mean'], ci95=v['ci95'], exceeds=v['exceeds_in_session_mde']) for k, v in es['total_ratio'].items()}
        refs = [json.loads(l) for l in raw.read_text(encoding='utf-8').splitlines() if '"reference"' in l]
        out['e10g_max_gpu_ref_drift'] = max((abs(r['gpu_rel_change']) for r in refs if r.get('gpu_rel_change') is not None), default=None)
    for cv in ('320', '640'):
        p = root / f'aa{cv}' / 'run' / 'summary.json'
        if p.exists():
            st = json.loads(p.read_text(encoding='utf-8'))['profiles']['P1_cpu2']['stages']
            out[f'aa{cv}'] = {s: dict(mde_ratio_pct=st[s]['mde_ratio_pct'], median_ms=st[s]['median_of_image_medians_ms'], aa_ratio=st[s]['aa_ratio'])
                              for s in ('forward', 'total')}
    p = ana / 'e9g_part_a.json'
    if p.exists():
        a = json.loads(p.read_text(encoding='utf-8'))
        out['e9g_ratio_vs_n0'] = {k: {n: a['ratios'][k][n] for n in ('1000', '2100', '3000', '8400') if n in a['ratios'][k]}
                                  for k in a['ratios'] if k.endswith('|disjoint|capNone')}
        out['e9g_nms_share'] = a.get('nms_share')
    p = ana / 'e9g_n_harm.json'
    if p.exists():
        out['e9g_n_harm'] = {k: v['n_harm'] for k, v in json.loads(p.read_text(encoding='utf-8'))['B3_e9r_n_harm'].items()}
    return out


def main():
    root, ana, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res = dict(analysis='GPU session summary', bootstrap_seed=ls.SEED, n_boot=ls.NBOOT, gpu=summarize(root, ana))
    dst.write_text(json.dumps(res, indent=1, default=str), encoding='utf-8', newline='\n')
    g = res['gpu']
    print({be: (round(x['nms_share_pct'], 2), round(x['fwd_median_ms'], 2), round(x['total_median_ms'], 2)) for be, x in g.get('e10g_clean', {}).items()})
    for k, x in g.get('e10g_cells', {}).items():
        print('  ', k, 'd_total %.2f [%.2f, %.2f]' % (x['d_total_ms']['mean'], *x['d_total_ms']['ci95']))


if __name__ == '__main__':
    main()
