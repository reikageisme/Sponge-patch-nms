# Các bản của bài (mỗi bản một thư mục, không zip)

| Thư mục | Là gì | Dùng khi nào |
|---|---|---|
| `EN_2026-12-19_apa7-thu-tu-trich-dan/` | **Bản mới nhất.** Bản 15/12 (đối chiếu số công bố) gộp với các sửa 19/12: tóm tắt rút còn 240 từ (đếm khắt khe), tài liệu tham khảo chuẩn APA 7 và đánh số theo thứ tự trích dẫn lần đầu (thầy Nam yêu cầu), Daedalus đổi sang bản tạp chí IEEE TCYB 2022, thêm DOI NICGSlowDown và Bit-Flip; mọi DOI/link đã kiểm 19/12. Gontara 2026 và Gu 2026 vẫn chỉ là preprint. | Gửi thầy, biên dịch PDF. |
| `EN_2026-12-15_doi-chieu-so-cong-bo/` | Bản trước (15/12). Bản sửa theo phản biện cùng ngày, thêm đối chiếu số làm chậm đã công bố của Phantom Sponges và Overload qua quan hệ Amdahl (Bảng 16, mục 6.3; post hoc, số chép từ bảng của bài gốc). | Tham khảo. |
| `EN_2026-12-15_sua-theo-phan-bien/` | Bản trước (15/12), chưa có Bảng 16. Bản 05/12 sửa theo góp ý kiểu phản biện 15/12: thêm độ trễ đuôi (p99, tỷ lệ vượt p99 sạch; Bảng 12), vị trí ứng viên tấn công thật trên bản đồ hình học (Hình 7), hình phiên nhiều lõi (Hình 8), bảng các phiên đo và tag (Bảng 2), phiên bản phần mềm, bốn tài liệu về sai lệch đo hiệu năng; tóm tắt viết lại theo ba thông điệp; khai báo AI và dòng phiên nhiều lõi viết thống nhất. Phân tích mới đều post hoc, không đo mới; vẫn thiếu GPU. | Tham khảo. |
| `EN_2026-12-05_ban-day-du-thieu-GPU/` | Bản trước (05/12). Bài tiếng Anh đầy đủ (đo lại 28/11, phiên xác nhận 03/12, phiên đa lõi 04/12, trả lời 6 góp ý của thầy); chỉ thiếu phần GPU. Tóm tắt 250 từ (19/12 đã cập nhật APA 7 nhưng thiếu các sửa 15/12, đừng dùng); 14 bảng / 1663 số đã kiểm khớp nguồn; không còn mã thí nghiệm nội bộ (E9-R, E10-C, …) trong bài, bảng và hình. | Tham khảo. |
| `VI_2026-11-24_ban-tieng-viet-cu/` | Bản tiếng Việt đóng băng ở lần cập nhật cuối (commit c7ca8e3, 24/11). Chưa có các phiên đo sau 24/11. | Chỉ tham khảo. |

Biên dịch: mở thư mục trên Overleaf (New Project > Upload Project, chọn toàn bộ file, giữ `figures/` và `tables_q3/`), trình biên dịch
XeLaTeX, biên dịch hai lần. Máy có TeX: `xelatex main && bibtex main && xelatex main && xelatex main` (bản VI: `mainvi`).

Nguồn đang làm việc vẫn nằm ở `paper_en/` (`main.tex`, `figures/`, `tables_q3/`, …) vì các script sinh bảng và vẽ hình ghi vào đó.
Xuất một bản mới: `python -X utf8 paper_en/make_bundle.py EN_<yyyy-mm-dd>_<mo-ta-ngan>` (không ghi đè bản đã có).
File cũ không còn dùng (bản nháp TODO, nguồn `mainvi.tex`, 3 hình không bài nào dùng) ở `paper_en/_luu_tru/`.
Gói `sponge_paper.zip` cũ đã bỏ (vẫn còn trong lịch sử git).
