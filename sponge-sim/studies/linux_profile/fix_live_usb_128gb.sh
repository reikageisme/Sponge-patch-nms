#!/usr/bin/env bash
# Chuyển phần "lưu thay đổi" của USB Xubuntu live từ file 4 GB (giới hạn FAT32) sang một phân vùng ext4 nhãn "writable"
# chiếm phần còn trống của ổ (ổ ADATA SP900 128 GB: FAT32 30 GB + khoảng 89 GB chưa phân vùng), giữ nguyên mọi thứ đã cài
# (venv, SSH, khóa máy chủ, authorized_keys), rồi sửa cấu hình SSH. Viết 03/12/2026 sau khi đọc (chỉ đọc) ổ từ Windows:
#   - /sponge-live/writable: ext4 4,29 GB, đã dùng 3,09 GB, trạng thái sạch;
#   - /etc/ssh/sshd_config trong lớp ghi chỉ còn 1 dòng (PasswordAuthentication yes) từ 24/11: mất Include và Subsystem sftp.
#
# CHẠY THẾ NÀO (người dùng tự chạy, trên chính máy đo, KHÔNG phải ở chế độ lưu thay đổi):
#   1. Khởi động USB, ở menu GRUB chọn "Try or Install Xubuntu" (KHÔNG chọn mục "luu thay doi tren USB").
#   2. Mở Terminal:  sudo bash /cdrom/sponge-fix/fix_live_usb_128gb.sh
#   3. Đọc từng câu hỏi, gõ đúng chữ được yêu cầu để đi tiếp. Script dừng ngay nếu thấy điều gì khác dự kiến.
#   4. Khởi động lại, chọn mục mặc định "Xubuntu Live - luu thay doi tren USB", rồi kiểm theo phần cuối script in ra.
# Không xóa dữ liệu: file 4 GB cũ được đổi tên thành writable.old-4gb (vẫn nằm trên ổ); bản sshd_config cũ được giữ .bak.
set -euo pipefail

say() { printf '\n== %s\n' "$*"; }
die() { printf '\nDỪNG: %s\n' "$*" >&2; exit 1; }
ask() { local want="$1" msg="$2" ans; read -r -p "$msg [gõ '$want' để tiếp tục]: " ans; [ "$ans" = "$want" ] || die "không xác nhận"; }

[ "$(id -u)" = 0 ] || die "cần chạy bằng sudo"
grep -qw persistent /proc/cmdline && die "đang chạy ở chế độ lưu thay đổi; khởi động lại và chọn 'Try or Install Xubuntu'"

say "1. Tìm ổ USB đang chứa hệ live (/cdrom)"
src=$(findmnt -no SOURCE /cdrom) || die "không thấy /cdrom"
disk="/dev/$(lsblk -no PKNAME "$src")"
[ -b "$disk" ] || die "không xác định được ổ chứa $src"
label=$(lsblk -no LABEL "$src")
lsblk -o NAME,SIZE,FSTYPE,LABEL,MODEL "$disk"
[ "$label" = "XUBUNTU 24_" ] || die "nhãn phân vùng là '$label', không phải 'XUBUNTU 24_' như đã kiểm từ Windows"
[ "$(lsblk -nro NAME "$disk" | wc -l)" = 2 ] || die "$disk đã có nhiều hơn một phân vùng; không tự sửa"
img=/cdrom/sponge-live/writable
[ -f "$img" ] || die "không thấy $img"
img_bytes=$(stat -c %s "$img")
echo "Ổ: $disk ($(lsblk -dno SIZE,MODEL "$disk")), phân vùng hệ live: $src, file lưu thay đổi: $img ($img_bytes byte)"

say "2. Kiểm file 4 GB cũ (chỉ đọc)"
e2fsck -fn "$img" || die "e2fsck báo lỗi trên file cũ; không chép"

say "3. Phần trống của ổ"
parted -s "$disk" unit MiB print free
end1=$(parted -sm "$disk" unit MiB print | awk -F: '$1=="1"{gsub("MiB","",$3); print $3}')
start2=$(awk -v e="$end1" 'BEGIN{print int(e)+1}')
echo "Phân vùng mới sẽ đi từ ${start2}MiB tới hết ổ."
ask TAO-PHAN-VUNG "Tạo phân vùng thứ 2 (ext4, nhãn writable) trên $disk, KHÔNG đụng phân vùng 1?"

