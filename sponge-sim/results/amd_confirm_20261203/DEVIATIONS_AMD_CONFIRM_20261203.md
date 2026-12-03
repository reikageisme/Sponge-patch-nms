# Sai lệch so với PREREG_AMD_CONFIRM_20261203.md

Tag: `prereg-amd-confirm-20261203` (c488ece). File này viết TRƯỚC smoke, để ngoài commit của tag (runner yêu cầu HEAD = tag);
sẽ commit sau phiên đo, không sửa nội dung đã ghi, chỉ thêm mục mới.

## Trước smoke (môi trường, không đổi code)
1. **USB live dựng lại.** Ngày 03/12 máy đo khởi động thành phiên live trắng (không có SSH). Kiểm trên Windows: mục thư mục
   `\sponge-live` của USB 8 GB (FAT32) trỏ vào cụm 3, cụm này đã bị Windows ghi đè bằng `System Volume Information`; file persistence
   `writable` (ext4, 3 GiB) còn nguyên dưới dạng chuỗi cụm mồ côi. Đã: (a) sao lưu nguyên USB thành ảnh 8 053 063 680 byte;
   (b) trích chuỗi cụm có superblock ext4 (786 432 cụm, đúng kích thước trong superblock), sha256
   c10850a36cfd08fd4c0e3830bb0a7e3d6ec32e2373212d2a89d6e26c3c87e397; (c) trên một bản sao: `e2fsck -fy` (sửa checksum bitmap nhóm 3,
   gom inode mồ côi), `resize2fs` lên 4 294 963 200 byte (giới hạn file FAT32), `e2fsck -fn` sạch, sha256
   dd23b011b527361d3a318717eb6807c730ccdb5e8a6236701764cc688d0c9fc4; (d) chép hệ thống live (770 file, khớp `md5sum.txt` khi đọc lại
   từ ổ) và persistence lên ổ USB khác ("ADATA SP900", phân vùng FAT32 30 GB, MBR), persistence đọc lại không qua bộ đệm khớp sha256.
   **Bổ sung (khi khởi động trên máy đo, 03/12 23:30-23:50):** trên ổ ADATA đã có thêm phân vùng ext4 nhãn `writable` 89,2 GB
   (theo hướng `fix_live_usb_128gb.sh`, commit 43a57b5, người dùng làm trên máy đo) nhưng lớp ghi trong đó là lớp MỚI (278 MB, chưa có
   repo/venv); casper chọn phân vùng này thay cho file `/sponge-live/writable` (file vẫn còn, sha256 đọc lại trên máy đo = dd23b011…,
   khớp). Người dùng đã cài lại `openssh-server`, `linux-tools` (turbostat) và thêm khóa SSH; khóa máy chủ SSH vì vậy là khóa mới
   (ED25519 SHA256:7IcRU39urCdj72L5ZKckVLG+PKyEUddqG8WiJlZoye4). Tôi đã: mount file cũ chỉ đọc (`ro,loop,noload`), chép nguyên
   `~/ws` (repo + venv của 28/11, 1 742 MB) sang lớp ghi mới bằng `cp -a`, và cài lại đúng hai gói của 24/11 bằng
   `apt-get install --no-install-recommends git python3-psutil` (git 1:2.43.0-1ubuntu7.5, psutil 5.9.8). Kernel 7.0.0-31-generic, giống
   28/11. Lớp ghi còn khoảng 84 GB. Không cài thêm gói nào khác so với danh sách gói của lớp ghi cũ ngoài `ncurses-term`, `ssh-import-id`
   (đi kèm openssh-server do người dùng cài).
   Lưu ý phần cứng: ổ "ADATA" từng tự ngắt kết nối khi ghi (Windows event 51/153, 03/12 23:03-23:06) trước khi được cắm lại;
   sau đó chkdsk sạch và mọi hash khớp. Nếu ổ lỗi trong lúc đo, phiên đó là hỏng kỹ thuật.
2. **Repo trên máy đo** là clone nông, thưa của 28/11 (bỏ `sponge-sim/results/`, `figures/`), chuyển sang tag bằng
   `git fetch --depth 1 origin tag prereg-amd-confirm-20261203` + `git checkout --detach`. HEAD = c488ece; `git diff HEAD -- sponge-sim` sạch.
   Bản chưa commit của `DEVIATIONS_AMD_REVISION_20261128.md` trùng byte với bản trong tag nên được bỏ trước checkout.
3. **Đầu vào trong RAM** như 28/11: `inputs_confirm_20261201.tar` (sha256 khớp PREREG) giải nén vào `/dev/shm/in`, `INPUTS_SHA256.txt`
   khớp; `outputs`, `yolov8n.pt`, `INPUTS_SHA256.txt` và `sponge-sim/results/e7_gpu/final/runs/e7` là liên kết tượng trưng tới đó.
   Phân vùng Data (D:) mount chỉ đọc để lấy gói rồi gỡ trước khi đo.
4. **Không có tmux:** smoke và phiên chính chạy bằng `setsid nohup` (như 28/11). SSH qua LAN bằng khóa.
5. **Timer** apt-daily, apt-daily-upgrade, motd-news, man-db, fstrim: `systemctl stop` trước smoke (không disable).
6. **Không dừng chờ duyệt sau smoke.** PREREG ghi "smoke cả hai rồi dừng chờ duyệt". Ngày 03/12 người dùng dặn trong phiên chat:
   "test ssh rồi chạy toàn bộ hoàn thiện hoàn hảo nhất" và "tôi treo xuyên đêm ... bạn cứ tự làm A tới z full nhé đừng hỏi gì cả".
   Vì vậy phiên chính được khởi động ngay sau khi smoke qua mọi kiểm tra kỹ thuật (thoát mã 0, đủ DONE/ALL_DONE, cổng xung trước/sau
   qua, không lỗi trong run.log). Smoke KHÔNG được dùng để xem kết quả hay chỉnh tham số; nếu smoke hỏng thì không chạy phiên chính.

## Sau smoke, trước phiên chính (03/12 17:25 UTC)
7. Smoke (RUN_ID=smoke) qua: thoát mã 0, ALL_DONE, cổng xung trước/sau của cả hai thí nghiệm trong ±1% (3 575-3 579 MHz), `malloc_env`
   của E10-C ghi đúng hai ngưỡng glibc, E12-M nhận 2/2. Không đọc số đo của smoke.
   Khác 28/11 một điểm kỹ thuật: thư mục `~/ws/repo/.ultralytics` (YOLO_CONFIG_DIR) không có trong bản chép nên ultralytics in cảnh báo
   "not writable" và dùng `/tmp/Ultralytics` cho file settings.json. Đã `mkdir .ultralytics` trước phiên chính (thư mục ngoài `sponge-sim`,
   không thuộc git). Chỉ ảnh hưởng nơi đặt file cấu hình, không đổi tham số đo.
