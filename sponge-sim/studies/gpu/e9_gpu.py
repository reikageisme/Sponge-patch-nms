"""E9G — tiêm ứng viên vào toàn pipeline trên GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026, CHƯA chạy trên GPU thật.

Chép worker từ `studies/e9_pipeline/run.py` (sha256 a71e263ae756a839fc31ce2707b0f6076ae0e592de2030bd4b98141100e1d565, giữ nguyên) và dùng lại
`cells`, `inject_seed`, `image_ids` của nó (nạp module). Cấu hình = E9-R (`studies/e9r_pipeline_finegrid/run.py`: lưới 320 px
{0,10,30,50,100,300,1000,2100}, 640 px {0,10,30,50,100,300,1000,3000,8400}, 3 hình học, có/không cap 300, 4 backend, 20 ảnh).
Khác biệt: mô hình, ảnh và tập ứng viên tiêm ở thiết bị SPONGE_DEVICE; mọi phép đo dùng `sync` (torch.cuda.synchronize trước t0 và t1);
backend Ultralytics dùng `UltraDev` (tensor tạo mới cùng thiết bị); seed thứ tự mới 9402/9403; thêm benchmark tham chiếu GPU.
Lược đồ raw giữ như E9 để `e9_pipeline/analyze.py` và `n_harm_e9r.py` đọc được.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
import time
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
_spec = importlib.util.spec_from_file_location('e9run', SIM / 'studies' / 'e9_pipeline' / 'run.py')
e9 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e9)

CONFIG = {**e9.CONFIG, 'experiment': 'E9G', 'cell_order_seed': 9402, 'latin_seed': 9403,
          'canvases': [dict(canvas=320, anchors=2100, n=[0, 10, 30, 50, 100, 300, 1000, 2100], warmup=1, repeats=5),
                       dict(canvas=640, anchors=8400, n=[0, 10, 30, 50, 100, 300, 1000, 3000, 8400], warmup=1, repeats=3)]}


def worker(run_dir, cfg):
    from sponge_sim import hw
    cpus = hw.profiles(hw.cpu_topology())[cfg['profile']]
    readback = hw.pin(cpus)
    import torch
    torch.set_num_interop_threads(1)
    verify = hw.verify_pin(cpus, min_effective=cfg['min_effective'])
    torch.set_num_threads(len(cpus))
    import gpu_common as gc_
    dev = gc_.setup_device()
    s = gc_.sync(dev)
    from ultralytics import YOLO
    from sponge_sim import attacks_provenance as ap_, inject, provenance as pv, timing
    from sponge_sim.cohorts import REPO
    BK = gc_.BACKENDS_DEV
    w = timing.JsonlWriter(run_dir / f'raw_{cfg["profile"]}.jsonl')
    w.write(dict(kind='pin', profile=cfg['profile'], allowed=cpus, readback=readback, verify=verify, torch_threads=torch.get_num_threads(),
                 device_info=gc_.device_info(dev)))
    if not verify['passed']:
        w.close()
        raise SystemExit('verify ghim FAIL -> dừng')
    data = REPO / 'outputs/datasets/coco_val2017_extended'
    names = {im['id']: im['file_name'] for im in json.loads((data / 'instances_subset.json').read_text(encoding='utf-8'))['images']}
    model = YOLO(str(REPO / 'yolov8n.pt')).model.eval().float().to(dev)
    ids = e9.image_ids(cfg['n_images'])
    injected = {}
    for c in cfg['canvases']:
        for g in e9.cells(cfg, c):
            key = (g['anchors'], g['n'], g['geometry'])
            if key not in injected:
                seed = e9.inject_seed(cfg, g['anchors'], g['n'], cfg['nc'], g['geometry'])
                decoded, meta = inject.make(g['n'], g['geometry'], seed, anchors=g['anchors'], tau=cfg['tau'], nc=cfg['nc'])
                injected[key] = (decoded.to(dev), meta, seed)
    n_cells = sum(len(e9.cells(cfg, c)) for c in cfg['canvases']) * len(ids)
    orders = timing.latin_blocks(cfg['backends'], n_cells, cfg['latin_seed'])
    order_k, block = 0, -1
    ref0, gref0 = timing.reference_ms(), gc_.gpu_reference_ms(dev)

    def ref_row(b):
        g = gc_.gpu_reference_ms(dev)
        return dict(kind='reference', block=b, **timing.drift(timing.reference_ms(), ref0), gpu_ref_ms=g,
                    gpu_rel_change=None if g is None else g / gref0 - 1, wall_utc=time.time())
    for c in cfg['canvases']:
        for ii, image_id in enumerate(ids):
            if ii % cfg['images_per_block'] == 0:
                block += 1
                w.write(ref_row(block))
            image = ap_.load_image_canvas(data / 'images' / names[image_id], c['canvas']).to(dev)
            cs = e9.cells(cfg, c)
            random.Random(cfg['cell_order_seed'] + image_id).shuffle(cs)
            for g in cs:
                decoded, meta, seed = injected[(g['anchors'], g['n'], g['geometry'])]
                active, n_tau = pv.tau_filter(decoded, cfg['tau'], g['cap'])
                assert n_tau == g['n']
                boxes, scores, classes = active[:, :4].contiguous(), active[:, 4].contiguous(), active[:, 5].contiguous()
                order = orders[order_k]
                order_k += 1
                for rep in range(-c['warmup'], c['repeats']):
                    for name in order:
                        b = BK[name]

                        def full():
                            with torch.no_grad():
                                raw = model(image)
                            raw = raw[0] if isinstance(raw, (tuple, list)) else raw
                            _ = raw.shape
                            act, _n = pv.tau_filter(decoded, cfg['tau'], g['cap'])
                            return b.run(b.prepare(act[:, :4], act[:, 4], act[:, 5], cfg['nc']), cfg['iou'])
                        tt_total = timing.timed(full, sync=s)[0]
                        tt = timing.timed(pv.tau_filter, setup=lambda: (decoded, cfg['tau'], g['cap']), sync=s)[0]
                        tn = timing.timed(b.run, setup=lambda: (b.prepare(boxes, scores, classes, cfg['nc']), cfg['iou']), sync=s)[0]
                        if rep < 0:
                            continue
                        w.write(dict(kind='cell', profile=cfg['profile'], block=block, image_id=image_id, rep=rep, backend=name,
                                     canvas=g['canvas'], anchors=g['anchors'], n=g['n'], geometry=g['geometry'], cap=g['cap'], copy=g['copy'],
                                     nc=cfg['nc'], total_ns=tt_total['ns'], tau_ns=tt['ns'], nms_ns=tn['ns'],
                                     nms_input=len(scores), kept=len(tn['result']), miss=tt_total['ns'] / 1e6 > cfg['deadline_ms'],
                                     inject_sha256=meta['sha256'], inject_seed=seed, wall_utc=tt_total['wall_utc']))
    w.write(ref_row('end'))
    w.write(dict(kind='pin_end', verify=hw.verify_pin(cpus, min_effective=cfg['min_effective'])))
    w.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--worker', action='store_true')
    a = ap.parse_args()
    run_dir = Path(a.run_dir)
    cfg = {**CONFIG, **(e9.SMOKE if a.smoke else {}), 'smoke': a.smoke}
    if a.worker:
        worker(run_dir, cfg)
        return
    run_dir.mkdir(parents=True, exist_ok=False)
    from sponge_sim import manifest
    n_cells = {c['canvas']: len(e9.cells(cfg, c)) for c in cfg['canvases']}
    manifest.write(run_dir / 'manifest.json', manifest.build({**cfg, 'cells_per_image': n_cells},
                                                             extra_files=[SIM / 'studies' / 'e9_pipeline' / 'run.py',
                                                                          Path(__file__).resolve().parent / 'gpu_common.py']))
    t0 = time.time()
    subprocess.run([sys.executable, '-X', 'utf8', __file__, '--run-dir', str(run_dir), '--worker'] + (['--smoke'] if a.smoke else []), check=True)
    print(f'[E9G] xong sau {time.time() - t0:.1f}s', flush=True)
    print('[E9G] DONE', flush=True)


if __name__ == '__main__':
    main()
