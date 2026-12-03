# Đăng ký trước: CPU nhiều lõi trên máy AMD khóa xung (soạn 03/12/2026, chốt 04/12/2026)

**Trạng thái: CÓ HIỆU LỰC từ tag `prereg-amd-multicore-20261204`.** Bản nháp là `DRAFT_PREREG_AMD_MULTICORE_20261203.md` (commit ad8779c,
bổ sung kết quả smoke công cụ khóa ở 708e9a1). Trả lời góp ý số 6 của thầy (chỉ một lõi, một luồng).

**Ai chốt và vì sao.** Các mục "CHỜ CHỐT" của bản nháp được chốt theo đúng phương án đề xuất trong bản nháp, do Claude (trợ lý lập trình)
chốt ngày 04/12/2026 theo chỉ thị thường trực của tác giả trong phiên chat 03-04/12: "test ssh rồi chạy toàn bộ hoàn thiện hoàn hảo nhất",
"bạn cứ tự làm A tới z full nhé đừng hỏi gì cả", "làm hoàn thiện những thứ còn thiếu á". Tác giả chưa đọc bản chốt này trước tag; mọi kết
quả của phiên này phải được tác giả duyệt lại trước khi đưa vào bài như kết quả chính, và có thể chỉ được báo như phiên mô tả.

**Đã thấy dữ liệu:** toàn bộ đơn lõi 24/11, 28/11 và phiên xác nhận 03/12 (E10-C: Δt_total 7,06–10,0 ms, tỷ phần NMS sạch < 0,3%).
Dự đoán không mù.

## Lý do
Mọi số thời gian của bài đo trên một lõi vật lý, torch một luồng. Khi forward chạy song song trên nhiều lõi mà NMS vẫn tuần tự, tỷ phần
NMS trong một khung phải tăng theo số luồng (H4 của bài: Δt_total ≈ Δt_NMS khi các công đoạn khác không đổi). Phiên này kiểm dự đoán đó
trên cùng máy, cùng tần số.

## Môi trường
Như `PREREG_AMD_CONFIRM_20261203.md` (Xubuntu live trên ổ ADATA, Ryzen 5 5500, `amd-pstate-epp`, 3 600 000 kHz cố định, boost tắt toàn
hệ thống, không swap, timer apt đã dừng, lớp ghi ≥ 500 MB, cùng venv, cùng đầu vào trong `/dev/shm`). Biến glibc
`MALLOC_MMAP_THRESHOLD_=33554432`, `MALLOC_TRIM_THRESHOLD_=68719476736` đặt cho MỌI thí nghiệm (giống E10-C). CPU n và n+6 là hai luồng
SMT của một lõi; lõi 0 là lõi khởi động, không dùng.

Khóa xung: `studies/linux_profile/lock_env_multi.py` (sha256 9eff38de…, không đổi so với ad8779c). Smoke ngày 04/12
(`results/multicore_lock_smoke_20261204/`): ở {2,3}, {2,3,4,5}, {1,…,5} khóa và kiểm được 3 575 MHz, 100% bận trên mọi lõi; sau mỗi lần
mở khóa mọi policy/online/boost trùng hệt trước. Lần gọi turbostat đầu tiên sau khi máy nghỉ lỗi ("Insanely slow TSC rate") ở 2/2 phiên,
nên runner gọi turbostat một lần bỏ đi trước mỗi lần kiểm và lock được thử lại đúng một lần (lock lỗi luôn tự khôi phục).

## Mức luồng (đã chốt)
Bốn mức, mỗi mức một phiên khóa riêng, thứ tự cố định 1 → 2 → 4 → 5:
1 = CPU {2}, 2 = {2,3}, 4 = {2,3,4,5}, 5 = {1,…,5}; torch `set_num_threads` = số lõi (runner đọc `SPONGE_PROFILES`).
Mức 1 lặp lại điều kiện đơn lõi trong cùng phiên, làm mốc cho các mức khác (không gộp với số đơn lõi cũ).

## Runner
`studies/linux_profile/multicore_session.sh smoke|full 1 2 4 5` (lock → `run_multicore_v2.sh` → unlock cho từng mức, dừng ở mức đầu tiên
lỗi). `run_multicore_v2.sh` là bản sao có sửa của `run_multicore.sh` (sha256 9470247f…, giữ nguyên): thêm export hai biến glibc (bản gốc có
chú thích nhưng thiếu lệnh) và turbostat khởi động. Cổng trước/sau mỗi thí nghiệm: luồng SMT anh em tắt, boost 0, không swap, timer apt
không chạy, ≥ 500 MB, `lock_env_multi.py verify` (mọi mẫu trong ±1%, ≥ 95% bận). HEAD = tag, cây `sponge-sim` sạch.

