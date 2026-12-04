# Sai lệch so với PREREG_AMD_MULTICORE_20261204.md (chỉ thêm mục, không sửa mục cũ)

1. (04/12/2026, trước smoke, máy đo) Môi trường lúc chuẩn bị: HEAD = tag `prereg-amd-multicore-20261204` (d383a6a), `git diff -- sponge-sim`
   sạch; git báo `DEVIATIONS_AMD_CONFIRM_20261203.md` nằm ngoài mẫu sparse nên giữ bản trên máy (bản 7 mục đã sao về 03/12), không ảnh
   hưởng runner. Đầu vào `/dev/shm/in` khớp `INPUTS_SHA256.txt`; 500 ảnh COCO; không swap; timer apt dừng; ~82 GB trống; máy chưa khởi động
   lại từ phiên xác nhận (uptime 6 h 55 min). Lúc nghỉ boost = 1 (lock_env_multi tắt khi khóa và trả lại khi mở, như smoke 04/12).
   Phiên desktop vẫn mở như ở phiên xác nhận: Xorg (~50% một CPU) và `btop` trong xfce4-terminal của người dùng; không tắt, không ghim lại
   tiến trình nào (giữ môi trường như các phiên đơn lõi). Ở mức 5 lõi chỉ còn CPU 0/6 cho các tiến trình này, nên nhiễu mức 5 có thể lớn hơn;
   MDE A/A của từng mức đo đúng sàn nhiễu đó.

2. (04/12/2026, sau smoke, trước phiên chính) Smoke `RUN_ID=smoke` cả bốn mức 23:27-23:45 UTC: mọi mức rc=0, đủ DONE/ALL_DONE, mọi cổng
   xung trước/sau qua (3 575 MHz trên mọi lõi của mức), lock không phải thử lại lần nào. Kiểm kỹ thuật (không đọc số đo): bản ghi `pin`
   của mọi thí nghiệm có `torch_threads` = 1/2/4/5 đúng mức; `manifest.json` ghi affinity của tiến trình cha (mọi CPU online), không phải
   của worker đo, nên số luồng/ghim lấy từ bản ghi `pin`. Chuyển sang phiên chính `RUN_ID=full-01`, thứ tự 1 → 2 → 4 → 5, không đổi gì.
