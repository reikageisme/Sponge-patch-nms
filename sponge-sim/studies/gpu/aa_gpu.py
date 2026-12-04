"""A/A trên GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026, CHƯA chạy trên GPU thật.

Chép phần worker từ `studies/e5_protocol/run.py` (sha256 a2e2cb8e3706942ddf6ee29a3bcfeac2056f2dda67e2ddce75c2bd790248b893, file đó giữ
nguyên); dùng lại IMAGE_IDS và CONFIG của nó (nạp module). Khác biệt:
  1. Mô hình và mọi tensor ở thiết bị SPONGE_DEVICE (mặc định cuda); giai đoạn `pre` gồm nạp ảnh + chép sang GPU.
  2. Mỗi giai đoạn và `total` đo với `sync` = torch.cuda.synchronize trước t0 và trước t1 (kernel CUDA bất đồng bộ).
  3. Một profile duy nhất `P1_cpu2` (luồng host ghim theo SPONGE_PROFILES), không --require-lock (khóa GPU kiểm bằng lock_gpu.py ở runner).
  4. Thêm benchmark tham chiếu GPU vào mỗi bản ghi `reference` (gpu_ref_ms) và thông tin thiết bị vào bản ghi `pin`.
Lược đồ raw giữ như E5 để `e5_protocol/analyze.py` đọc được.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
import time
from functools import partial
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
_spec = importlib.util.spec_from_file_location('e5run', SIM / 'studies' / 'e5_protocol' / 'run.py')
e5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e5)

CONFIG = {**e5.CONFIG, 'experiment': 'AAG', 'profiles': ['P1_cpu2'],
          'total_definition': 'load_image -> to(device) -> forward -> decode -> tau -> torch_pure NMS, đồng bộ CUDA, một lần gọi'}
PROFILE = 'P1_cpu2'


def worker(run_dir: Path, cfg: dict):
    from sponge_sim import hw
    cpus = hw.profiles(hw.cpu_topology())[PROFILE]
    readback = hw.pin(cpus)
    import torch
    torch.set_num_interop_threads(cfg['interop_threads'])
    verify = hw.verify_pin(cpus, min_effective=0.5)
    torch.set_num_threads(len(cpus))
    import gpu_common as gc_
    dev = gc_.setup_device()
    s = gc_.sync(dev)
    from ultralytics import YOLO
    from sponge_sim import provenance as pv, timing
    from sponge_sim.cohorts import REPO
    writer = timing.JsonlWriter(run_dir / f'raw_{PROFILE}.jsonl')
    writer.write(dict(kind='pin', profile=PROFILE, allowed=cpus, readback=readback, verify=verify, torch_threads=torch.get_num_threads(),
                      interop=torch.get_num_interop_threads(), device_info=gc_.device_info(dev)))
    if not verify['passed']:
        writer.close()
        raise SystemExit('verify ghim FAIL -> dừng')
    data = REPO / 'outputs/datasets/coco_val2017_extended'
    names = {im['id']: im['file_name'] for im in json.loads((data / 'instances_subset.json').read_text(encoding='utf-8'))['images']}
    model = YOLO(str(REPO / 'yolov8n.pt')).model.eval().float().to(dev)
    ids = e5.IMAGE_IDS[:cfg['n_images']]
    tp, tv = gc_.BACKENDS_DEV['torch_pure'], gc_.BACKENDS_DEV['tv_nms']
    rng = random.Random(cfg['label_order_seed'] + cpus[0])
    canvas = cfg.get('canvas', 320)
    load_cpu = pv.load_image if canvas == 320 else partial(pv.load_image, canvas=canvas)

    def load(p):
        return load_cpu(p).to(dev)

    def total(p):
        im = load(p)
        r = model(im)
        r = r[0] if isinstance(r, (tuple, list)) else r
        act, _ = pv.tau_filter(pv.decode(r[0]), cfg['tau'], cfg['cap'])
        return tp.run((act[:, :4], act[:, 4]), cfg['iou'])

    def one_rep(path):
        out = {}

        def t(name, fn, *a):
            r = timing.timed(fn, setup=lambda: a, repeats=1, sync=s)[0]
            out[name] = r['ns']
            return r['result']
        with torch.no_grad():
            image = t('pre', load, path)
            raw = t('forward', model, image)
            raw = raw[0] if isinstance(raw, (tuple, list)) else raw
            decoded = t('decode', pv.decode, raw[0])
            active, n_tau = t('tau', pv.tau_filter, decoded, cfg['tau'], cfg['cap'])
            boxes, scores, classes = active[:, :4], active[:, 4], active[:, 5]
            t('nms_torch_pure', tp.run, tp.prepare(boxes, scores, classes), cfg['iou'])
            t('nms_tv_nms', tv.run, tv.prepare(boxes, scores, classes), cfg['iou'])
            t('total', total, path)
        return out, n_tau

    ref0, gref0 = timing.reference_ms(), gc_.gpu_reference_ms(dev)

    def ref_row(b):
        g = gc_.gpu_reference_ms(dev)
        return dict(kind='reference', profile=PROFILE, block=b, **timing.drift(timing.reference_ms(), ref0), gpu_ref_ms=g,
                    gpu_rel_change=None if g is None else g / gref0 - 1, wall_utc=time.time())
    blocks = [ids[i:i + cfg['block_size']] for i in range(0, len(ids), cfg['block_size'])]
    for b, block in enumerate(blocks):
        writer.write(ref_row(b))
        for image_id in block:
            path = data / 'images' / names[image_id]
            for _ in range(cfg['warmup_per_image']):
                one_rep(path)
            seq = ['A', 'B', 'B', 'A'] if rng.random() < .5 else ['B', 'A', 'A', 'B']
            seq = (seq * (2 * cfg['repeats'] // 4 + 1))[:2 * cfg['repeats']]
            for k, label in enumerate(seq):
                stages, n_tau = one_rep(path)
                writer.write(dict(kind='measure', profile=PROFILE, block=b, image_id=image_id, label=label, seq_index=k, n_tau=n_tau,
                                  stages_ns=stages, wall_utc=time.time()))
    writer.write(ref_row('end'))
    writer.write(dict(kind='pin_end', profile=PROFILE, verify=hw.verify_pin(cpus, min_effective=0.5), wall_utc=time.time()))
    writer.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--worker', action='store_true')
    ap.add_argument('--canvas', type=int, default=320)
    a = ap.parse_args()
    run_dir = Path(a.run_dir)
    cfg = {**CONFIG, **(e5.SMOKE if a.smoke else {}), 'smoke': a.smoke, 'canvas': a.canvas}
    if a.worker:
        worker(run_dir, cfg)
        return
    run_dir.mkdir(parents=True, exist_ok=False)
    from sponge_sim import manifest
    manifest.write(run_dir / 'manifest.json', manifest.build(cfg, extra_files=[SIM / 'studies' / 'e5_protocol' / 'run.py',
                                                                                Path(__file__).resolve().parent / 'gpu_common.py']))
    t0 = time.time()
    cmd = [sys.executable, '-X', 'utf8', __file__, '--run-dir', str(run_dir), '--worker', '--canvas', str(a.canvas)] + (['--smoke'] if a.smoke else [])
    subprocess.run(cmd, check=True)
    print(f'[AAG] xong sau {time.time() - t0:.1f}s', flush=True)
    print('[AAG] DONE', flush=True)


if __name__ == '__main__':
    main()
