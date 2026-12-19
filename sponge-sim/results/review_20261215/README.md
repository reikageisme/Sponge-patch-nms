# Phân tích bổ sung sau góp ý kiểu phản biện (15/12/2026) — POST HOC, không đo mới

Mọi file ở đây được tính từ dữ liệu thô đã lưu sau khi đã thấy kết quả; bài ghi rõ "post hoc".

| File | Script | Nguồn |
|---|---|---|
| `tail_latency.json` | `sponge-sim/studies/review_20261215/tail_latency.py` | raw `pipeline` của `amd_revision_20261128/full-01/e10r` (bộ cấp phát mặc định, 50 ảnh), `amd_confirm_20261203/full-01/e10c` (xác nhận, 50 ảnh), `amd_multicore_20261204/full-01/cores{1,2,4,5}/e10cmc` (20 ảnh) |
| `geometry_index.json` | `sponge-sim/studies/review_20261215/geometry_index.py` | `amd_20261124/full-01/e1/run/summary.json` (đường cong tổng hợp) + raw `micro` của `amd_confirm_20261203/full-01/e10c` |

Lệnh (từ gốc repo, WSL, Python 3.14.7, numpy 2.4.6):

    python3 -X utf8 sponge-sim/studies/review_20261215/tail_latency.py sponge-sim/results/review_20261215/tail_latency.json \
      default50=sponge-sim/results/amd_revision_20261128/full-01/e10r/run confirm50=sponge-sim/results/amd_confirm_20261203/full-01/e10c/run \
      cores1=sponge-sim/results/amd_multicore_20261204/full-01/cores1/e10cmc/run cores2=.../cores2/e10cmc/run cores4=.../cores4/e10cmc/run cores5=.../cores5/e10cmc/run
    python3 -X utf8 sponge-sim/studies/review_20261215/geometry_index.py sponge-sim/results/review_20261215/geometry_index.json
    python3 -X utf8 sponge-sim/studies/figures/make_figs_review1215.py paper_en/figures      # Hình 8 (fig11_threads) và Hình 7 (fig12_geometry_map)

Bảng `tab_tail` và số văn bản `text_review` do builder `t_tail`, `t_text_review` của `paper_en/tables_q3/make_tables_en.py` sinh; kiểm số
(toàn registry và riêng main.tex) khớp.

Kết quả chính: phiên xác nhận Δp99 = 14,3-19,3 ms (gấp khoảng 2 lần Δ trung bình), 77-85% khung bị tấn công chậm hơn p99 sạch; với bộ cấp
phát mặc định chỉ 16-19%. Ứng viên tấn công thật nằm giữa đường cụm dày và đường trộn (chỉ số hình học trung vị 0,55 / 0,58 với hai kernel
không phân lớp, so với 0,85 / 0,82 của hình học trộn).

## Đối chiếu số làm chậm đã công bố (thêm 15/12/2026)

| File | Script | Nguồn |
|---|---|---|
| `published_slowdowns.json` | chép tay | Phantom Sponges (arXiv 2205.13618v3, Bảng 1, Bảng 2, Mục 4.2 video) và Overload (arXiv 2304.05370v4, Bảng 1, Bảng 3); từng ô ghi vị trí trong bài gốc, đã đối chiếu với văn bản trang HTML trên arXiv |
| `published_reconcile.json` | `sponge-sim/studies/review_20261215/published_reconcile.py` | file trên + raw của phiên xác nhận và mức 5 lõi |

    python3 -X utf8 sponge-sim/studies/review_20261215/published_reconcile.py sponge-sim/results/review_20261215/published_reconcile.json

Kết quả: ở Phantom Sponges thời gian tăng toàn trình bằng đúng thời gian tăng của NMS ở mọi dòng, nên tỷ số công bố (1,45 đến 2,52) đúng
bằng 1 + ΔNMS/t_sạch; 10,8 ms ở 9000 ứng viên cùng bậc với 6,7-9,9 ms của bài ở khoảng 5000 ứng viên. Tỷ số lớn của các bài gốc đến từ khung
sạch 11-25 ms (bài: 272 ms) và, ở Overload, từ khoảng 24 000 ứng viên. Bảng 16 của bài (builder `t_published`).
