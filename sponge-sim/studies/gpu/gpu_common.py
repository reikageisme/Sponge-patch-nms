"""Dùng chung cho các runner GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026, CHƯA chạy trên GPU thật.

- `UltraDev`: bản sao của `Ultra` trong `src/sponge_sim/backends.py` (không sửa file đó) chỉ khác: các tensor tạo mới trong prepare()/run()
  nằm trên cùng thiết bị với đầu vào (bản gốc tạo trên CPU nên lỗi khi đầu vào ở CUDA). Ba backend còn lại dùng nguyên bản (đã theo thiết bị).
- `setup_device()`: đọc SPONGE_DEVICE (mặc định cuda), tắt TF32 và cudnn.benchmark để giữ FP32 đúng như CPU và tránh tự dò thuật toán.
- `sync(dev)`: torch.cuda.synchronize cho CUDA (truyền vào `timing.timed(..., sync=...)` và gọi trước mỗi mốc thời gian lồng), None cho CPU.
- `gpu_reference_ms()`: benchmark tham chiếu trên GPU (matmul 2048, đồng bộ) để bắt trôi xung GPU, song song với `timing.reference_ms()` của CPU.
"""
from __future__ import annotations

import os
import subprocess
import time

import torch

from sponge_sim.backends import BACKENDS, Ultra


class UltraDev(Ultra):
    def prepare(self, boxes, scores, classes, nc=80):
        n, dev = len(scores), boxes.device
        xywh = torch.empty_like(boxes)
        xywh[:, 0] = (boxes[:, 0] + boxes[:, 2]) / 2
        xywh[:, 1] = (boxes[:, 1] + boxes[:, 3]) / 2
        xywh[:, 2] = boxes[:, 2] - boxes[:, 0]
        xywh[:, 3] = boxes[:, 3] - boxes[:, 1]
        cls_scores = torch.zeros(nc, n, device=dev)
        if n:
            cls_scores[classes.long(), torch.arange(n, device=dev)] = scores
        head = torch.cat([xywh.T, cls_scores], 0)[None].contiguous()
        if n == 6:
            head = torch.cat([head, torch.zeros(1, head.shape[1], 1, device=dev)], 2).contiguous()
        return (head, nc)

    def run(self, p, iou):
        if p[0].shape[-1] == 0:
            return torch.zeros(0, dtype=torch.long, device=p[0].device)
        return super().run(p, iou)


BACKENDS_DEV = {**BACKENDS, 'ultra_native': UltraDev(agnostic=False)}


def setup_device() -> torch.device:
    dev = torch.device(os.environ.get('SPONGE_DEVICE', 'cuda'))
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    if dev.type == 'cuda' and not torch.cuda.is_available():
        raise SystemExit('SPONGE_DEVICE=cuda nhưng torch.cuda.is_available() = False')
    return dev


def sync(dev):
    return torch.cuda.synchronize if dev.type == 'cuda' else None


def mark(dev) -> int:
    """Mốc thời gian lồng: đồng bộ thiết bị rồi đọc đồng hồ."""
    if dev.type == 'cuda':
        torch.cuda.synchronize()
    return time.perf_counter_ns()


_A = None


def gpu_reference_ms(dev, repeats: int = 15) -> float | None:
    global _A
    if dev.type != 'cuda':
        return None
    if _A is None:
        _A = torch.randn(2048, 2048, generator=torch.Generator().manual_seed(0)).to(dev)
    ts = []
    for _ in range(repeats + 3):
        torch.cuda.synchronize()
        t0 = time.perf_counter_ns()
        for _ in range(10):
            _A @ _A
        torch.cuda.synchronize()
        ts.append((time.perf_counter_ns() - t0) / 1e6)
    ts = sorted(ts[3:])
    return ts[len(ts) // 2]


def device_info(dev) -> dict:
    info = dict(device=str(dev), torch=torch.__version__, cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version(),
                tf32_matmul=torch.backends.cuda.matmul.allow_tf32, tf32_cudnn=torch.backends.cudnn.allow_tf32,
                cudnn_benchmark=torch.backends.cudnn.benchmark)
    if dev.type == 'cuda':
        info['gpu'] = torch.cuda.get_device_name(dev)
        info['capability'] = list(torch.cuda.get_device_capability(dev))
        try:
            info['nvidia_smi'] = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version,clocks.sm,clocks.mem,temperature.gpu',
                                                 '--format=csv,noheader'], capture_output=True, text=True, check=True).stdout.strip()
        except Exception as e:  # chỉ ghi
            info['nvidia_smi'] = repr(e)
    return info
