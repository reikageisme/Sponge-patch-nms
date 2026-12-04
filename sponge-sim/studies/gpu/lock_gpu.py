"""Khóa và kiểm xung GPU NVIDIA cho phiên GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026, CHƯA chạy trên GPU thật.

Tương tự `studies/linux_profile/lock_env_multi.py` cho CPU nhưng dùng `nvidia-smi` (không sửa file nào cũ):
  sudo python lock_gpu.py status
  sudo python lock_gpu.py lock auto|<sm_mhz> [--mem auto|<mhz>|none]   # lưu trạng thái gốc vào /run/sponge-gpu-lock/original.json
  sudo python lock_gpu.py verify [--seconds 10]                         # tải matmul CUDA, lấy mẫu nvidia-smi mỗi 200 ms
  sudo python lock_gpu.py unlock                                        # trả lại xung và persistence mode gốc
`auto` = xung ứng dụng mặc định (Default Applications Clocks, thường là xung cơ sở): đủ thấp để không chạm trần công suất/nhiệt
khi tải liên tục. Cổng verify (đăng ký trong PREREG): mọi mẫu SM trong ±1% mục tiêu, ≥ 90% mẫu có utilization.gpu ≥ 90%, và không
mẫu nào có lý do hạ xung thuộc nhóm công suất/nhiệt (SW/HW power cap, HW slowdown, thermal). Ghi mọi mẫu ra stdout (JSON).
Lỗi khi lock luôn tự khôi phục trạng thái gốc.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

STATE = Path('/run/sponge-gpu-lock')
FIELDS = ['index', 'name', 'driver_version', 'persistence_mode', 'clocks.sm', 'clocks.mem', 'clocks.max.sm', 'clocks.max.mem',
          'clocks.default_applications.graphics', 'clocks.default_applications.memory', 'utilization.gpu', 'temperature.gpu',
          'power.draw', 'power.limit', 'clocks_throttle_reasons.active']
BAD_REASONS = 0x4 | 0x8 | 0x20 | 0x40 | 0x80   # SW power cap, HW slowdown, SW thermal, HW thermal, HW power brake
LOAD = ("import torch,time,sys\nd=torch.device('cuda');a=torch.randn(4096,4096,device=d);t=time.time()+float(sys.argv[1])\n"
        "torch.backends.cuda.matmul.allow_tf32=False\nwhile time.time()<t:\n    b=a@a\n    torch.cuda.synchronize()\n")


def smi(*args: str) -> str:
    return subprocess.run(['nvidia-smi', *args], check=True, capture_output=True, text=True).stdout


def query(gpu: int = 0) -> dict:
    fields = FIELDS
    try:
        line = smi('-i', str(gpu), '--query-gpu=' + ','.join(fields), '--format=csv,noheader,nounits')
    except subprocess.CalledProcessError:  # driver mới đổi tên trường thành clocks_event_reasons.*
        fields = [f.replace('clocks_throttle_reasons', 'clocks_event_reasons') for f in FIELDS]
        line = smi('-i', str(gpu), '--query-gpu=' + ','.join(fields), '--format=csv,noheader,nounits')
    vals = [v.strip() for v in line.strip().splitlines()[0].split(',')]
    out = {}
    for k, v in zip(FIELDS, vals):
        if k in ('name', 'driver_version', 'persistence_mode'):
            out[k] = v
            continue
        try:
            out[k] = int(v, 16) if k == 'clocks_throttle_reasons.active' else float(v)
        except ValueError:
            out[k] = v
    return out


def lock(gpu: int, sm: str, mem: str) -> dict:
    STATE.mkdir(mode=0o700, exist_ok=True)
    saved = STATE / 'original.json'
    if saved.exists():
        raise SystemExit(f'{saved} đã có: GPU đang khóa, chạy unlock trước')
    orig = query(gpu)
    target_sm = int(orig['clocks.default_applications.graphics']) if sm == 'auto' else int(sm)
    target_mem = None if mem == 'none' else (int(orig['clocks.default_applications.memory']) if mem == 'auto' else int(mem))
    saved.write_text(json.dumps(dict(gpu=gpu, original=orig, target_sm=target_sm, target_mem=target_mem)), encoding='utf-8')
    try:
        smi('-i', str(gpu), '-pm', '1')
        smi('-i', str(gpu), '-lgc', f'{target_sm},{target_sm}')
        if target_mem is not None:
            smi('-i', str(gpu), '-lmc', f'{target_mem},{target_mem}')
    except Exception:
        unlock(gpu)
        raise
    return dict(locked=True, target_sm=target_sm, target_mem=target_mem, after=query(gpu))


def unlock(gpu: int) -> dict:
    saved = STATE / 'original.json'
    st = json.loads(saved.read_text(encoding='utf-8')) if saved.exists() else None
    errs = []
    for args in (['-rgc'], ['-rmc']):
        try:
            smi('-i', str(gpu), *args)
        except subprocess.CalledProcessError as e:  # -rmc không có trên một số GPU: ghi lại, không dừng
            errs.append(f'{args[0]}: {e.stderr.strip()[:200]}')
    if st and str(st['original']['persistence_mode']).lower().startswith('disabled'):
        smi('-i', str(gpu), '-pm', '0')
    if saved.exists():
        saved.unlink()
    return dict(unlocked=True, errors=errs, after=query(gpu))


def verify(gpu: int, seconds: float, tol_pct: float = 1.0) -> dict:
    st = json.loads((STATE / 'original.json').read_text(encoding='utf-8'))
    target = st['target_sm']
    load = subprocess.Popen([sys.executable, '-c', LOAD, str(seconds + 3)])
    try:
        time.sleep(2)  # để tải lên đủ
        samples, t_end = [], time.time() + seconds
        while time.time() < t_end:
            q = query(gpu)
            samples.append({k: q[k] for k in ('clocks.sm', 'clocks.mem', 'utilization.gpu', 'temperature.gpu', 'power.draw',
                                               'clocks_throttle_reasons.active')})
            time.sleep(0.2)
    finally:
        load.wait()
    sm = [s['clocks.sm'] for s in samples]
    busy = sum(s['utilization.gpu'] >= 90 for s in samples) / len(samples)
    bad = [s for s in samples if int(s['clocks_throttle_reasons.active']) & BAD_REASONS]
    mem_ok = st['target_mem'] is None or all(abs(s['clocks.mem'] - st['target_mem']) <= st['target_mem'] * tol_pct / 100 for s in samples)
    ok = all(abs(x - target) <= target * tol_pct / 100 for x in sm) and busy >= 0.9 and not bad and mem_ok
    return dict(passed=ok, target_sm=target, target_mem=st['target_mem'], n=len(samples), min_sm=min(sm), max_sm=max(sm),
                busy_share=busy, n_bad_throttle=len(bad), max_temp=max(s['temperature.gpu'] for s in samples),
                max_power=max(s['power.draw'] for s in samples), samples=samples)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['status', 'lock', 'verify', 'unlock'])
    ap.add_argument('sm', nargs='?', default='auto')
    ap.add_argument('--mem', default='auto')
    ap.add_argument('--gpu', type=int, default=0)
    ap.add_argument('--seconds', type=float, default=10)
    a = ap.parse_args()
    if a.mode == 'status':
        out = query(a.gpu)
    elif a.mode == 'lock':
        out = lock(a.gpu, a.sm, a.mem)
    elif a.mode == 'unlock':
        out = unlock(a.gpu)
    else:
        out = verify(a.gpu, a.seconds)
    print(json.dumps(out))
    if a.mode == 'verify' and not out['passed']:
        sys.exit(1)


if __name__ == '__main__':
    main()
