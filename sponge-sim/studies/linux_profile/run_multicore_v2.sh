#!/usr/bin/env bash
# BẢN SAO có sửa (04/12/2026) của run_multicore.sh (sha256 9470247f31464b07b819fb20a7ab14b5c4adc4785949b92d8edd52c36bf0128c, commit ad8779c; file đó giữ nguyên), cho PREREG_AMD_MULTICORE_20261204.md.
# Khác bản gốc đúng hai điểm: (1) export hai biến glibc của E10-C cho MỌI thí nghiệm (bản gốc có dòng chú thích nhưng thiếu lệnh export,
# trong khi PREREG ghi "cùng biến glibc cố định của E10-C"); (2) gọi turbostat một lần bỏ đi trước mỗi lần kiểm xung (smoke 04/12: lần
# gọi turbostat đầu tiên sau khi máy nghỉ báo "Insanely slow TSC rate" ở 2/2 phiên).
# Phiên nhiều lõi (DRAFT_PREREG_AMD_MULTICORE_20261203.md; chỉ chạy khi đã thành PREREG và có tag). Viết 03/12/2026, chưa chạy trên máy đo.
# Dựa trên run_confirm.sh (cùng cổng kiểm), khác: khóa bằng lock_env_multi.py, số lõi đặt qua SPONGE_PROFILES (tên profile vẫn P1_cpu2,
# runner cũ đọc danh sách CPU từ biến này và đặt torch.set_num_threads(len(cpus)); worker con thừa hưởng biến môi trường).
# Dùng:  PREREG_TAG=<tag> RUN_ID=<id> run_multicore_v2.sh smoke|full <mức> [thí nghiệm ...]
#   mức: 1 = CPU {2}; 2 = {2,3}; 4 = {2,3,4,5}; 5 = {1,...,5}  (lõi 0 là lõi khởi động, không dùng)
#   thí nghiệm (mặc định đúng thứ tự PREREG): aa320 aa640 e9mc e10cmc
# Trước khi chạy (root): lock_env_multi.py lock <danh sách> 3600000 --seconds 35   (sau phiên: unlock <danh sách>)
set -euo pipefail
mode="${1:?smoke|full}"; level="${2:?mức 1|2|4|5}"; shift 2
case "$mode" in smoke) extra=(--smoke) ;; full) extra=() ;; *) echo "smoke|full" >&2; exit 2 ;; esac
case "$level" in 1) cpus=2 ;; 2) cpus=2,3 ;; 4) cpus=2,3,4,5 ;; 5) cpus=1,2,3,4,5 ;; *) echo "mức 1|2|4|5" >&2; exit 2 ;; esac
exps=("$@"); [ ${#exps[@]} -eq 0 ] && exps=(aa320 aa640 e9mc e10cmc)
repo="$(cd -- "$(dirname -- "$0")/../../.." && pwd)"; cd "$repo"
tag="${PREREG_TAG:?đặt PREREG_TAG=<tag PREREG đã tạo>}"
test "$(git rev-parse HEAD)" = "$(git rev-parse "$tag^{commit}")"
git diff --quiet HEAD -- sponge-sim
root="$repo/runs/amd-multicore/${RUN_ID:-$mode}/cores$level"; mkdir -p "$root"
py="$repo/.venv/bin/python"; lock="$repo/sponge-sim/studies/linux_profile/lock_env_multi.py"
export SPONGE_PROFILES="{\"P1_cpu2\":[$cpus]}" YOLO_CONFIG_DIR="$repo/.ultralytics"
# cùng giá trị với MALLOC_ENV trong studies/e10r_reference_rerun/run.py (E10-C)
export MALLOC_MMAP_THRESHOLD_=33554432 MALLOC_TRIM_THRESHOLD_=68719476736
gate() {
  local c
  for c in ${cpus//,/ }; do test "$(cat "/sys/devices/system/cpu/cpu$((c + 6))/online")" = 0; done   # luồng SMT anh em đã tắt
  test "$(cat /sys/devices/system/cpu/cpufreq/boost)" = 0
  test "$(swapon --noheadings | wc -l)" = 0
  ! systemctl is-active --quiet apt-daily.timer
  ! systemctl is-active --quiet apt-daily-upgrade.timer
  test "$(df --output=avail -m "$root" | tail -1)" -ge 500
  sudo -n turbostat --quiet --show Busy% --interval 1 --num_iterations 1 > /dev/null 2>&1 || true   # khởi động, bỏ kết quả
  sudo -n "$py" "$lock" verify "$cpus" --seconds 10 > "$1"
}
cd sponge-sim
for e in "${exps[@]}"; do
  out="$root/$e"; test ! -e "$out"; mkdir "$out"
  "$py" -m pip freeze > "$out/environment.txt"; git rev-parse HEAD > "$out/prereg_commit.txt"; echo "$SPONGE_PROFILES" > "$out/profiles.json"
  gate "$out/xung_truoc.log"
  date -u +"[%FT%TZ] start $e cores$level $mode" | tee -a "$root/supervisor.log"
  case "$e" in
    # A/A không dùng --require-lock (cờ đó chỉ nhận một CPU logic); khóa được kiểm bằng cổng lock_env_multi trước và sau.
    aa320)  "$py" -X utf8 studies/e5_protocol/run.py --run-dir "$out/run" --profiles P1_cpu2 "${extra[@]}" ;;
    aa640)  "$py" -X utf8 studies/e5_protocol/run.py --run-dir "$out/run" --profiles P1_cpu2 --canvas 640 "${extra[@]}" ;;
    e9mc)   "$py" -X utf8 studies/multicore/e9_reduced.py --run-dir "$out/run" "${extra[@]}" ;;
    e10cmc) "$py" -X utf8 studies/e10r_reference_rerun/run.py --run-dir "$out/run" --malloc-fixed --n-images 20 "${extra[@]}" ;;
    *) echo "unknown $e" >&2; exit 2 ;;
  esac > "$out/run.log" 2>&1
  gate "$out/xung_sau.log"
  date -u +"[%FT%TZ] done $e cores$level $mode" | tee -a "$root/supervisor.log"
  touch "$out/DONE"
done
touch "$root/ALL_DONE"