say "4. Tạo phân vùng 2"
parted -s "$disk" mkpart primary ext4 "${start2}MiB" 100%
partprobe "$disk" || true
udevadm settle
part=$(lsblk -nrpo NAME "$disk" | sed -n 3p)
[ -b "$part" ] || die "không thấy phân vùng mới (có thể cần khởi động lại rồi chạy lại script)"
echo "Phân vùng mới: $part ($(lsblk -no SIZE "$part"))"

say "5. Chép lớp ghi cũ sang phân vùng mới, kiểm, nới ra hết phân vùng"
dd if="$img" of="$part" bs=4M status=progress conv=fsync
cmp -n "$img_bytes" "$img" "$part" || die "bản chép khác bản gốc"
e2fsck -f -y "$part"
resize2fs "$part"
e2label "$part" writable
lsblk -o NAME,SIZE,FSTYPE,LABEL "$disk"

say "6. Sửa cấu hình SSH trong lớp ghi mới (giữ bản cũ .bak)"
mnt=$(mktemp -d)
mount "$part" "$mnt"
ssh_dir="$mnt/upper/etc/ssh"
[ -f "$ssh_dir/sshd_config.ucf-dist" ] || { umount "$mnt"; die "không thấy cấu hình mặc định sshd_config.ucf-dist"; }
cp -p "$ssh_dir/sshd_config" "$ssh_dir/sshd_config.bak-20261203"
cp -p "$ssh_dir/sshd_config.ucf-dist" "$ssh_dir/sshd_config"   # mặc định Ubuntu: Include, UsePAM, Subsystem sftp
conf="$ssh_dir/sshd_config.d/00-sponge-live.conf"
cp -p "$conf" "$conf.bak-20261203"
cat > "$conf" <<'EOF'
# Xubuntu Live research workstation (sửa 03/12/2026). Giữ đúng hành vi đang chạy được tới 28/11 (mọi địa chỉ, khóa hoặc mật khẩu)
# để không tự khóa mình; chỉ bỏ giới hạn 192.168.1.0/24 (trước đây không có hiệu lực vì thiếu Include) để vào được qua Tailscale.
# Siết lại sau khi chắc chắn khóa của laptop có trong authorized_keys: PasswordAuthentication no.
PermitRootLogin no
AllowUsers xubuntu
PasswordAuthentication yes
KbdInteractiveAuthentication no
PubkeyAuthentication yes
EOF
chmod 644 "$conf"
echo "authorized_keys hiện có: $(wc -l < "$mnt/upper/home/xubuntu/.ssh/authorized_keys") khóa"
sync; umount "$mnt"; rmdir "$mnt"

say "7. Cất file 4 GB cũ (đổi tên, không xóa) để hệ live dùng phân vùng mới"
mount -o remount,rw /cdrom
mv "$img" "$img.old-4gb"
sync
mount -o remount,ro /cdrom || true

say "XONG. Khởi động lại, chọn mục mặc định 'Xubuntu Live - luu thay doi tren USB', rồi trong Terminal kiểm:"
cat <<'EOF'
  df -h /                                  # phải thấy khoảng 85-89 GB
  grep -c . /var/log/auth.log              # lịch sử cũ còn nguyên (khoảng 1500 dòng) = đã dùng đúng lớp ghi
  sudo sshd -t && echo SSHD_CONFIG_OK      # cấu hình SSH hợp lệ
  systemctl is-active ssh.socket           # active
  hostname -I                              # địa chỉ để SSH từ laptop
Từ laptop:  ssh xubuntu@<địa chỉ>   rồi thử  scp <file nhỏ> xubuntu@<địa chỉ>:/tmp/   (scp cần Subsystem sftp, đã sửa)
Nếu laptop báo "REMOTE HOST IDENTIFICATION HAS CHANGED": so vân tay `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`
trên máy đo với vân tay laptop in ra, khớp thì `ssh-keygen -R <địa chỉ>` trên laptop rồi vào lại.
EOF
