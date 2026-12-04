# Phiên nhiều lõi trên máy AMD khóa xung (04/12/2026)

PREREG: `sponge-sim/prereg/PREREG_AMD_MULTICORE_20261204.md`, tag `prereg-amd-multicore-20261204` (d383a6a), tạo và push TRƯỚC smoke.
Sai lệch: `sponge-sim/prereg/DEVIATIONS_AMD_MULTICORE_20261204.md` (mục 1-2 viết trên máy, bản sao nguyên trạng ở thư mục này; mục 3-6 thêm
trên laptop). Trả lời góp ý số 6 (chỉ một lõi, một luồng). GPU của máy (GTX 560 Ti, Fermi) PyTorch hiện hành không hỗ trợ: không đo.

## Raw (từ máy đo, KHÔNG sửa)
- `smoke/`, `full-01/`: `cores<k>/<aa320|aa640|e9mc|e10cmc>/` (run/, run.log, xung_truoc.log, xung_sau.log, environment.txt,
  prereg_commit.txt, profiles.json, DONE), `cores<k>/supervisor.log`, `ALL_DONE`, `session.log`.
- `mc_smoke.out`, `mc_full.out`, `DEVIATIONS_AMD_MULTICORE_20261204.md` (bản trên máy, 2 mục).
- `results.sha256`: 309 file, viết trên máy trước khi đóng tar; tar sha256 37622a42fc9dbc7f2ab582ff181ffef9779d4b1162cbcc5b517831bbb1cd1057
  trùng hai phía; `sha256sum -c results.sha256` qua 309/309 trên laptop.

## Dẫn xuất (laptop, WSL; `derived.sha256`)
- `bash sponge-sim/studies/multicore/analyze_levels.sh sponge-sim/results/amd_multicore_20261204/full-01 sponge-sim/results/amd_multicore_20261204/analysis`
  → `analysis/cores<k>/` (A/A log, `e9mc_part_a.json`, `e9mc_n_harm.json`, `e10cmc_summary.json`, log analyze_new) và
  `analysis/levels_summary.json`; ghi thêm vào run dir: `full-01/cores<k>/aa*/run/summary.json`, `full-01/cores<k>/e10cmc/run/e10r_new_endpoints.json`.
- Bảng `paper_en/tables_q3/tab_threads.tex` và số văn bản `text_mc` trong `numbers_en.json`: builder `t_threads`, `t_text_mc` của
  `make_tables_en.py`, chạy qua `analysis/helpers/build_tables_partial.py --write`; kiểm bằng `analysis/helpers/check_numbers_wrap.py`.
- `analysis/helpers/copyback_mc.sh`: script sao về.

## Tóm tắt (YOLOv5s 640 px, E10-C rút gọn 20 ảnh; YOLOv8n 320 px E9MC)
| Lõi | Forward sạch (ms) | Tỷ phần NMS sạch (%) | Δt_total tấn công (ms) | Tăng tương đối (%) | Ô > 1,667 ms | E9MC N=2100 Ultralytics / vòng lặp |
|---|---|---|---|---|---|---|
| 1 | 264,8 | 0,05-0,20 | 8,1-11,2 | 3,0-4,1 | 6/6 | 1,168 / 6,50 |
| 2 | 152,0 | 0,08-0,35 | 8,7-11,9 | 5,6-7,7 | 6/6 | 1,251 / 9,68 |
| 4 | 102,3 | 0,12-0,52 | 8,1-11,4 | 7,7-10,8 | 6/6 | 1,343 / 12,76 |
| 5 | 94,4 | 0,13-0,56 | 7,2-10,4 | 7,5-10,8 | 6/6 | 1,376 / 13,79 |

Δt_NMS 7,4-11,0 ms ở mọi mức: song song hóa rút ngắn forward nhưng không đổi phần tăng tuần tự của NMS (H4). Cả ba dự đoán của PREREG đúng.
