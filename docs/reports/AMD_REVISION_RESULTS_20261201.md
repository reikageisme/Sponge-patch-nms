# Kết quả đợt đo lại 28/11/2026 và bản sửa bài 01/12/2026

Đợt đo: tag `prereg-amd-revision-20261128` (f7c9140), raw ở `sponge-sim/results/amd_revision_20261128/`.
Kiểm 01/12: 73/73 file khớp SHA-256 ghi trên máy đo (so trên blob đã commit); mọi lần chạy đúng commit của tag; mọi cổng kiểm xung
trước/sau đạt 3574–3575 MHz, 100% bận; E9-R 0/21, E10-R 0/11, E10-RM 0/3 điểm tham chiếu bị cờ. Sai lệch: `sponge-sim/prereg/DEVIATIONS_AMD_REVISION_20261128.md`.
Phân tích thêm (post hoc): `sponge-sim/studies/review_20261127/revision_posthoc.py` → `results/review_20261127/revision_posthoc.json`.
Mọi số trong bài có nguồn trong `paper_en/tables_q3/numbers_en.json` (mục `text_rev` và các bảng); `check_numbers_en.py`: 13 bảng, 1246 số, khớp.

## E9-R: lưới N mịn (endpoint chính đã đăng ký)
- N* so với N = 0 vẫn rơi vào mức thấp nhất (10) ở 21/24 ô. Lý do: với kernel thư viện, tỷ số gần như phẳng từ 10 đến 50 ứng viên
  (320 px: torchvision `nms` 1,0017, `batched_nms` 1,0046, Ultralytics 1,012 tại N = 10), tức là đo được bước "có gọi NMS với tập
  khác rỗng", không phải tăng theo N.
- N* so với N = 10 (post hoc): PyTorch thuần 30 (50 với cụm dày ở 640 px); thư viện 100–300 ở 320 px, 300–1000 ở 640 px. Phân biệt được các cài đặt.
- N_harm (ngưỡng 1,667 ms đã chốt): PyTorch thuần 30–50 (rời nhau/trộn); thư viện 1000–2100 ở 320 px, 300–3000 ở 640 px; cụm dày với
  kernel không phân lớp: không đạt trên lưới. Ngưỡng "phát hiện được" chỉ 0,018 ms (320 px) và 0,028 ms (640 px).
- Tái lập E9 cũ: PyTorch thuần chậm 6,53 lần (320 px, 2100) và 11,8 lần (640 px, 8400), so với 6,45 và 11,9 trước đây.

## E10-R: đo lại YOLOv5s, bộ cấp phát mặc định (endpoint chính đã đăng ký)
- Vẫn chưa kết luận được: MDE trong phiên 2,74–2,75%, tỷ số toàn trình 0,998–1,009, Δt −0,90 đến 2,19 ms, mọi KTC chứa 0; mô hình Amdahl trượt 6/6.
- NMS đo trong lần gọi toàn trình khớp NMS vi mô (torchvision chênh ≤ 0,05 ms; Ultralytics trong pipeline đắt hơn 0,37–0,48 ms). Mâu thuẫn
  Bảng 10 cũ KHÔNG nằm ở NMS.
- Nguyên nhân thật: forward của nhánh sạch chậm hơn nhánh tấn công 7,75–7,95 ms. Nhánh sạch có trung vị 12 736 page fault mỗi lần gọi,
  nhánh tấn công 0; 52% đơn vị sạch ở mức chậm so với 19% đơn vị tấn công (forward 288,2 so với 265,6 ms); tương quan hạng page fault với
  thời gian 0,84–0,85. Cơ chế cụ thể (glibc trả bộ nhớ cho hệ điều hành) là giải thích hợp lý, chưa kiểm trực tiếp.

## E10-RM: cố định ngưỡng mmap/trim của glibc (thăm dò, 10 ảnh, chạy lại sau sự cố USB đầy)
- Page fault = 0 ở 7198/7200 lần gọi có bấm giờ (2 lần còn lại nhiều nhất 7), forward một mức, MDE giảm còn 0,43–0,46%.
- Tấn công làm chậm 3,0–4,3% (tỷ số 1,030–1,043), vượt MDE ở 6/6 ô; thêm 7,99–11,6 ms mỗi khung (24–35% khung 33,3 ms), vượt cả hai ngưỡng gây hại ở 6/6.
- NMS trong pipeline chiếm 7,28–10,6 ms; phần còn lại 0,65–1,00 ms (KTC > 0), chủ yếu ở forward (0,42–0,84 ms).
- Amdahl đạt quy tắc đã đăng ký ở 4/6 ô (trượt với torchvision `nms` và Ultralytics cho Overload, do đường cong tổng hợp đánh giá cao chi phí NMS).

## Hai mức thời gian ở các phiên khác (post hoc, `revision_posthoc.json:levels`)
- E9-R 320 px: hai mức cách nhau khoảng 7%, nhưng cố định theo ảnh ở 19/20 ảnh nên gần như triệt tiêu trong tỷ số cùng ảnh; 640 px: không có hai mức.
- E12 (phiên patch 24/11) 640 px: CÓ hai mức (cách khoảng 8%, 22% lần gọi sạch ở mức chậm); mức chậm gặp ở nhánh sạch (17–27% lần gọi) nhiều hơn
  nhánh patch (12–22%), có thể kéo tỷ số toàn trình của patch 640 px xuống vài phần mười phần trăm. Đã ghi vào Hạn chế của bài. E12 320 px và A/A: không có.

## Bài đã sửa (paper_en/main.tex)
- Tóm tắt, đóng góp (ii) và (iv), RQ3, RQ4, Thảo luận 5.2–5.4, Hạn chế, Kết luận, Bảng 6/9/10/12 (sinh tự động), bảng sai lệch.
- Ba hình vẽ lại bằng SVG → PDF vector (script `sponge-sim/studies/figures/make_figs_revision.py`, số vẽ ghi trong `*_data.json`):
  Hình 1 sơ đồ pipeline (điểm vào của tấn công, đối chứng dương, thanh thời gian sạch thật), Hình 4 (Δt theo N với ngưỡng phát hiện/gây hại),
  Hình 9 (E10-R vs E10-RM: phân bố forward sạch và Δt theo ô).
- Thông điệp mới: "phát hiện được" khác "gây hại"; với bộ cấp phát được kiểm soát, tấn công toàn ảnh có tác động tuyệt đối vượt ngưỡng gây hại
  dù chỉ vài phần trăm trên khung đơn lõi chậm. Kết quả E10-RM được ghi rõ là thăm dò.

## Còn lại
- Phiên xác nhận E10 với ngưỡng glibc cố định trên đủ 50 ảnh (PREREG mới) để biến kết quả thăm dò thành endpoint chính.
- Biên dịch trên Overleaf để xem bố cục cuối (máy này không có TeX).
- Tài liệu tham khảo mới (Gontara 2026, survey 09/2026, …), CPU đa luồng, GPU, phụ lục Pi.
