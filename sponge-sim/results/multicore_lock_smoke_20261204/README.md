# Smoke test of `lock_env_multi.py` on the AMD machine (03/12/2026 23:10-23:12 UTC = 04/12 06:10 Vietnam time)

Tool test required by `sponge-sim/prereg/DRAFT_PREREG_AMD_MULTICORE_20261203.md` before its tag. No timing measurement was made.
`studies/linux_profile/lock_env_multi.py` (sha256 9eff38deca5173d83e833a09cf6017a9327debd6b7395b3a5d3c8a78903af3ba, as committed in
ad8779c) was copied to `/tmp` on the machine and run as root after the confirmation session had been copied back and CPU 2 unlocked.
Each CPU set: `lock <set> 3600000 --seconds 20` (includes a 20-s all-core verify), `verify <set> --seconds 10`, `unlock <set>`, then a
snapshot of every `cpu*/online`, the global boost flag and every policy's governor, min/max frequency, EPP and boost, compared with the
snapshot taken before the first lock (`multismoke_run*.sh`).

| Run | CPU set | lock + verify | unlock | settings after unlock |
|---|---|---|---|---|
| 1 | 2,3 | **failed**: turbostat "Insanely slow TSC rate, TSC stops in idle?"; tool rolled back | (nothing to unlock) | identical |
| 1 | 2,3,4,5 | passed: 20 + 10 samples per CPU, 3575 MHz, 100% busy on every CPU; online 0-7 | passed | identical |
| 1 | 1,2,3,4,5 | passed: 3575 MHz, 100% busy; online 0-6 | passed | identical |
| 2 | 2,3 | **failed** again with the same turbostat message; rolled back | - | identical |
| 2 | 2,3 | passed: 3575 MHz, 100% busy; online 0-7,10-11 | passed | identical |

Finding: the first turbostat call of each session after the machine has been idle failed (2 of 2 sessions), later calls passed
(4 of 4). The rollback path worked in both failures. Before the multi-core PREREG is tagged, the runner needs a warm-up (for example one
throw-away `turbostat` call or a short load before `lock`), written into a new copy of the runner; `lock_env_multi.py` itself was not changed.
