#!/usr/bin/env bash
# Điều phối phiên nhiều lõi (PREREG_AMD_MULTICORE_20261204.md). Viết 04/12/2026 trước tag. Chạy trên máy đo, người dùng xubuntu (sudo -n):
#   PREREG_TAG=<tag> RUN_ID=<id> bash sponge-sim/studies/linux_profile/multicore_session.sh smoke|full <mức> [<mức> ...]
# Mỗi mức là một phiên khóa riêng: turbostat khởi động (bỏ kết quả) -> lock_env_multi lock (thử lại đúng một lần nếu lock lỗi; lock lỗi
# luôn tự khôi phục) -> run_multicore_v2.sh -> unlock. Dừng ở mức đầu tiên lỗi (vẫn unlock trước khi dừng).
set -uo pipefail
mode="${1:?smoke|full}"; shift
repo="$(cd -- "$(dirname -- "$0")/../../.." && pwd)"; cd "$repo"
py="$repo/.venv/bin/python"; lock="$repo/sponge-sim/studies/linux_profile/lock_env_multi.py"
log="$repo/runs/amd-multicore/${RUN_ID:?đặt RUN_ID}/session.log"; mkdir -p "$(dirname "$log")"
warm() { sudo -n turbostat --quiet --show Busy% --interval 1 --num_iterations 1 > /dev/null 2>&1 || true; }
for level in "$@"; do
  case "$level" in 1) cpus=2 ;; 2) cpus=2,3 ;; 4) cpus=2,3,4,5 ;; 5) cpus=1,2,3,4,5 ;; *) echo "mức 1|2|4|5" >&2; exit 2 ;; esac
  warm
  if ! sudo -n "$py" "$lock" lock "$cpus" 3600000 --seconds 35 >> "$log" 2>&1; then
    echo "[$(date -u +%FT%TZ)] lock cores$level failed once, retrying after warm-up" >> "$log"
    sleep 5; warm
    sudo -n "$py" "$lock" lock "$cpus" 3600000 --seconds 35 >> "$log" 2>&1 || { echo "[$(date -u +%FT%TZ)] lock cores$level FAILED" >> "$log"; exit 3; }
  fi
  echo "[$(date -u +%FT%TZ)] locked cores$level ($cpus)" >> "$log"
  bash sponge-sim/studies/linux_profile/run_multicore_v2.sh "$mode" "$level" >> "$log" 2>&1; rc=$?
  sudo -n "$py" "$lock" unlock "$cpus" >> "$log" 2>&1 || rc=4
  echo "[$(date -u +%FT%TZ)] cores$level $mode rc=$rc" >> "$log"
  [ "$rc" = 0 ] || exit "$rc"
done
echo "[$(date -u +%FT%TZ)] SESSION_DONE" >> "$log"
