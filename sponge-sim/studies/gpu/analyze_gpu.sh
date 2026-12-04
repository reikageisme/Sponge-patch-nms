#!/usr/bin/env bash
# Phân tích phiên GPU (DRAFT_PREREG_GPU_20261204.md). Viết 04/12/2026; chỉ gọi các script phân tích đã có (không sửa), rồi gpu_summary.py.
# Chạy từ gốc repo:  bash sponge-sim/studies/gpu/analyze_gpu.sh <thư mục RUN_ID (chứa aa320 aa640 e9g e10g)> <thư mục analysis ra>
set -euo pipefail
root="$1"; ana="$2"; py="${PY:-python3}"
E1=sponge-sim/results/amd_20261124/full-01/e1/run
SAFE=sponge-sim/results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py
NHARM=sponge-sim/results/amd_revision_20261128/analysis/n_harm_e9r.py
mkdir -p "$ana"
{ "$py" --version; "$py" -c "import numpy,scipy;print('numpy',numpy.__version__,'scipy',scipy.__version__)"; uname -a; } > "$ana/analysis_env.txt"
for cv in 320 640; do
  if [ -d "$root/aa$cv/run" ]; then "$py" -X utf8 sponge-sim/studies/e5_protocol/analyze.py "$root/aa$cv/run" > "$ana/aa$cv.log" 2>&1; fi
done
if [ -d "$root/e9g/run" ]; then
  "$py" -X utf8 sponge-sim/studies/e9_pipeline/analyze.py --part a --run-dir "$root/e9g/run" \
    --aa320 "$root/aa320/run/summary.json" --aa640 "$root/aa640/run/summary.json" --out "$ana/e9g_part_a.json" > "$ana/e9g_part_a.log" 2>&1
  "$py" -X utf8 "$NHARM" sponge-sim/studies/review_20261127/diag_posthoc.py "$root/e9g/run/raw_P1_cpu2.jsonl" "$ana/e9g_n_harm.json" > "$ana/e9g_n_harm.log" 2>&1
fi
if [ -d "$root/e10g/run" ]; then
  # Amdahl của e10 analyze dùng đường cong NMS của E1 trên CPU: trên GPU chỉ là mô tả, không phải endpoint (PREREG)
  "$py" -X utf8 sponge-sim/studies/e10_reference/analyze.py "$root/e10g/run" "$E1/summary.json" "$E1/raw_P1_cpu2.jsonl" "$ana/e10g_summary.json" > "$ana/e10g.log" 2>&1
  if ! "$py" -X utf8 sponge-sim/studies/e10r_reference_rerun/analyze_new.py "$root/e10g/run" > "$ana/e10g_new.log" 2>&1; then
    mv "$ana/e10g_new.log" "$ana/e10g_new_plain_failed.log"
    "$py" -X utf8 "$SAFE" sponge-sim/studies/e10r_reference_rerun/analyze_new.py "$root/e10g/run" > "$ana/e10g_new.log" 2>&1
  fi
fi
"$py" -X utf8 sponge-sim/studies/gpu/gpu_summary.py "$root" "$ana" "$ana/gpu_summary.json"
echo ANALYSES_DONE
