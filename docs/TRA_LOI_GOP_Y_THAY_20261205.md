# Trả lời góp ý của thầy (bản 05/12/2026)

Bản thảo: `paper_en/main.tex` (nhánh `amd-replication-20261124`), thư mục bản nộp `paper_en/cac_ban/EN_2026-12-05_ban-day-du-thieu-GPU/` (XeLaTeX, biên dịch hai lần).
Mọi con số dưới đây lấy từ bài; bảng và số trong bài sinh tự động từ dữ liệu đo và đã kiểm khớp nguồn (`check_numbers_en.py`).
Các phép đo mới đều đăng ký trước (PREREG + git tag trước khi đo), trên cùng máy Ryzen 5 5500 khóa xung 3,6 GHz.

## Các điểm thầy nêu "còn phải sửa"

| # | Góp ý | Đã làm | Ở đâu trong bài |
|---|---|---|---|
| 1 | Phiên YOLOv5s nhiễu 2,8%, chưa rõ vì sao; Bảng 10 cho thấy end-to-end tăng ít hơn NMS đo riêng → chạy lại | Đã đo lại hai lần. (a) Đo lại với 20 lần/ô và NMS đo **bên trong** chính lần gọi end-to-end: hai cách đo NMS khớp nhau, nên mâu thuẫn Bảng 10 không nằm ở NMS. (b) Nguyên nhân nhiễu là bộ cấp phát bộ nhớ glibc: nhánh ảnh sạch bị page fault, forward chậm hơn và che mất hiệu ứng tấn công. (c) Phiên xác nhận đăng ký trước, cố định ngưỡng bộ cấp phát, đủ 50 ảnh: hết page fault, sàn nhiễu còn 0,14%, tấn công thêm 7,1–10,0 ms mỗi khung (2,6–3,7%), gần như toàn bộ nằm ở NMS. | Tóm tắt; mục 5.4 (Variants of whole-image attacks); Bảng 9, 10; Hình 9; mục Threats (Internal validity) |
| 2 | Điểm mới chưa tách khỏi Gontara 2026 và survey 09/2026 | Đã trích và viết đoạn so sánh: ghi thẳng những gì Gontara 2026 đã làm (replay ứng viên, quét top-K, đo theo công đoạn, hạn 30 Hz) và điểm khác của bài (sàn nhiễu A/A trên lõi khóa xung, hình học và phân bố lớp, sai lệch do bộ cấp phát). Công thức kiểu Amdahl được trích về survey, không nhận là đóng góp. Thêm Daedalus, Beyond PhantomSponges, TrackFlood, Chen ACCV 2024, YOLO26. | Mục 2 (Related work), Bảng 1; mục 3.4 |
| 3 | Đóng góp (i) mâu thuẫn kết quả; nên đưa hình học/số lớp lên làm đóng góp chính | Bỏ mô hình ngân sách khỏi danh sách đóng góp. Đóng góp chính (i) là bản đồ chi phí NMS theo cài đặt × hình học × phân bố lớp × cap: dồn 10⁴ ứng viên rời nhau vào một lớp làm `batched_nms` chậm 17 lần; cap top-300 giảm 3,41–974 lần. | Mục 1 (Contributions); Bảng 5 |
| 4 | N* rơi vào mức thấp nhất của lưới → thêm 10, 30, 50 | Đã đo lại với lưới 0, 10, 30, 50, 100, … So với 0 ứng viên, N* vẫn ở mức 10, vì đó là chi phí cố định khi NMS nhận tập khác rỗng; so với mốc 10 ứng viên, ngưỡng phân biệt được các cài đặt: 30 (vòng lặp PyTorch), 100–1000 (thư viện). | Mục 5.4 (Threshold N*); Bảng 6; Hình 4 |
| 5 | "Phát hiện được" chưa phải "gây hại" → thêm ngưỡng thực tế | Thêm ngưỡng gây hại 1,67 ms mỗi khung (5% khung 33,3 ms ở 30 FPS; 10% làm độ nhạy), đăng ký trước. Vượt ngưỡng ở 30–50 ứng viên (vòng lặp) và 300–3000 (thư viện); patch GA không vượt; tấn công toàn ảnh vượt ở 6/6 ô. | Mục 5.4 (The threshold in milliseconds); Bảng 6, 9; Hình 4 |
| 6 | Chỉ một lõi; phụ lục Pi ngược chiều; thêm CPU đa luồng và một GPU | **CPU đa luồng: đã làm** (đăng ký trước, 1/2/4/5 lõi): forward sạch giảm 265 → 94 ms, phần tấn công thêm vẫn 7,2–11,9 ms, nên tăng tương đối lên 3,0–4,1% → 7,5–10,8%, đúng dự đoán Amdahl. **GPU: chưa làm được.** Máy đo chỉ có GTX 560 Ti (đời Fermi), PyTorch hiện hành không hỗ trợ; nhóm không có kinh phí thuê máy GPU. Bài ghi rõ đây là giới hạn và để làm hướng tiếp theo; PREREG nháp và mã đo GPU đã soạn sẵn (`sponge-sim/prereg/DRAFT_PREREG_GPU_20261204.md`, `sponge-sim/studies/gpu/`). **Phụ lục Pi:** hiện vẫn giữ trong bài, ghi rõ là mô hình và tải khác (YOLOv8n-seg, dựng mặt nạ), phiên tách công đoạn không qua kiểm tra chất lượng nên không quy cơ chế cho NMS; nhóm xin ý thầy nên giữ bản rút gọn hay bỏ. | Mục 5.6 (Thread scaling), Bảng 13; Threats (Scope of measurement); Kết luận; Phụ lục A |

## Các điểm còn tồn từ lần trước
| Góp ý | Đã làm |
|---|---|
| Vẽ pipeline đẹp hơn | Hình 1 vẽ lại: điểm vào của tấn công thật và đối chứng dương, nhóm công đoạn phụ thuộc/không phụ thuộc N, thanh thời gian thật của từng công đoạn (forward 42,9 ms, NMS 0,09–0,96 ms ở 320 px). Hình 4 và 9 cũng vẽ lại. |
| Thiếu Daedalus, Beyond PhantomSponges, Chen ACCV 2024, TrackFlood, YOLO26 | Đã thêm (29 tài liệu được trích). |
| Vẫn trích Holm và Cameron | Đã bỏ. |
| Bảng 1, 4, 5, 6 lệch cột trong bản trích văn bản | Đã sửa nguồn bảng (ô một dòng, lặp nhãn từng dòng, khoảng tin cậy tách cột riêng). |

## Giới hạn còn lại (đã ghi trong bài)
- Không có phép đo trên GPU hay bộ tăng tốc; kết luận về hiệu ứng tương đối trên GPU là giả thuyết.
- Phiên đa lõi do trợ lý lập trình chốt PREREG theo chỉ thị chung của tác giả, tác giả duyệt sau khi có kết quả; đã ghi trong bảng sai lệch.
- Câu về Chen ACCV 2024 (page fault là nguyên nhân gốc của lỗ hổng trễ) mới dựa trên bản tóm tắt của bài đó; cần đọc bản đầy đủ để xác nhận.
