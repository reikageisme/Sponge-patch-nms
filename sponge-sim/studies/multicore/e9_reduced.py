"""E9 rút gọn cho phiên nhiều lõi (DRAFT_PREREG_AMD_MULTICORE_20261203.md, góp ý số 6: chỉ một lõi, một luồng).

Dùng LẠI nguyên worker của `sponge-sim/studies/e9_pipeline/run.py` (sha256 a71e263ae756a839fc31ce2707b0f6076ae0e592de2030bd4b98141100e1d565
ngày 03/12/2026), không chép, không sửa file đó: nạp module rồi gọi `worker(run_dir, cfg)` với cấu hình dưới đây (cùng cách làm với
`studies/e9r_pipeline_finegrid/run.py`). Khác biệt so với E9:
  - chỉ 320 px, N ∈ {0, 10, 100, 1000, 2100}; hình học rời nhau và trộn; 4 backend, 20 ảnh, có và không cap 300 như E9;
  - tên thí nghiệm E9MC và seed thứ tự mới (9302/9303).
Số lõi KHÔNG nằm trong file này: worker ghim theo `SPONGE_PROFILES` (tên profile vẫn là `P1_cpu2`, danh sách CPU do
`run_multicore.sh` đặt) và gọi `torch.set_num_threads(len(cpus))`. Danh sách CPU thực tế được ghi vào manifest (`cpus_from_env`).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM / 'src'))
_spec = importlib.util.spec_from_file_location('e9run', SIM / 'studies' / 'e9_pipeline' / 'run.py')
e9 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e9)

CONFIG = {**e9.CONFIG, 'experiment': 'E9MC', 'cell_order_seed': 9302, 'latin_seed': 9303,
          'geometries': ['disjoint', 'mixed'],
          'canvases': [dict(canvas=320, anchors=2100, n=[0, 10, 100, 1000, 2100], warmup=1, repeats=5)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--worker', action='store_true')
    a = ap.parse_args()
    run_dir = Path(a.run_dir)
    cfg = {**CONFIG, **(e9.SMOKE if a.smoke else {}), 'smoke': a.smoke,
           'cpus_from_env': json.loads(os.environ.get('SPONGE_PROFILES', '{}')).get(CONFIG['profile'])}
    if a.worker:
        e9.worker(run_dir, cfg)
        return
    if not cfg['cpus_from_env']:
        raise SystemExit('đặt SPONGE_PROFILES={"P1_cpu2": [...]} (run_multicore.sh làm việc này)')
    run_dir.mkdir(parents=True, exist_ok=False)
    from sponge_sim import manifest
    n_cells = {c['canvas']: len(e9.cells(cfg, c)) for c in cfg['canvases']}
    manifest.write(run_dir / 'manifest.json', manifest.build({**cfg, 'cells_per_image': n_cells},
                                                             extra_files=[SIM / 'studies' / 'e9_pipeline' / 'run.py']))
    t0 = time.time()
    subprocess.run([sys.executable, '-X', 'utf8', __file__, '--run-dir', str(run_dir), '--worker'] + (['--smoke'] if a.smoke else []),
                   check=True)
    print(f'[E9MC] xong sau {time.time() - t0:.1f}s', flush=True)
    print('[E9MC] DONE', flush=True)


if __name__ == '__main__':
    main()
