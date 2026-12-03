#!/usr/bin/env bash
# Phân tích đã đăng ký của phiên nhiều lõi (PREREG_AMD_MULTICORE_20261204.md). Viết 04/12/2026 trước tag; chỉ gọi các script đã có
# (không sửa chúng), mỗi mức riêng, rồi levels_summary.py gộp mô tả. Chạy từ gốc repo:
#   bash sponge-sim/studies/multicore/analyze_levels.sh <thư mục RUN_ID, chứa cores1 cores2 ...> <thư mục analysis ra>
set -euo pipefail
root="$1"; ana="$2"; py="${PY:-python3}"
E1=sponge-sim/results/amd_20261124/full-01/e1/run
SAFE=sponge-sim/results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py
NHARM=sponge-sim/results/amd_revision_20261128/analysis/n_harm_e9r.py
mkdir -p "$ana"
{ "$py" --version; "$py" -c "import numpy,scipy;print('numpy',numpy.__version__,'scipy',scipy.__version__)"; uname -a; } > "$ana/analysis_env.txt"
for lv in "$root"/cores*; do
  n=$(basename "$lv"); o="$ana/$n"; mkdir -p "$o"; echo "== $n"
  for cv in 320 640; do
    if [ -d "$lv/aa$cv/run" ]; then "$py" -X utf8 sponge-sim/studies/e5_protocol/analyze.py "$lv/aa$cv/run" > "$o/aa$cv.log" 2>&1; fi
  done
  if [ -d "$lv/e9mc/run" ]; then
    "$py" -X utf8 sponge-sim/studies/e9_pipeline/analyze.py --part a --run-dir "$lv/e9mc/run" \
      --aa320 "$lv/aa320/run/summary.json" --aa640 "$lv/aa640/run/summary.json" --out "$o/e9mc_part_a.json" > "$o/e9mc_part_a.log" 2>&1
    "$py" -X utf8 "$NHARM" sponge-sim/studies/review_20261127/diag_posthoc.py "$lv/e9mc/run/raw_P1_cpu2.jsonl" "$o/e9mc_n_harm.json" > "$o/e9mc_n_harm.log" 2>&1
  fi
  if [ -d "$lv/e10cmc/run" ]; then
    "$py" -X utf8 sponge-sim/studies/e10_reference/analyze.py "$lv/e10cmc/run" "$E1/summary.json" "$E1/raw_P1_cpu2.jsonl" "$o/e10cmc_summary.json" > "$o/e10cmc.log" 2>&1
    # Spearman page fault không xác định khi page fault hằng số (như E10-C): dùng lớp bọc đã có từ 28/11
    if ! "$py" -X utf8 sponge-sim/studies/e10r_reference_rerun/analyze_new.py "$lv/e10cmc/run" > "$o/e10cmc_new.log" 2>&1; then
      mv "$o/e10cmc_new.log" "$o/e10cmc_new_plain_failed.log"
      "$py" -X utf8 "$SAFE" sponge-sim/studies/e10r_reference_rerun/analyze_new.py "$lv/e10cmc/run" > "$o/e10cmc_new.log" 2>&1
    fi
  fi
done
"$py" -X utf8 sponge-sim/studies/multicore/levels_summary.py "$root" "$ana" "$ana/levels_summary.json"
echo ANALYSES_DONE
