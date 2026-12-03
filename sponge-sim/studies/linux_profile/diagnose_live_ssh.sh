#!/usr/bin/env bash
# Chẩn đoán CHỈ ĐỌC: vì sao không SSH được vào USB Xubuntu live (viết 03/12/2026).
# Chạy trên máy đo, ngay sau khi khởi động:  sudo bash /cdrom/sponge-fix/diagnose_live_ssh.sh | tee ~/chan_doan.txt
# Không cài, không sửa gì. Chụp màn hình hoặc gửi file ~/chan_doan.txt cho phiên Claude trên laptop.
echo "== 1. Mục GRUB đã khởi động (phải có chữ 'persistent' thì mới nạp phần lưu thay đổi)"
cat /proc/cmdline
echo
echo "== 2. Phần lưu thay đổi có được nạp không"
findmnt -no SOURCE,FSTYPE,OPTIONS / 2>/dev/null
df -h / | tail -1
ls -la /cdrom/sponge-live/ 2>/dev/null
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS
grep -h -i -E "persist|writable|cow" /var/log/casper.log /run/initramfs/*.log 2>/dev/null | tail -10
dmesg 2>/dev/null | grep -i -E "casper|overlay|EXT4-fs.*(loop|sd)" | tail -10
echo "Số dòng auth.log (khoảng 1500 = đúng phần lưu thay đổi cũ; vài chục = hệ trắng):"
grep -c . /var/log/auth.log 2>/dev/null || echo "không có auth.log"
echo
echo "== 3. SSH server"
command -v sshd || echo "KHÔNG có sshd => hệ đang chạy bản trắng (không nạp phần lưu thay đổi)"
systemctl is-active ssh.socket ssh.service 2>/dev/null
ss -ltnp 2>/dev/null | grep -E ":22\b" || echo "không có gì lắng nghe cổng 22"
[ -x /usr/sbin/sshd ] && sshd -t && echo "SSHD_CONFIG_OK"
ls -la /home/xubuntu/.ssh/ 2>/dev/null
echo
echo "== 4. Mạng"
hostname -I
ip -br addr
ip route | head -3
command -v tailscale >/dev/null && tailscale status 2>/dev/null | head -5
echo
echo "== 5. Chỗ trống"
df -h / /dev/shm | tail -2
