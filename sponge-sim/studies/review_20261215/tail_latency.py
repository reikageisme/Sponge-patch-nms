"""Độ trễ đuôi và tỷ lệ vượt deadline của tấn công toàn ảnh (POST HOC, góp ý phản biện 15/12/2026: thiếu p95/p99 và tỷ lệ lỡ deadline).
Viết 15/12/2026 sau khi mọi số đo đã có; chỉ đọc raw `kind == "pipeline"` của các phiên đã đo, không đổi gì.

    python -X utf8 sponge-sim/studies/review_20261215/tail_latency.py <json ra> <nhãn>=<run dir> [<nhãn>=<run dir> ...]

Mỗi (phiên, backend, phương pháp): gộp mọi lần gọi có bấm giờ (total_ns) của hai nhánh sạch và của 5 seed nhiễu loạn.
  - p50, p95, p99 sạch và bị tấn công; Δp50, Δp95, Δp99 (ms) = bị tấn công - sạch.
  - Deadline tương đối D99 = p99 sạch của chính phiên và backend đó: tỷ lệ khung bị tấn công vượt D99 (khung sạch vượt ~1% theo định nghĩa)
    và tỷ lệ vượt D99 + 1,667 ms (ngưỡng gây hại 5% của khung 33,3 ms, như bài).
KTC 95%: bootstrap theo ảnh (lấy lại ảnh có hoàn lại, tính lại toàn bộ kể cả D99), 2000 lần, seed 20261215. Phân vị: numpy 'linear'.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SEED, NBOOT, HARM = 20261215, 2000, 0.05 * 1000 / 30  # 1.6667 ms


def load(run: Path):
    by = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))  # backend -> group -> image -> [ms]
    with open(run / 'raw_P1_cpu2.jsonl', encoding='utf-8') as f:
        for line in f:
            if '"pipeline"' not in line:
                continue
            r = json.loads(line)
            if r.get('kind') != 'pipeline':
                continue
            g = 'clean' if r['arm'].startswith('clean') else r['method']
            by[r['backend']][g][r['image_id']].append(r['total_ns'] / 1e6)
    return by


def metrics(clean, att):
    q = np.percentile(clean, [50, 95, 99]), np.percentile(att, [50, 95, 99])
    d99 = q[0][2]
    return dict(clean_p50=q[0][0], clean_p95=q[0][1], clean_p99=d99, att_p50=q[1][0], att_p95=q[1][1], att_p99=q[1][2],
                d_p50=q[1][0] - q[0][0], d_p95=q[1][1] - q[0][1], d_p99=q[1][2] - q[0][2],
                miss_D99=float(np.mean(att > d99)), miss_D99_clean=float(np.mean(clean > d99)),
                miss_D99_harm=float(np.mean(att > d99 + HARM)), miss_D99_harm_clean=float(np.mean(clean > d99 + HARM)))


def cell(by_g, method, rng):
    imgs = sorted(set(by_g['clean']) & set(by_g[method]))
    C = [np.asarray(by_g['clean'][i]) for i in imgs]
    A = [np.asarray(by_g[method][i]) for i in imgs]
    point = metrics(np.concatenate(C), np.concatenate(A))
    boots = defaultdict(list)
    for _ in range(NBOOT):
        idx = rng.integers(0, len(imgs), len(imgs))
        m = metrics(np.concatenate([C[i] for i in idx]), np.concatenate([A[i] for i in idx]))
        for k, v in m.items():
            boots[k].append(v)
    out = {k: dict(point=v, ci95=[float(np.percentile(boots[k], 2.5)), float(np.percentile(boots[k], 97.5))]) for k, v in point.items()}
    out['n_images'] = len(imgs)
    out['n_calls_clean'] = int(sum(len(c) for c in C))
    out['n_calls_attack'] = int(sum(len(a) for a in A))
    return out


def main():
    dst = Path(sys.argv[1])
    rng = np.random.default_rng(SEED)
    res = dict(analysis='tail latency and deadline-relative misses of the whole-image attacks (post hoc, review 15/12/2026)',
               bootstrap='images, with replacement', n_boot=NBOOT, seed=SEED, harm_ms=HARM, quantile_method='numpy linear', sessions={})
    for arg in sys.argv[2:]:
        label, run = arg.split('=', 1)
        by = load(Path(run))
        res['sessions'][label] = {f'{m}|{be}': cell(by[be], m, rng) for be in sorted(by) for m in ('overload', 'phantom_sponges')}
        for k, v in res['sessions'][label].items():
            print(label, k, 'd_p99 %.2f [%.2f, %.2f]' % (v['d_p99']['point'], *v['d_p99']['ci95']),
                  'miss_D99 %.3f (clean %.3f)' % (v['miss_D99']['point'], v['miss_D99_clean']['point']),
                  'miss_D99+harm %.3f' % v['miss_D99_harm']['point'], flush=True)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
