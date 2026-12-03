# Đăng ký trước: phiên xác nhận với bộ cấp phát glibc cố định (soạn 01/12/2026, chốt 03/12/2026)

**Trạng thái: CÓ HIỆU LỰC từ tag `prereg-amd-confirm-20261203`.** Tác giả duyệt ngày 03/12/2026 với hai lựa chọn đề xuất ở mục Endpoint
(giữ ngưỡng 1,667/3,333 ms; không đo thêm E9-R 640 px). Bản nháp là `DRAFT_PREREG_AMD_CONFIRM_20261201.md` (commit 103fec8);
ngoài tiêu đề, dòng trạng thái, mục "Đã chốt" và tên thư mục đầu ra, nội dung giữ nguyên.

## Lý do
Đợt 28/11 (`PREREG_AMD_REVISION_20261128.md`) cho thấy: với bộ cấp phát mặc định, nhánh sạch của E10 bị page fault (trung vị 12 736 lần/lần gọi,
nhánh tấn công 0) nên forward chậm hơn 7,75–7,95 ms và che hiệu ứng tấn công (MDE 2,74–2,75%). Phiên thăm dò E10-RM (10 ảnh, cố định ngưỡng
mmap/trim của glibc) cho MDE 0,43–0,46% và Δt_total 7,99–11,6 ms, vượt cả hai ngưỡng gây hại ở 6/6 ô. Bài hiện ghi kết quả này là thăm dò;
phiên này biến nó thành endpoint chính trên đủ 50 ảnh. Phân tích post hoc (`results/review_20261127/revision_posthoc.json:levels`) cũng cho thấy
phiên patch E12 ở 640 px có hai mức thời gian, mức chậm gặp ở nhánh sạch nhiều hơn (17–27% so với 12–22% lần gọi), nên đo lại E12 với cùng
cấu hình bộ cấp phát là endpoint phụ.

**Đã thấy dữ liệu:** toàn bộ 24/11, 28/11 và các phân tích post hoc nêu trên. Dự đoán dưới đây không mù.

## Môi trường
Như đợt 28/11: Xubuntu Live 24.04.5, Ryzen 5 5500, CPU 2, `amd-pstate-epp` performance, 3 600 000 kHz cố định, boost tắt, CPU 8 offline,
torch 1 luồng, không swap/zram. Venv: `pip install -r sponge-sim/results/amd_20261124/full-01/e10/environment.txt` (khác phiên bản
torch/torchvision/ultralytics thì dừng). Đầu vào: `transfer/inputs_confirm_20261201.tar`
(sha256 `5c71b82a193f67ad2e797171aad0c0c1308ef7197f6b65f82c2ad3056e6a433a`, 1487 file + `INPUTS_SHA256.txt`). Thêm so với 28/11:
dừng timer `apt-daily` và `apt-daily-upgrade` TRƯỚC smoke (không disable; mất hiệu lực khi khởi động lại), lớp ghi còn ≥ 500 MB.
Biến môi trường glibc: `MALLOC_MMAP_THRESHOLD_=33554432`, `MALLOC_TRIM_THRESHOLD_=68719476736` (đúng giá trị E10-RM).

## Cổng chung
`studies/linux_profile/run_confirm.sh` kiểm trước/sau mỗi thí nghiệm: CPU 8 offline, boost 0, không swap, timer apt không chạy, còn ≥ 500 MB,
`lock_env.sh verify 2 --seconds 10` đạt. HEAD = tag, cây `sponge-sim` sạch. Không chạy việc khác trên máy trong lúc đo (quy tắc 9).

## Thí nghiệm (thứ tự cố định; smoke cả hai, dừng chờ duyệt, rồi phiên chính)
1. **E10-C** (chính): `studies/e10r_reference_rerun/run.py --malloc-fixed`, 50 ảnh × 5 seed × 2 phương pháp + 2 nhánh sạch, 3 + 20 lần,
   NMS lồng trong lần gọi, page fault. Ước lượng 3,5–4 giờ (E10-R 3,6 giờ).
2. **E12-M** (phụ): `studies/e12_patch_remeasure_gated/run.py` nguyên bản, 100 ảnh, 12 nhánh, cổng trôi theo khối, chạy với hai biến glibc ở trên.
   Ước lượng 1,2 giờ (E12 ngày 24/11: 70 phút).

## Endpoint
- **E10-C, chính:** (a) tỷ số toàn trình và quy tắc vượt MDE trong phiên như E10; (b) Δt_total so với Δt_harm = 1,667 ms (chính) và 3,333 ms
  (độ nhạy), cận dưới KTC 95% hai tầng ảnh × seed; (c) phân rã Δt_NMS,in / Δt_NMS,micro / Δt_fwd / phần còn lại; (d) quy tắc Amdahl đã đăng ký
  ngày 24/11, không đổi; (e) số lần gọi có page fault khác 0 (mô tả).
- **E12-M, phụ:** các endpoint E12 (H1–H3, TOST ±1%) như `DRAFT_PREREG_E12_patch_remeasure_gated.md`, và tỷ lệ lần gọi ở mức chậm theo nhánh
  ở 640 px (mô tả, cùng cách tính với `revision_posthoc.py:levels`).
- **Đã chốt (03/12/2026):** giữ ngưỡng 1,667 ms (chính) / 3,333 ms (độ nhạy) như đã đăng ký 28/11; KHÔNG đo thêm 640 px của E9-R với
  glibc cố định (mức cố định theo ảnh và không có hai mức ở 640 px).

## Dự đoán (theo E10-RM, không mù)
- E10-C: page fault khác 0 ở dưới 1% lần gọi; MDE trong phiên < 1%; tỷ số toàn trình vượt 1 + MDE ở ≥ 5/6 ô; Δt_total vượt 1,667 ms ở ≥ 5/6 ô;
  phần còn lại ngoài NMS < 2 ms.
- E12-M: kết luận H1–H3 của E12 giữ nguyên ở 320 px; ở 640 px tỷ lệ mức chậm không khác nhau giữa nhánh sạch và nhánh patch quá 3 điểm %.

## Phân tích (commit trước tag)
`studies/e10_reference/analyze.py` (endpoint kiểu E10), `studies/e10r_reference_rerun/analyze_new.py` (endpoint mới; nếu Spearman không xác định
vì page fault hằng số thì dùng lớp bọc `results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py`, đã có từ 28/11),
`studies/e12_patch_remeasure_gated/analyze.py`. Bootstrap 20 000 lần, seed như các script.

## Báo cáo và quyết định
Báo mọi endpoint nguyên trạng, kể cả trái dự đoán; kèm MDE. Một phiên chính mỗi thí nghiệm; chạy lại chỉ khi hỏng kỹ thuật, ghi DEVIATIONS trước.
Nếu E10-C xác nhận: E10-C thay E10-RM làm kết quả chính về tấn công toàn ảnh trong bài, E10-R giữ làm bằng chứng về sai lệch do bộ cấp phát.
Nếu không xác nhận: báo nguyên trạng, bỏ con số 8–11,6 ms khỏi tóm tắt và kết luận.

## Ngoài phạm vi
CPU đa luồng, GPU (PREREG riêng), Pi 3B, E1, E9-R.

## Đầu ra
`runs/amd-confirm/<smoke|full>/<thí nghiệm>/` trên máy live; sao về `sponge-sim/results/amd_confirm_20261203/` kèm SHA-256 hai phía trước khi tắt máy.
