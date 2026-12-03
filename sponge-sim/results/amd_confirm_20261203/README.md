# AMD confirmation session with fixed glibc allocator thresholds (03/12/2026)

Raw records and analyses of E10-C (main endpoint) and E12-M (secondary endpoint), measured on the same frequency-locked
AMD Ryzen 5 5500 as `../amd_20261124` and `../amd_revision_20261128`. A separate set; not pooled with earlier sessions.

## Preregistration

- Plan: `sponge-sim/prereg/PREREG_AMD_CONFIRM_20261203.md`, tag `prereg-amd-confirm-20261203` (c488ece).
  Both experiments ran at c488ece (`full-01/*/prereg_commit.txt`).
- Deviations: `sponge-sim/prereg/DEVIATIONS_AMD_CONFIRM_20261203.md`. Entries 1-7 were written on the machine before the
  main session; the copy in this folder is that version (it is listed in `results.sha256`). Entries 8-13 (copy-back, analyses on
  the laptop, Spearman wrapper, E12-M slow-level endpoint, decision, table/figure build) exist only in the `prereg/` copy.

## Machine and lock

Xubuntu 24.04.5 live USB (rebuilt on a second drive, DEVIATIONS 1), kernel 7.0.0-31, `amd-pstate-epp`, governor `performance`,
min = max = 3.6 GHz, boost off, CPU 2 pinned with its SMT sibling (CPU 8) offline, no swap, apt timers stopped,
`MALLOC_MMAP_THRESHOLD_=33554432`, `MALLOC_TRIM_THRESHOLD_=68719476736`. The runner (`sponge-sim/studies/linux_profile/run_confirm.sh`)
checks the clock with `turbostat` before and after each experiment (`*/xung_truoc.log`, `*/xung_sau.log`): every check of the smoke
and main sessions passed (3 575-3 579 MHz, 100% busy).

## Layout

| Folder / file | Content |
|---|---|
| `smoke` | smoke run of both experiments (exit 0). Timings not inspected, not used. |
| `full-01/e10c` | E10-C: `e10r_reference_rerun/run.py --malloc-fixed`, 50 images x 5 seeds x 2 methods + 2 clean arms, 3 + 20 repetitions. 17:24-20:55 UTC. |
| `full-01/e12m` | E12-M: `e12_patch_remeasure_gated/run.py` unchanged, 100 images, 12 arms, drift gate per block (10/10 accepted). 20:55-22:04 UTC. |
| `confirm_*.out`, `confirm_*.exit` | console output and exit code (0) of the smoke and main sessions |
| `results.sha256` | SHA-256 of the 41 files above, written on the measuring machine; checked after the transfer (41/41 OK) |
| `analysis` | outputs and logs of the preregistered analyses, the post hoc level check, and `helpers/` (scripts used) |
| `derived.sha256` | SHA-256 of every file written after the copy-back |

`full-01/e10c/run/e10r_new_endpoints.json` and `full-01/e12m/run/summary*.json` are written next to the raw files by the analysis
scripts (as on 28/11 and 24/11).

In the git repository `full-01/e12m/run/raw_P1_cpu2.jsonl` (117 MB) is stored compressed as `raw_P1_cpu2.jsonl.gz` (`gzip -n -9`),
because GitHub rejects files above 100 MB, as for E12 on 24/11. `gzip -dk full-01/e12m/run/raw_P1_cpu2.jsonl.gz` restores the
original byte for byte (then `sha256sum -c results.sha256`).

## Analyses (laptop, WSL kali-linux, Python 3.14.7, numpy 2.4.6, scipy 1.17.1; see DEVIATIONS 9)

```bash
bash sponge-sim/results/amd_confirm_20261203/analysis/helpers/analyze_confirm.sh     # from the repository root, inside WSL
```

runs, in order: `studies/e10_reference/analyze.py` (E10-type endpoints, `analysis/e10c_summary.json`),
`studies/e10r_reference_rerun/analyze_new.py` (failed on the undefined Spearman correlation, kept as `e10c_new_plain_failed.log`,
then run through `results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py` as the PREREG specifies),
`studies/e12_patch_remeasure_gated/analyze.py` (`analysis/e12m/e12_extra.json`) and `studies/amd_confirm/confirm_levels.py`
(descriptive endpoints, committed before the data were seen). Post hoc: `studies/amd_confirm/posthoc_levels_detail.py`.

## Results against the preregistered predictions

E10-C (all five predictions held; main whole-image result of the paper from 04/12):

| Endpoint | Prediction | Result |
|---|---|---|
| calls with page faults | < 1% | 0 of 36 000 (max 0) |
| in-session MDE | < 1% | 0.136-0.140% |
| ratio above 1 + MDE | >= 5/6 cells | 6/6 (1.026-1.037) |
| Δt_total above 1.667 ms (lower 95% bound) | >= 5/6 cells | 6/6 (means 7.06-10.03 ms, lower bounds 4.54-8.06 ms; also 6/6 above 3.333 ms) |
| remainder outside NMS | < 2 ms | 0.14-0.48 ms |
| Amdahl rule (descriptive here) | - | 4/6 pass, same two Overload cells fail as in E10-RM |

E12-M: conclusions of E12 unchanged at 320 px (no GA/random-search/640-px cell above 1 + MDE; TOST ±1% in 15/16 cells, the
exception again B4 with the pure-PyTorch loop, 1.0197). Slow-level share at 640 px: pure PyTorch 9-10% (clean) vs 9% (patch),
gap 1.8 points (prediction held); torchvision gap 11.6 points as computed (prediction not met), but post hoc the torchvision clean
arms have no second level in this session (DEVIATIONS 11).