## Thí nghiệm mỗi mức (thứ tự cố định)
1. **A/A sạch** 320 và 640 px (`e5_protocol/run.py`, 100 ảnh, như `prereg-aa-linux-20261124`): sàn nhiễu và MDE riêng của mức.
2. **E9MC** (`studies/multicore/e9_reduced.py`: YOLOv8n, 320 px, rời nhau và trộn, N ∈ {0, 10, 100, 1000, 2100}, 4 backend, 20 ảnh, có
   và không cap 300). Lưới N thô hơn E9-R nên N_harm chỉ có độ phân giải của lưới này.
3. **E10-C rút gọn** (`e10r_reference_rerun/run.py --malloc-fixed --n-images 20`: YOLOv5s 640 px, 20 ảnh × 5 seed × 2 phương pháp +
   2 nhánh sạch, 3 + 20 lần).

## Trình tự
Tag → smoke cả bốn mức (`RUN_ID=smoke`) → kiểm kỹ thuật (thoát 0, đủ DONE/ALL_DONE, cổng xung qua, không lỗi trong run.log; KHÔNG đọc số
đo smoke) → phiên chính `RUN_ID=full-01` cả bốn mức → mang về với SHA hai phía → mở khóa. Không dừng chờ duyệt sau smoke (chỉ thị trên).
Một phiên chính mỗi mức; chạy lại chỉ khi hỏng kỹ thuật, ghi DEVIATIONS trước.

## Endpoint
- **Chính:** (1) tỷ phần NMS trong một khung sạch của E10-C rút gọn (trung bình theo ảnh của nms_in/total ở nhánh sạch, KTC 95% bootstrap
  theo ảnh), từng backend, theo số lõi; (2) Δt_total của tấn công (ms, KTC 95% hai tầng) từng ô của E10-C rút gọn, theo số lõi, kèm MDE
  trong phiên và MDE A/A của từng mức.
- **Phụ:** forward/NMS/toàn trình sạch (trung vị ms) theo số lõi; tỷ số toàn trình E9MC ở N = 1000 và 2100 so với N = 0 (rời nhau, không
  cap); N_harm của E9MC; số lần gọi có page fault khác 0 (mô tả). Ngưỡng gây hại như 28/11: 1,667 ms (chính) / 3,333 ms (độ nhạy).

## Dự đoán (theo H4, không mù)
- Forward sạch giảm khi tăng số lõi; Δt_NMS gần như không đổi (NMS tuần tự); tỷ phần NMS và tỷ số toàn trình tăng theo số lõi.
- Δt_total của E10-C rút gọn giữ cùng bậc với đơn lõi (vài ms đến khoảng 11 ms) và vượt 1,667 ms (cận dưới KTC 95%) ở ≥ 5/6 ô ở mọi mức.
- Tỷ số toàn trình E9MC ở N = 2100 (rời nhau, không cap) lớn hơn ở mức 4 lõi so với mức 1 lõi với mọi backend.

## Phân tích (commit trước tag)
`studies/multicore/analyze_levels.sh <thư mục RUN_ID> <thư mục analysis>`: mỗi mức riêng gọi `e5_protocol/analyze.py` (A/A),
`e9_pipeline/analyze.py --part a` (MDE từ A/A của chính mức đó), `results/amd_revision_20261128/analysis/n_harm_e9r.py` (N_harm qua
`diag_posthoc.b3_e9`), `e10_reference/analyze.py` (với E1 24/11), `e10r_reference_rerun/analyze_new.py` (lớp bọc Spearman nếu page fault
hằng số); rồi `studies/multicore/levels_summary.py` gộp mô tả. Đã chạy thử 04/12 trên dữ liệu đơn lõi có sẵn sắp theo bố cục của phiên
này (A/A 24/11, E9-R lọc về lưới E9MC, E10-C): chạy hết, A/A cho lại đúng số 24/11. So sánh giữa các mức là mô tả (không kiểm định gộp).

## Ngoài phạm vi
GPU (máy AMD có GTX 560 Ti, Fermi, PyTorch hiện hành không hỗ trợ; cần máy khác, PREREG riêng), Raspberry Pi.

## Đầu ra
`runs/amd-multicore/<smoke|full-01>/cores<k>/<thí nghiệm>/` trên máy live; sao về `sponge-sim/results/amd_multicore_20261204/` kèm SHA-256
hai phía trước khi mở khóa/tắt máy. Sai lệch: `prereg/DEVIATIONS_AMD_MULTICORE_20261204.md` (viết trên máy trước smoke, chỉ thêm mục).
