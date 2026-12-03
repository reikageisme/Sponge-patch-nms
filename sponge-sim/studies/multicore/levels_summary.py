"""Tóm tắt endpoint của phiên nhiều lõi theo từng mức (PREREG_AMD_MULTICORE_20261204.md). Viết 04/12/2026 TRƯỚC tag và trước khi có số đo
nhiều lõi; chỉ đọc đầu ra của các script phân tích đã đăng ký (`analyze_levels.sh` gọi chúng) và raw của E10-C rút gọn.

    python -X utf8 sponge-sim/studies/multicore/levels_summary.py <thư mục RUN_ID> <thư mục analysis> <json ra>

Theo từng mức `cores<k>` có trong thư mục RUN_ID:
  - Chính (1): tỷ phần NMS trong một khung sạch = trung bình theo ảnh của (trung bình các lần gọi sạch) nms_in_ns / total_ns, từng backend,
    E10-C rút gọn (YOLOv5s 640 px); KTC 95% bootstrap theo ảnh (20 000 lần, seed 20261204). Kèm trung vị forward/NMS/toàn trình sạch (ms).
  - Chính (2): Δt_total của tấn công (ms) và KTC 95% từng ô, từ `e10r_new_endpoints.json` (analyze_new.py); MDE trong phiên (e10 analyze)
    và MDE A/A 320/640 px của mức đó.
  - Phụ: tỷ số toàn trình của E9MC ở N = 1000 và 2100 so với N = 0 (rời nhau, không cap), N_harm (diag_posthoc.b3_e9), số lần gọi có
    page fault khác 0 của E10-C rút gọn.
So sánh giữa các mức là mô tả (PREREG), không kiểm định gộp.
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SEED, NBOOT = 20261204, 20000


def jl(p: Path):
    with open(p, encoding='utf-8') as f:
        for line in f:
            if '"pipeline"' in line:
                r = json.loads(line)
                if r.get('kind') == 'pipeline':
                    yield r


def boot_mean(vals, rng):
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(NBOOT))
    return [means[int(0.025 * NBOOT)], means[int(0.975 * NBOOT) - 1]]


def med(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def level(root: Path, ana: Path, name: str) -> dict:
    out = {}
    lv = root / name
    raw = lv / 'e10cmc' / 'run' / 'raw_P1_cpu2.jsonl'
    if raw.exists():
        share = defaultdict(lambda: defaultdict(list))
        comp = defaultdict(lambda: defaultdict(list))
        faults = [0, 0]
        for r in jl(raw):
            faults[0] += 1
            faults[1] += bool(r['minflt'])
            if r['arm'].startswith('clean'):
                share[r['backend']][r['image_id']].append(r['nms_in_ns'] / r['total_ns'])
                for k in ('fwd_ns', 'nms_in_ns', 'total_ns'):
                    comp[r['backend']][k].append(r[k] / 1e6)
        rng = random.Random(SEED)
        out['e10cmc_clean'] = {}
        for be in sorted(share):
            per_img = [sum(v) / len(v) for _, v in sorted(share[be].items())]
            out['e10cmc_clean'][be] = dict(nms_share_pct=100 * sum(per_img) / len(per_img),
                                           nms_share_ci95_pct=[100 * x for x in boot_mean(per_img, rng)], n_images=len(per_img),
                                           **{k.replace('_ns', '_median_ms'): med(v) for k, v in comp[be].items()})
        out['e10cmc_calls'], out['e10cmc_calls_with_faults'] = faults
        ne = json.loads((lv / 'e10cmc' / 'run' / 'e10r_new_endpoints.json').read_text(encoding='utf-8'))
        out['e10cmc_cells'] = {k: dict(d_total_ms=v['d_total_ms'], d_nms_in_ms=v['d_nms_in_ms'], d_fwd_ms=v['d_fwd_ms'],
                                       rest_in_ms=v['rest_in_ms'], above_harm=v['above_harm']) for k, v in ne['cells'].items()}
        es = json.loads((ana / name / 'e10cmc_summary.json').read_text(encoding='utf-8'))
        out['e10cmc_in_session_mde_pct'] = es['in_session_mde_pct']
        out['e10cmc_total_ratio'] = {k: dict(mean=v['mean'], ci95=v['ci95'], exceeds=v['exceeds_in_session_mde']) for k, v in es['total_ratio'].items()}
        out['e10cmc_pin'] = [es['pin'], es['pin_end']]
    for cv in ('320', '640'):
        p = lv / f'aa{cv}' / 'run' / 'summary.json'
        if p.exists():
            st = json.loads(p.read_text(encoding='utf-8'))['profiles']['P1_cpu2']['stages']
            out[f'aa{cv}'] = {s: dict(mde_ratio_pct=st[s]['mde_ratio_pct'], median_ms=st[s]['median_of_image_medians_ms'],
                                      aa_ratio=st[s]['aa_ratio']) for s in ('forward', 'total')}
    p = ana / name / 'e9mc_part_a.json'
    if p.exists():
        a = json.loads(p.read_text(encoding='utf-8'))
        out['e9mc_ratio_vs_n0'] = {k: {n: a['ratios'][k][n] for n in ('1000', '2100') if n in a['ratios'][k]}
                                   for k in a['ratios'] if k.endswith('|disjoint|capNone')}
        out['e9mc_nms_share'] = a.get('nms_share')
    p = ana / name / 'e9mc_n_harm.json'
    if p.exists():
        h = json.loads(p.read_text(encoding='utf-8'))['B3_e9r_n_harm']
        out['e9mc_n_harm'] = {k: v['n_harm'] for k, v in h.items()}
    return out


def main():
    root, ana, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    names = sorted((d.name for d in root.iterdir() if d.is_dir() and d.name.startswith('cores')), key=lambda s: int(s[5:]))
    res = dict(analysis='multicore levels summary (descriptive across levels)', bootstrap_seed=SEED, n_boot=NBOOT,
               levels={n: level(root, ana, n) for n in names})
    out.write_text(json.dumps(res, indent=1, default=str), encoding='utf-8', newline='\n')
    for n, v in res['levels'].items():
        c = v.get('e10cmc_clean', {})
        print(n, {be: (round(x['nms_share_pct'], 2), round(x['fwd_median_ms'], 1), round(x['total_median_ms'], 1)) for be, x in c.items()})
        for k, x in v.get('e10cmc_cells', {}).items():
            print('  ', k, 'd_total %.2f [%.2f, %.2f]' % (x['d_total_ms']['mean'], *x['d_total_ms']['ci95']))


if __name__ == '__main__':
    main()
