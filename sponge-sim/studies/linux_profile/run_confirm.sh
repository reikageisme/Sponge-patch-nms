#!/usr/bin/env bash
# Phiên xác nhận sau đợt đo lại 28/11 (DRAFT_PREREG_AMD_CONFIRM_20261201.md; chỉ chạy khi đã thành PREREG và có tag).
# Dựa trên run_revision.sh (cùng cổng kiểm xung, thêm kiểm chỗ trống và timer apt). Dùng: run_confirm.sh smoke|full [thí nghiệm ...]
# Thí nghiệm: e10c (E10-R, 50 ảnh, ngưỡng glibc cố định qua --malloc-fixed; endpoint chính)
#             e12m (E12 nguyên runner, 100 ảnh, cùng ngưỡng glibc đặt bằng biến môi trường; endpoint phụ)
set -euo pipefail
mode="${1:?smoke|full}"; shift
case "$mode" in smoke) extra=(--smoke) ;; full) extra=() ;; *) echo "smoke|full" >&2; exit 2 ;; esac
exps=("$@"); [ ${#exps[@]} -eq 0 ] && exps=(e10c e12m)
repo="$(cd -- "$(dirname -- "$0")/../../.." && pwd)"; cd "$repo"
tag="${PREREG_TAG:?đặt PREREG_TAG=<tag PREREG đã tạo>}"
test "$(git rev-parse HEAD)" = "$(git rev-parse "$tag^{commit}")"
git diff --quiet HEAD -- sponge-sim
root="$repo/runs/amd-confirm/${RUN_ID:-$mode}"; mkdir -p "$root"
py="$repo/.venv/bin/python"; lock="$repo/sponge-sim/studies/linux_profile/lock_env.sh"
export SPONGE_PROFILES='{"P1_cpu2":[2]}' YOLO_CONFIG_DIR="$repo/.ultralytics"
# cùng giá trị với MALLOC_ENV trong studies/e10r_reference_rerun/run.py
MALLOC=(MALLOC_MMAP_THRESHOLD_=33554432 MALLOC_TRIM_THRESHOLD_=68719476736)
gate() {
  test "$(cat /sys/devices/system/cpu/cpu8/online)" = 0
  test "$(cat /sys/devices/system/cpu/cpufreq/boost)" = 0
  test "$(swapon --noheadings | wc -l)" = 0
  # bài học 28/11: timer apt làm đầy lớp ghi USB; phải dừng trước khi đo (người dùng tự dừng, xem sổ tay)
  ! systemctl is-active --quiet apt-daily.timer
  ! systemctl is-active --quiet apt-daily-upgrade.timer
  test "$(df --output=avail -m "$root" | tail -1)" -ge 500
  sudo -n bash "$lock" verify 2 --seconds 10 > "$1"
}
cd sponge-sim
for e in "${exps[@]}"; do
  out="$root/$e"; test ! -e "$out"; mkdir "$out"
  "$py" -m pip freeze > "$out/environment.txt"; git rev-parse HEAD > "$out/prereg_commit.txt"
  gate "$out/xung_truoc.log"
  date -u +"[%FT%TZ] start $e $mode" | tee -a "$root/supervisor.log"
  case "$e" in
    e10c) "$py" -X utf8 studies/e10r_reference_rerun/run.py --run-dir "$out/run" --malloc-fixed "${extra[@]}" ;;
    e12m) env "${MALLOC[@]}" "$py" -X utf8 studies/e12_patch_remeasure_gated/run.py --profile P1_cpu2 \
            --e7-dir results/e7_gpu/final/runs/e7 --run-dir "$out/run" "${extra[@]}" ;;
    *) echo "unknown $e" >&2; exit 2 ;;
  esac > "$out/run.log" 2>&1
  gate "$out/xung_sau.log"
  date -u +"[%FT%TZ] done $e $mode" | tee -a "$root/supervisor.log"
  touch "$out/DONE"
done
touch "$root/ALL_DONE"
