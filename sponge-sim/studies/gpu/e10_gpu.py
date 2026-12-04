"""E10G — tấn công toàn ảnh (Overload / Phantom Sponges, YOLOv5s, 640 px) trên GPU (DRAFT_PREREG_GPU_20261204.md).
Viết 04/12/2026, CHƯA chạy trên GPU thật.

Chép worker từ `studies/e10r_reference_rerun/run.py` (sha256 4c02424b426c5fc5ddfc3e496b7982a7718d40dd852a17cf513094060f61fdfe, giữ nguyên)
và dùng lại CONFIG, MALLOC_ENV, image_ids, faults của nó (nạp module). Thiết lập như E10-C: ngưỡng glibc cố định (luôn bật), 3 + 20 lần,
mốc thời gian lồng sau forward / decode / lọc tau / NMS. Khác biệt:
  1. Mô hình, ảnh và nhiễu loạn ở thiết bị SPONGE_DEVICE; mỗi mốc thời gian lồng gọi torch.cuda.synchronize trước khi đọc đồng hồ
     (`gpu_common.mark`), micro NMS và toàn trình đo với `sync`.
  2. Backend Ultralytics dùng `UltraDev`. Tên thí nghiệm E10G, seed thứ tự mới 10402/10403. Thêm benchmark tham chiếu GPU.
Lược đồ raw giữ như E10-R để `e10_reference/analyze.py` và `e10r_reference_rerun/analyze_new.py` đọc được.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
_spec = importlib.util.spec_from_file_location('e10r', SIM / 'studies' / 'e10r_reference_rerun' / 'run.py')
e10r = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e10r)

CONFIG = {**e10r.CONFIG, 'experiment': 'E10G', 'order_seed': 10402, 'latin_seed': 10403, 'malloc_fixed': True}


def worker(run_dir, cfg):
    from sponge_sim import hw
    cpus = hw.profiles(hw.cpu_topology())[cfg['profile']]
    readback = hw.pin(cpus)
    import numpy as np
    import torch
    torch.set_num_interop_threads(1)
    verify = hw.verify_pin(cpus, min_effective=cfg['min_effective'])
    torch.set_num_threads(len(cpus))
    import gpu_common as gc_
    dev = gc_.setup_device()
    s = gc_.sync(dev)
    from sponge_sim import provenance as pv, timing, yolov5_ref
    from sponge_sim.cohorts import REPO
    BK = gc_.BACKENDS_DEV
    faults = e10r.faults
    w = timing.JsonlWriter(run_dir / f'raw_{cfg["profile"]}.jsonl')
    w.write(dict(kind='pin', profile=cfg['profile'], allowed=cpus, readback=readback, verify=verify, torch_threads=torch.get_num_threads(),
                 malloc_env={k: os.environ.get(k) for k in e10r.MALLOC_ENV}, device_info=gc_.device_info(dev)))
    if not verify['passed']:
        w.close()
        raise SystemExit('verify ghim FAIL -> dừng')
    model, LoadImages = yolov5_ref.load()  # kiểm SHA-256 trọng số YOLOv5s, fail-closed
    model = model.to(dev)
    pert = {}
    ref = REPO / 'outputs/extended_q1_20261002/reference'
    for m in cfg['methods']:
        for sd in cfg['seeds']:
            rec = json.loads((ref / f'{m}_seed{sd}.json').read_text(encoding='utf-8'))
            path = REPO / rec['perturbation_file'].replace('\\', '/')
            if yolov5_ref.sha256(path) != rec['trained_float_perturbation_sha256']:
                raise SystemExit(f'SHA256 nhiễu loạn lệch bản ghi: {m} seed {sd}')
            pert[(m, sd)] = torch.from_numpy(np.load(path)).to(dev)
    w.write(dict(kind='perturbations', items={f'{m}|{sd}': yolov5_ref.sha256(REPO / json.loads((ref / f'{m}_seed{sd}.json').read_text(encoding='utf-8'))['perturbation_file'].replace('\\', '/'))
                                              for m, sd in pert}))
    data = REPO / 'outputs/datasets/coco_val2017_extended'
    names = {im['id']: im['file_name'] for im in json.loads((data / 'instances_subset.json').read_text(encoding='utf-8'))['images']}
    ids = e10r.image_ids(cfg['n_images'])
    arms = [('clean_a', None, None), ('clean_b', None, None)] + [(m, m, sd) for m in cfg['methods'] for sd in cfg['seeds']]
    rng = random.Random(cfg['order_seed'])
    orders = timing.latin_blocks(cfg['micro_backends'], len(ids) * len(arms), cfg['latin_seed'])
    porders = timing.latin_blocks(cfg['pipeline_backends'], len(ids) * len(arms), cfg['latin_seed'] + 1)
    k = 0
    ref0, gref0 = timing.reference_ms(), gc_.gpu_reference_ms(dev)

    def ref_row(b):
        g = gc_.gpu_reference_ms(dev)
        return dict(kind='reference', block=b, **timing.drift(timing.reference_ms(), ref0), gpu_ref_ms=g,
                    gpu_rel_change=None if g is None else g / gref0 - 1, wall_utc=time.time())
    for ii, image_id in enumerate(ids):
        if ii % cfg['images_per_block'] == 0:
            w.write(ref_row(ii // cfg['images_per_block']))
        loader = LoadImages(str(data / 'images' / names[image_id]), img_size=640, stride=32, auto=False)
        _, im, _, _, _ = next(iter(loader))
        clean = (torch.from_numpy(im).float()[None] / 255).to(dev)
        units = arms[:]
        rng.shuffle(units)
        for name, m, sd in units:
            image = clean if m is None else (clean + pert[(m, sd)][None]).clamp(0, 1)
            with torch.no_grad():
                raw = model(image)[0][0]
            decoded = yolov5_ref.decode(raw)
            n_by_tau = {str(t): int((decoded[:, 4] > t).sum()) for t in cfg['tau_list']}
            active, _ = pv.tau_filter(decoded, cfg['tau_nms'], None)
            boxes, scores, classes = active[:, :4].contiguous(), active[:, 4].contiguous(), active[:, 5].contiguous()
            base = dict(profile=cfg['profile'], image_id=image_id, arm=name, method=m, seed=sd, block=ii // cfg['images_per_block'], n_by_tau=n_by_tau)
            for rep in range(-cfg['micro_warmup'], cfg['micro_repeats']):
                for be in orders[k]:
                    b = BK[be]
                    f0 = faults()
                    tn = timing.timed(b.run, setup=lambda: (b.prepare(boxes, scores, classes, cfg['nc']), cfg['iou']), sync=s)[0]
                    f1 = faults()
                    if rep >= 0:
                        w.write(dict(kind='micro', **base, rep=rep, backend=be, nms_input=len(scores), kept=len(tn['result']), nms_ns=tn['ns'],
                                     minflt=f1[0] - f0[0], majflt=f1[1] - f0[1], wall_utc=tn['wall_utc']))
            for rep in range(-cfg['pipeline_warmup'], cfg['pipeline_repeats']):
                for be in porders[k]:
                    b = BK[be]
                    marks = []

                    def full():
                        with torch.no_grad():
                            r = model(image)[0][0]
                        marks.append(gc_.mark(dev))
                        d = yolov5_ref.decode(r)
                        marks.append(gc_.mark(dev))
                        a, _n = pv.tau_filter(d, cfg['tau_nms'], None)
                        marks.append(gc_.mark(dev))
                        out = b.run(b.prepare(a[:, :4], a[:, 4], a[:, 5], cfg['nc']), cfg['iou'])
                        marks.append(gc_.mark(dev))
                        return out
                    f0 = faults()
                    tt = timing.timed(full, sync=s)[0]
                    f1 = faults()
                    if rep >= 0:
                        t0 = tt['t_start_ns']
                        w.write(dict(kind='pipeline', **base, rep=rep, backend=be, total_ns=tt['ns'],
                                     fwd_ns=marks[0] - t0, dec_ns=marks[1] - marks[0], flt_ns=marks[2] - marks[1], nms_in_ns=marks[3] - marks[2],
                                     minflt=f1[0] - f0[0], majflt=f1[1] - f0[1], wall_utc=tt['wall_utc']))
            k += 1
    w.write(ref_row('end'))
    w.write(dict(kind='pin_end', verify=hw.verify_pin(cpus, min_effective=cfg['min_effective'])))
    w.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--worker', action='store_true')
    ap.add_argument('--n-images', type=int, default=None)
    a = ap.parse_args()
    run_dir = Path(a.run_dir)
    cfg = {**CONFIG, **(e10r.SMOKE if a.smoke else {}), 'smoke': a.smoke}
    if a.n_images is not None and not a.smoke:
        cfg['n_images'] = a.n_images
    if a.worker:
        worker(run_dir, cfg)
        return
    run_dir.mkdir(parents=True, exist_ok=False)
    from sponge_sim import manifest
    manifest.write(run_dir / 'manifest.json', manifest.build({**cfg, 'malloc_env': e10r.MALLOC_ENV},
                                                             extra_files=[SIM / 'src' / 'sponge_sim' / 'yolov5_ref.py',
                                                                          SIM / 'studies' / 'e10r_reference_rerun' / 'run.py',
                                                                          Path(__file__).resolve().parent / 'gpu_common.py']))
    env = {**os.environ, **e10r.MALLOC_ENV}
    args = ['--run-dir', str(run_dir), '--worker'] + (['--smoke'] if a.smoke else []) + ['--n-images', str(cfg['n_images'])]
    t0 = time.time()
    subprocess.run([sys.executable, '-X', 'utf8', '-B', __file__] + args, check=True, env=env)
    print(f'[E10G] xong sau {time.time() - t0:.1f}s', flush=True)
    print('[E10G] DONE', flush=True)


if __name__ == '__main__':
    main()
