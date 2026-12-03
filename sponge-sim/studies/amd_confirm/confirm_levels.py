"""Endpoint mô tả của PREREG_AMD_CONFIRM_20261203.md (tag prereg-amd-confirm-20261203), viết 03/12/2026 trong lúc phiên chính đang chạy
(trước khi thấy số đo của phiên chính). Cùng cách tính với `studies/review_20261127/revision_posthoc.py:levels` (sha256 của file đó được ghi
vào đầu ra), chỉ đổi nguồn dữ liệu sang phiên xác nhận; không sửa file cũ, dùng lại `two_means`/`bimodal` của `diag_posthoc.py`.

    python -X utf8 sponge-sim/studies/amd_confirm/confirm_levels.py <thư mục full-01> <file json đầu ra>

1. E12-M, 640 px: điểm cắt 2-means trên mọi lần gọi nhánh sạch (cờ hai mức như diag_posthoc), rồi theo từng backend: điểm cắt từ nhánh sạch
   của backend đó và tỷ lệ lần gọi ở mức chậm theo nhánh (PREREG: endpoint phụ, mô tả).
2. E10-C: số lần gọi toàn trình, số lần có page fault (minflt) khác 0 và giá trị lớn nhất (PREREG endpoint (e), mô tả).
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('diag', SIM / 'studies' / 'review_20261127' / 'diag_posthoc.py')
diag = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(diag)


def lines(path: Path):
    op = gzip.open if path.suffix == '.gz' else open
    with op(path, 'rt', encoding='utf-8') as f:
        yield from f


def raw(run: Path) -> Path:
    p = run / 'raw_P1_cpu2.jsonl'
    return p if p.exists() else p.with_suffix('.jsonl.gz')


def main():
    full, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    out = dict(source_method='studies/review_20261127/revision_posthoc.py:levels',
               source_sha256={n: hashlib.sha256((SIM / 'studies' / 'review_20261127' / n).read_bytes()).hexdigest()
                              for n in ('revision_posthoc.py', 'diag_posthoc.py')})
    rows = []
    for line in lines(raw(full / 'e12m' / 'run')):
        if '"pipeline"' in line:
            r = json.loads(line)
            if r.get('kind') == 'pipeline' and r['canvas'] == 640:
                rows.append(r)
    allclean = [r['total_ns'] / 1e6 for r in rows if r['arm'].startswith('clean')]
    tm = diag.two_means(allclean)
    out['e12m_640_pipeline_calls'] = len(rows)
    out['e12m_640_clean'] = dict(split=tm, bimodal_flag=diag.bimodal(tm))
    for be in sorted({r['backend'] for r in rows}):
        cut = diag.two_means([r['total_ns'] / 1e6 for r in rows if r['backend'] == be and r['arm'].startswith('clean')])['cut_ms']
        by = defaultdict(list)
        for r in rows:
            if r['backend'] == be:
                by[r['arm']].append(r['total_ns'] / 1e6 > cut)
        share = {a: sum(v) / len(v) for a, v in sorted(by.items())}
        clean = [v for a, v in share.items() if a.startswith('clean')]
        patch = [v for a, v in share.items() if not a.startswith('clean')]
        out[f'e12m_640_share_slow|{be}'] = share
        out[f'e12m_640_gap_pp|{be}'] = dict(clean_range=[min(clean), max(clean)], patch_range=[min(patch), max(patch)],
                                            max_abs_gap_pp=100 * max(abs(c - p) for c in clean for p in patch))
    f = [json.loads(l)['minflt'] for l in lines(raw(full / 'e10c' / 'run')) if '"pipeline"' in l and json.loads(l).get('kind') == 'pipeline']
    out['e10c_pipeline_calls'] = len(f)
    out['e10c_calls_with_faults'] = sum(1 for x in f if x)
    out['e10c_share_calls_with_faults'] = out['e10c_calls_with_faults'] / len(f)
    out['e10c_max_faults'] = max(f)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print(json.dumps(out, indent=1, default=str)[:4000])


if __name__ == '__main__':
    main()
