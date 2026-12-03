set -e
cd /mnt/c/Data/Sponge-patch-nms-main
E1=sponge-sim/results/amd_20261124/full-01/e1/run
R=sponge-sim/results/amd_confirm_20261203
A=$R/analysis
mkdir -p $A
export PYTHONDONTWRITEBYTECODE=1
{ python3 --version; python3 -c "import numpy,scipy;print('numpy',numpy.__version__,'scipy',scipy.__version__)"; uname -a; } > $A/analysis_env.txt
echo "== e10 analyze"; python3 -X utf8 sponge-sim/studies/e10_reference/analyze.py $R/full-01/e10c/run $E1/summary.json $E1/raw_P1_cpu2.jsonl $A/e10c_summary.json > $A/e10c.log 2>&1 || { tail -30 $A/e10c.log; exit 1; }
echo "== e10 new endpoints"
if python3 -X utf8 sponge-sim/studies/e10r_reference_rerun/analyze_new.py $R/full-01/e10c/run > $A/e10c_new.log 2>&1; then echo plain_ok; else echo "plain failed -> wrapper"; tail -5 $A/e10c_new.log; mv $A/e10c_new.log $A/e10c_new_plain_failed.log; python3 -X utf8 sponge-sim/results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py sponge-sim/studies/e10r_reference_rerun/analyze_new.py $R/full-01/e10c/run > $A/e10c_new.log 2>&1 || { tail -30 $A/e10c_new.log; exit 1; }; fi
echo "== e12"; python3 -X utf8 sponge-sim/studies/e12_patch_remeasure_gated/analyze.py $R/full-01/e12m/run $A/e12m > $A/e12m.log 2>&1 || { tail -30 $A/e12m.log; exit 1; }
echo "== levels"; python3 -X utf8 sponge-sim/studies/amd_confirm/confirm_levels.py $R/full-01 $A/confirm_levels.json > $A/confirm_levels.log 2>&1 || { tail -30 $A/confirm_levels.log; exit 1; }
echo ANALYSES_DONE
