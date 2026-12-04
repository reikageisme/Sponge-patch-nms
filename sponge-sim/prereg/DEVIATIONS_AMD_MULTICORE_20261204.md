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

3. (04/12/2026, sau phiên chính; viết trên laptop, bản trên máy dừng ở mục 2 và đã sao về kèm SHA) Phiên chính `full-01` 23:57-04:36 UTC:
   cả bốn mức rc=0, đủ DONE/ALL_DONE, lock không phải thử lại lần nào, mọi cổng xung qua. Không SSH trong lúc đo; lần kiểm duy nhất lúc
   05:02 UTC (theo yêu cầu của tác giả, sau khi phiên đã xong 04:36). Máy tự mở khóa sau từng mức: không còn `original.json`, governor và
   `scaling_max_freq` của CPU 2 về mặc định. Sao về bằng một tar trên lớp ghi bền (`~/ws/amd_multicore.tar`, 61 MB, sha256 37622a42…) qua
   ssh `cat` (không có sftp); SHA tar trùng hai phía, 309/309 file khớp `results.sha256` viết trên máy.
4. Phân tích chạy trên laptop (WSL kali, Python 3.14.7, numpy 2.4.6, scipy 1.17.1) thay vì trên máy đo, như phiên xác nhận; dùng đúng
   `studies/multicore/analyze_levels.sh` của tag, không sửa. Ở cả bốn mức `analyze_new.py` thường dừng với ZeroDivisionError (Spearman
   page fault không xác định vì page fault gần như hằng số: 3, 0, 0, 2 trên 14 400 lần gọi), nên script đã đăng ký tự chuyển sang lớp bọc
   Spearman của 28/11 như PREREG ghi; log lỗi giữ ở `analysis/cores*/e10cmc_new_plain_failed.log`.
5. Bảng/văn bản: bảng `tab_threads` và số trong văn bản được dựng bằng hai builder mới trong `paper_en/tables_q3/make_tables_en.py`
   (`t_threads`, `t_text_mc`, đọc `analysis/levels_summary.json`), qua lớp bọc dựng một phần như 03/12 (E7 checkpoint không có trên laptop,
   `tab_spec` giữ bản đã commit). Kiểm số (toàn bộ registry và riêng main.tex) khớp. Cột "MDE" của bảng là MDE trong phiên lớn nhất của
   E10-C rút gọn; MDE A/A từng mức (0,03-0,08%) ghi trong văn bản. So sánh giữa các mức là mô tả, như PREREG.
6. Kết quả so với dự đoán (đã đăng ký, không mù): cả ba dự đoán đúng. Forward sạch 264,8 → 152,0 → 102,3 → 94,4 ms; Δt_NMS 7,4-11,0 ms ở
   mọi mức; tỷ phần NMS sạch 0,05-0,20% → 0,13-0,56%; Δt_total 7,2-11,9 ms, 6/6 ô vượt cả hai ngưỡng gây hại ở mọi mức; tỷ số E9MC ở
   N = 2100 (rời nhau, không cap) ở 4 lõi lớn hơn ở 1 lõi với cả bốn backend. Ngoài dự đoán: MDE trong phiên của E10-C rút gọn tăng từ
   0,35% (1 lõi) lên 1,2-2,3% (2-5 lõi), trong khi MDE A/A giữ 0,03-0,08%; mọi ô vẫn vượt MDE trong phiên của mức đó.
7. (04/12/2026, sau khi có kết quả) Tác giả duyệt trong phiên chat: "duyệt cứ làm hết thực nghiệm là được". Ghi nhận: đây là duyệt SAU khi đã
   thấy kết quả, không thay cho việc chốt trước đo; các mức và thiết lập vẫn là bản Claude chốt trước tag (mục "Ai chốt" của PREREG).
   Thí nghiệm còn lại theo góp ý số 6 là GPU: không làm được trên máy AMD (GTX 560 Ti, Fermi), cần máy khác và PREREG riêng.
