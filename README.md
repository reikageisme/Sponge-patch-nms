# Do Resource-Exhaustion Attacks Through NMS Really Slow a Detector? A Pinned-Core CPU Measurement Study

Code, preregistrations, raw timing records and analysis scripts for the paper of the same title.

**Authors:** Pham Tuan Anh, Mai Quoc Bao, Dinh Phuong Nam (corresponding author, dp.nam@hutech.edu.vn)
Ho Chi Minh City University of Technology (HUTECH), Ho Chi Minh City, Vietnam.

> **Version of record for the submission:** the release tagged `v1.0-submission`, archived on Zenodo:
> [doi:10.5281/zenodo.25413590](https://doi.org/10.5281/zenodo.25413590). The files cited by the paper are
> those of that release; later commits do not change it.

---

## 1. Research question

Resource-exhaustion (latency, "sponge") attacks on object detectors maximize the number of candidates
that enter non-maximum suppression (NMS), $N_\tau$, as a proxy for latency. The study asks:

> **Does a larger $N_\tau$ actually slow a detector, by how much, and under which conditions?**

It is answered on a frequency-locked desktop CPU (AMD Ryzen 5 5500, 3.6 GHz, FP32, one pinned core
unless stated; 1, 2, 4 and 5 cores in the multi-core session) with:

- a **positive control** that injects exactly $N_\tau$ candidates (dose-response from $10^1$ to $10^4$);
- an **A/A noise floor** and its minimum detectable effect (MDE);
- a **harm threshold** of 1.67 ms per frame (5% of a 33 ms frame at 30 FPS; 3.33 ms = 10% as a second level);
- an **Amdahl budget model** $R = 1 + \Delta t_{\mathrm{NMS}}/t_{\mathrm{total}}$ that predicts the end-to-end ratio.

Main findings (numbers as in the paper):

1. $N_\tau$ does not fix NMS cost: from $10^2$ to $10^4$ candidates it rises 3.60- to 2136-fold depending on
   implementation and box geometry; a top-300 cap cuts it 3.41- to 974-fold; putting $10^4$ disjoint
   candidates in one class slows the class-batched kernel 17-fold.
2. Detectable is not harmful: on YOLOv8n, relative to 10 candidates, end-to-end time rises detectably from
   30 candidates (loop-based NMS) or 100 to 1000 (library kernels), and becomes harmful only from 30 to 50
   or 300 to 3000.
3. The memory allocator can hide a real effect: page faults on clean inputs masked two adaptive
   whole-image attacks on YOLOv5s. With fixed glibc allocator thresholds (preregistered, 50 images) the
   attacks added 7.1 to 10.0 ms per frame (2.6 to 3.7% of a one-core frame), mostly in NMS; with five cores
   the relative increase reaches 7.5 to 10.8%.
4. The gray-box genetic Sponge Patch (case study) does not raise $N_\tau$.

Negative results are kept as measured; every deviation from a preregistration is listed in the paper
(Appendix B) and in `sponge-sim/prereg/DEVIATIONS_*.md`.

## 2. Repository layout

```
paper_en/                  English manuscript (official)
  main.tex, references.bib   source; apa7num.bst = APA 7 style, numbered by first citation
  tables_q3/                 generated tables (tab_*.tex), generator and checkers (see Section 3)
  figures/                   figure PDFs and, for most figures, the plotted numbers (*_data.json)
  cac_ban/                   frozen, self-contained copies of each manuscript version (Overleaf-ready)
sponge-sim/
  prereg/                    preregistrations (PREREG_*.md), deviations (DEVIATIONS_*.md), drafts
  results/                   raw timing records (JSONL), summaries (summary*.json), clock logs
                             (xung_truoc.log / xung_sau.log = turbostat checks before/after each run)
  studies/                   run and analysis scripts, one folder per study
    linux_profile/             frequency-locked Linux profile (lock_env*.py, run_*.sh)
    figures/                   figure scripts (make_fig*.py)
  src/sponge_sim/            measurement harness (timers, NMS back-ends, injection, statistics)
  tests/                     regression tests of the harness (pytest)
core/, attack/, experiments/ original attack and evaluation code (kept unchanged; reused code was
                             copied into sponge-sim/ with a source header and SHA-256)
docs/                      reports and response to the supervisor's review
```

Older, exploratory results (laptop sessions of November 2026, Arm phone, Raspberry Pi engineering runs)
remain in `sponge-sim/results/` for provenance; the paper's primary results are the five AMD folders
listed in Section 4.

## 3. Tables and figures: where each one comes from

All numeric tables are generated; none is typed by hand.

```
python -X utf8 paper_en/tables_q3/make_tables_en.py            # regenerate tab_*.tex and numbers_en.json
python -X utf8 paper_en/tables_q3/make_tables_en.py --check    # fail if any table differs from a fresh build
python -X utf8 paper_en/tables_q3/check_numbers_en.py          # every number in the tables and text vs its source
python -X utf8 paper_en/check_manuscript.py                    # citations, labels, environments
```

`paper_en/tables_q3/numbers_en.json` records, for every number, the source file and JSON selector it was
read from. Paths below are relative to `sponge-sim/results/`.

| Table (LaTeX label) | Content | Source summaries |
|---|---|---|
| `tab:aa` | A/A noise floor and MDE, 320 and 640 px | `aa_linux_20261124/.../full-01/aa_{320,640}/summary.json` |
| `tab:dose` | NMS latency at $N_\tau=10^2$ and $10^4$, by back-end and geometry | `amd_20261124/full-01/e1/run/summary.json` |
| `tab:cap` | Effect of the top-300 cap at $N_\tau=10^4$ | `amd_20261124/full-01/e1/run/summary.json` |
| `tab:nc1` | One-class candidate sets (class-batched kernel) | `amd_20261124/full-01/e1nc1l/run/summary.json` |
| `tab:nstar` | Detection and harm thresholds of the full-pipeline injection | `amd_revision_20261128/analysis/e9r_summary_part_a.json`, `e9r_n_harm.json`; `review_20261127/revision_posthoc.json` |
| `tab:threshold` | Added time needed to exceed the MDE | `amd_20261124/full-01/e12/run/summary.json` |
| `tab:patches` | Frozen Sponge Patch effects | `amd_20261124/full-01/e12/run/summary.json`, `analysis/e12_extra.json` |
| `tab:attacks` | Whole-image attacks: default allocator, exploratory and preregistered fixed-threshold sessions | `amd_revision_20261128/analysis/e10r_summary.json`, `e10rm_summary.json`; `amd_confirm_20261203/analysis/e10c_summary.json` (+ `e10r_new_endpoints.json` of each run) |
| `tab:decomp` | Stage decomposition of the added time | same as `tab:attacks` |
| `tab:tail` | Tail latency (p99) of the attacks, post hoc | `review_20261215/tail_latency.json` |
| `tab:nk` | Error of the $M_N$ and $M_{NK}$ latency models | `amd_20261124/full-01/analysis/e9_part_b_e12.json` |
| `tab:amdahl` | Amdahl budget estimate vs measurement | `amd_20261124/full-01/analysis/amdahl_vs_e9_posthoc.json`; the three whole-image summaries above |
| `tab:threads` | Thread scaling, 1/2/4/5 cores | `amd_multicore_20261204/analysis/levels_summary.json` |
| `tab:published` | Published slowdowns of Phantom Sponges and Overload read through the Amdahl relation (post hoc) | `review_20261215/published_reconcile.json` |

Tables written directly in `main.tex` (sessions and tags, deviations, Raspberry Pi appendix) quote the
same sources.

| Figure (file in `paper_en/figures/`) | Script (`sponge-sim/studies/figures/`) | Data |
|---|---|---|
| `fig1_pipeline.pdf` (`fig:pipeline`) | `make_figs_revision.py` | A/A summary, 320 px |
| `fig2_dose_response.pdf` (`fig:dose`) | `make_figs_amd.py` | E1 dose-response |
| `fig3_pred_vs_measured.pdf` (`fig:pred`) | `make_figs_amd.py` | E12 micro records |
| `fig4_pipeline_nstar.pdf` (`fig:nstar`) | `make_figs_revision.py` | `amd_revision_20261128/analysis/e9r_n_harm.json` |
| `fig6_patch_effects.pdf` (`fig:patches`) | `make_figs_amd.py` | E12 patch arms |
| `fig9_attacks.pdf` (`fig:attacks`) | `make_fig_e10c.py` | default-allocator and confirmation sessions |
| `fig12_geometry_map.pdf` (`fig:geomap`) | `make_figs_review1215.py` | `review_20261215/geometry_index.json` |
| `fig11_threads.pdf` (`fig:threads`) | `make_figs_review1215.py` | `amd_multicore_20261204/analysis/levels_summary.json` |
| `fig10_pi3b.pdf` (`fig:pi3b`, Appendix A) | `make_fig_pi3b.py` | Raspberry Pi 3B records (see Appendix A of the paper) |

Where a `*_data.json` file sits next to a figure, it holds the exact numbers that were plotted and their source.

## 4. Preregistrations and tags

Every timed session was preregistered and tagged **before** it was run. A tag points to the commit that
contains the preregistration, the runner and the analysis script used for that session.

| Tag | Preregistration (`sponge-sim/prereg/`) | Session | Results folder |
|---|---|---|---|
| `prereg-aa-linux-20261124` | `PREREG_AA_LINUX_20261124.md` | A/A noise floor on the locked Linux profile | `aa_linux_20261124/` |
| `prereg-amd-replication-20261124` (`-r1`, `-r2`: smoke-gate fixes, see deviations) | `PREREG_AMD_REPLICATION_20261124.md` | First locked replication: injection, NMS micro-benchmarks, patches | `amd_20261124/` |
| `prereg-amd-revision-20261128` | `PREREG_AMD_REVISION_20261128.md` | Re-measured grid, default-allocator re-measurement, exploratory session | `amd_revision_20261128/` |
| `prereg-amd-confirm-20261203` | `PREREG_AMD_CONFIRM_20261203.md` | Preregistered confirmation (fixed glibc thresholds), patch confirmation | `amd_confirm_20261203/` |
| `prereg-amd-multicore-20261204` | `PREREG_AMD_MULTICORE_20261204.md` | Multi-core session (1/2/4/5 cores) | `amd_multicore_20261204/` |

Deviations: `DEVIATIONS_AMD_20261124.md`, `DEVIATIONS_AMD_REVISION_20261128.md`,
`DEVIATIONS_AMD_CONFIRM_20261203.md`, `DEVIATIONS_AMD_MULTICORE_20261204.md`.
Older tags (`prereg-e2a-20261021`, `prereg-e5-20261021`) belong to the exploratory laptop phase.

## 5. Reproducing

- **Analysis only** (no timing): install `requirements-lock.txt` (Python 3.14, `torch==2.13.0+cpu`, see the
  header of the file for the CPU index), then run the four commands of Section 3. They rebuild every table
  from the stored summaries and check every number.
- **Timing sessions:** follow `sponge-sim/studies/linux_profile/README.md` (Xubuntu live system, one core
  pinned, SMT sibling offline, fixed 3.6 GHz, turbostat checks before and after each run), then the
  `run_*.sh` script of the session's tag. Timing on another machine will differ; the protocol, not the
  absolute milliseconds, is what transfers.
- **Tests:** `cd sponge-sim && python -m pytest`.

## 6. Scope

CPU only. GPU timing was not measured (recorded as a limitation in the paper). The NMS-free YOLO26 and
the Arm and Raspberry Pi devices are discussed but are not the primary evidence.

## 7. Citation and licence

If you use this code or data, please cite the paper (citation to be added on publication) and the
archived release `v1.0-submission` (Zenodo, https://doi.org/10.5281/zenodo.25413590). Code is released under the MIT License (`LICENSE`).
