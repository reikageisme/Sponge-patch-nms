#!/usr/bin/env bash
# Phiên GPU (DRAFT_PREREG_GPU_20261204.md; chỉ chạy khi đã thành PREREG và có tag). Viết 04/12/2026, CHƯA chạy trên GPU thật.
# Dựa trên studies/linux_profile/run_multicore_v2.sh (sha256 1b785489da559e0aafee6c7a32503bbac0ecb56e40bd33711ff7e4d1d066c83c, giữ nguyên):
# cùng kiểm HEAD = tag, cùng biến glibc, cùng thứ tự thí nghiệm; khác: khóa/kiểm xung GPU bằng studies/gpu/lock_gpu.py, luồng host ghim
# vào một CPU (SPONGE_PROFILES), xung CPU khóa bằng lock_env.sh nếu máy cho phép (cpufreq ghi được), không thì chỉ ghi lại.
# Dùng (user có sudo -n):  PREREG_TAG=<tag> RUN_ID=<id> bash sponge-sim/studies/gpu/run_gpu.sh smoke|full [thí nghiệm ...]
#   thí nghiệm (mặc định đúng thứ tự PREREG): aa320 aa640 e9g e10g
set -euo pipefail
mode="${1:?smoke|full}"; shift
case "$mode" in smoke) extra=(--smoke) ;; full) extra=() ;; *) echo "smoke|full" >&2; exit 2 ;; esac
exps=("$@"); [ ${#exps[@]} -eq 0 ] && exps=(aa320 aa640 e9g e10g)
repo="$(cd -- "$(dirname -- "$0")/../../.." && pwd)"; cd "$repo"
tag="${PREREG_TAG:?đặt PREREG_TAG=<tag PREREG đã tạo>}"
test "$(git rev-parse HEAD)" = "$(git rev-parse "$tag^{commit}")"
git diff --quiet HEAD -- sponge-sim
cpu="${HOST_CPU:-2}"
root="$repo/runs/gpu/${RUN_ID:-$mode}"; mkdir -p "$root"
py="$repo/.venv/bin/python"; glock="$repo/sponge-sim/studies/gpu/lock_gpu.py"; clock="$repo/sponge-sim/studies/linux_profile/lock_env.sh"
export SPONGE_PROFILES="{\"P1_cpu2\":[$cpu]}" SPONGE_DEVICE=cuda YOLO_CONFIG_DIR="$repo/.ultralytics"
export MALLOC_MMAP_THRESHOLD_=33554432 MALLOC_TRIM_THRESHOLD_=68719476736
log="$root/session.log"
# khóa GPU ở xung chốt trong PREREG (GPU_SM, GPU_MEM); CPU khóa nếu được
sudo -n "$py" "$glock" lock "${GPU_SM:?đặt GPU_SM=<MHz chốt trong PREREG>}" --mem "${GPU_MEM:?đặt GPU_MEM=<MHz chốt> hoặc none}" >> "$log" 2>&1
cpu_locked=0
if [ -w "/sys/devices/system/cpu/cpu$cpu/cpufreq/scaling_max_freq" ] || sudo -n test -w "/sys/devices/system/cpu/cpu$cpu/cpufreq/scaling_max_freq"; then
  if sudo -n bash "$clock" lock "$cpu" "${CPU_KHZ:?đặt CPU_KHZ khi máy có cpufreq}" >> "$log" 2>&1; then cpu_locked=1; fi
fi
echo "cpu_locked=$cpu_locked" | tee -a "$log" > "$root/cpu_lock_state.txt"
cleanup() { sudo -n "$py" "$glock" unlock >> "$log" 2>&1 || true; [ "$cpu_locked" = 1 ] && sudo -n bash "$clock" unlock "$cpu" >> "$log" 2>&1 || true; }
trap cleanup EXIT
gate() {
  test "$(swapon --noheadings | wc -l)" = 0 || echo "swap on" >> "$1"
  test "$(df --output=avail -m "$root" | tail -1)" -ge 500
  { date -u +%FT%TZ; grep -m1 "cpu MHz" /proc/cpuinfo || true; nvidia-smi --query-gpu=clocks.sm,clocks.mem,temperature.gpu,power.draw --format=csv,noheader; } >> "$1"
  sudo -n "$py" "$glock" verify --seconds 10 >> "$1"
}
cd sponge-sim
for e in "${exps[@]}"; do
  out="$root/$e"; test ! -e "$out"; mkdir "$out"
  "$py" -m pip freeze > "$out/environment.txt"; git rev-parse HEAD > "$out/prereg_commit.txt"; echo "$SPONGE_PROFILES" > "$out/profiles.json"
  nvidia-smi -q > "$out/nvidia_smi_q.txt"
  gate "$out/xung_truoc.log"
  date -u +"[%FT%TZ] start $e $mode" | tee -a "$root/supervisor.log"
  case "$e" in
    aa320) "$py" -X utf8 studies/gpu/aa_gpu.py --run-dir "$out/run" "${extra[@]}" ;;
    aa640) "$py" -X utf8 studies/gpu/aa_gpu.py --run-dir "$out/run" --canvas 640 "${extra[@]}" ;;
    e9g)   "$py" -X utf8 studies/gpu/e9_gpu.py --run-dir "$out/run" "${extra[@]}" ;;
    e10g)  "$py" -X utf8 studies/gpu/e10_gpu.py --run-dir "$out/run" "${extra[@]}" ;;
    *) echo "unknown $e" >&2; exit 2 ;;
  esac > "$out/run.log" 2>&1
  gate "$out/xung_sau.log"
  date -u +"[%FT%TZ] done $e $mode" | tee -a "$root/supervisor.log"
  touch "$out/DONE"
done
touch "$root/ALL_DONE"
