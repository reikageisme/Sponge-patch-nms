# BẢN NHÁP đăng ký trước: CPU nhiều lõi trên máy AMD khóa xung (soạn 03/12/2026)

**Trạng thái: NHÁP, CHƯA có hiệu lực.** Trả lời góp ý số 6 của thầy (chỉ một lõi, một luồng). Có hiệu lực khi tác giả chốt các mục
"CHỜ CHỐT", đổi tên thành `PREREG_AMD_MULTICORE_<ngày>.md`, commit và tạo tag `prereg-amd-multicore-<ngày>` TRƯỚC smoke.
Chỉ đo SAU phiên xác nhận E10-C/E12-M (`PREREG_AMD_CONFIRM_20261203.md`), không chen vào phiên đó.

## Lý do
Mọi số thời gian của bài đo trên một lõi vật lý, torch một luồng. Khi forward chạy song song trên nhiều lõi mà NMS vẫn tuần tự,
tỷ phần NMS trong một khung phải tăng theo số luồng (H4 của bài: Δt_total ≈ Δt_NMS khi các công đoạn khác không đổi). Phiên này kiểm
dự đoán đó trên cùng máy, cùng tần số.

**Đã thấy dữ liệu:** toàn bộ đơn lõi 24/11, 28/11 (và phiên xác nhận nếu đã chạy). Dự đoán không mù.

## Môi trường
Như `PREREG_AMD_CONFIRM_20261203.md` (Xubuntu live, Ryzen 5 5500, `amd-pstate-epp`, 3 600 000 kHz, boost tắt toàn hệ thống, không swap,
timer apt đã dừng, lớp ghi ≥ 500 MB, cùng venv, cùng biến glibc cố định của E10-C). Ryzen 5 5500 có 6 lõi, CPU n và n+6 là hai luồng SMT
của một lõi. Lõi 0 là lõi khởi động, không đưa vào phép đo và không tắt được, nên mức cao nhất là 5 lõi (CPU 1-5).

Khóa xung: `studies/linux_profile/lock_env_multi.py` (bản sao mới của `lock_env.py`, không sửa bản cũ): khóa từng lõi trong danh sách ở
3,6 GHz, tắt luồng SMT anh em của từng lõi, cổng `verify` tải đồng thời mọi lõi và yêu cầu mọi mẫu turbostat trong ±1%, ≥ 95% bận.
**Chưa chạy trên máy đo**: smoke đầu tiên phải gồm lock → verify → unlock và so lại mọi policy với giá trị trước khi khóa.

## Mức luồng (CHỜ CHỐT)
Đề xuất: 1, 2, 4 lõi = CPU {2}, {2,3}, {2,3,4,5}; torch `set_num_threads` = số lõi; mỗi mức một phiên khóa riêng.
Tùy chọn thêm mức 5 = CPU {1,…,5}. Mức 6 luồng của sổ tay 01/12 không làm được vì cần lõi 0.

## Thí nghiệm mỗi mức (thứ tự cố định)
1. **A/A sạch** (như `prereg-aa-linux-20261124`, 320 và 640 px): sàn nhiễu và MDE riêng của mức luồng đó.
2. **E9-R rút gọn** (YOLOv8n, 320 px, rời nhau và trộn, N ∈ {0, 10, 100, 1000, 2100}, 4 backend, 20 ảnh): Δt_total và tỷ phần NMS.
3. **E10-C rút gọn** (YOLOv5s 640 px, glibc cố định, 20 ảnh × 5 seed × 2 phương pháp + 2 nhánh sạch, 3 + 20 lần).

## Endpoint
- Chính: tỷ phần NMS trong một khung sạch và Δt_total của tấn công (ms) theo số lõi, kèm KTC 95% và MDE của từng mức.
- Phụ: forward sạch (ms) theo số lõi; N_harm của E9-R rút gọn theo số lõi; số lần gọi có page fault khác 0 (mô tả).
- Ngưỡng gây hại như 28/11: 1,667 ms (chính) / 3,333 ms (độ nhạy).

## Dự đoán (theo H4, không mù)
- Forward sạch giảm khi tăng số lõi; Δt_NMS gần như không đổi (NMS tuần tự); tỷ phần NMS và tỷ số toàn trình tăng theo số lõi.
- Δt_total của E10-C rút gọn giữ cùng bậc với đơn lõi (vài ms đến khoảng 11 ms), vượt 1,667 ms ở mọi mức nếu E10-C đơn lõi xác nhận.

## Việc phải xong TRƯỚC tag (CHỜ CHỐT)
- ĐÃ VIẾT (03/12, chưa chạy trên máy đo): `studies/linux_profile/run_multicore.sh smoke|full <1|2|4|5>`. Không cần lớp bọc profile:
  mọi runner đọc danh sách CPU của tên `P1_cpu2` từ biến `SPONGE_PROFILES` (`hw_linux.profiles`) rồi gọi `torch.set_num_threads(len(cpus))`,
  và worker con thừa hưởng biến môi trường; runner đặt `SPONGE_PROFILES={"P1_cpu2":[<danh sách>]}` và ghi nó vào `profiles.json`.
  A/A chạy KHÔNG có `--require-lock` (cờ này chỉ nhận một CPU logic); khóa được kiểm bằng `lock_env_multi.py verify <danh sách>` trước và
  sau mỗi thí nghiệm, kèm kiểm luồng SMT anh em (CPU n+6) đã tắt.
- ĐÃ VIẾT: E9 rút gọn `studies/multicore/e9_reduced.py` (nạp worker của `e9_pipeline/run.py`, như E9-R; 320 px, N ∈ {0, 10, 100, 1000, 2100},
  rời nhau + trộn, 4 backend, 20 ảnh, cap 300 như E9). E10-C rút gọn = `e10r_reference_rerun/run.py --malloc-fixed --n-images 20`.
- Còn lại trước tag: smoke đầu tiên của `lock_env_multi.py` (lock → verify → unlock, so policy) và smoke của runner ở mức 2.
- ĐÃ SMOKE `lock_env_multi.py` (04/12, `results/multicore_lock_smoke_20261204/`): các mức {2,3}, {2,3,4,5}, {1,…,5} khóa và kiểm được ở
  3 575 MHz, 100% bận trên mọi lõi; sau mỗi lần mở khóa, mọi policy/online/boost trùng hệt trước khi khóa. Nhưng lần gọi turbostat đầu
  tiên của mỗi phiên (2/2) lỗi "Insanely slow TSC rate" và công cụ tự khôi phục; các lần sau đều qua. Trước tag cần thêm bước khởi động
  (một lần turbostat bỏ đi hoặc tải ngắn trước `lock`) vào một bản sao mới của runner. Còn: smoke runner ở mức 2, chốt các mục CHỜ CHỐT.
- Ước lượng thời gian sau smoke (mỗi mức khoảng 2-3 giờ, ba mức khoảng 7-9 giờ: có thể tách làm hai buổi, mỗi buổi một PREREG run ID).

## Phân tích (commit trước tag)
Script A/A, `e9_pipeline/analyze.py --part a`, `e10_reference/analyze.py`, `e10r_reference_rerun/analyze_new.py` (lớp bọc Spearman nếu cần),
mỗi mức chạy riêng; so sánh giữa các mức là mô tả (không kiểm định gộp).

## Ngoài phạm vi
GPU (cần chọn máy, PREREG riêng), Raspberry Pi.
