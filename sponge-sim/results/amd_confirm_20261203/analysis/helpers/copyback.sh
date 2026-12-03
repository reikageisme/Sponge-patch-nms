#!/usr/bin/env bash
# Copy the confirmation session back from the AMD (no scp: the live sshd has no sftp subsystem), verify SHA-256 on both sides.
set -euo pipefail
S="C:/Users/ptuan/AppData/Local/Temp/claude/011fdcb0d52e1819/6126b95c-6b6e-48fb-8b76-888341797a16/scratchpad"
KH="$S/known_hosts_amd"
SSH=(ssh -i "$HOME/.ssh/codex_xubuntu_0fec8029" -o BatchMode=yes -o ConnectTimeout=15 -o UserKnownHostsFile="$KH" xubuntu@192.168.1.154)
DEST="C:/Data/Sponge-patch-nms-main/sponge-sim/results/amd_confirm_20261203"
test ! -e "$DEST"
# 1. on the machine: checksum list of every file, then one tar (sizes and hashes printed)
"${SSH[@]}" 'set -e; cd ~/ws/repo/runs/amd-confirm
  cp ../../confirm_smoke.out ../../confirm_smoke.exit ../../confirm_full.out ../../confirm_full.exit .
  cp ../../sponge-sim/prereg/DEVIATIONS_AMD_CONFIRM_20261203.md .
  find full-01 smoke confirm_*.out confirm_*.exit DEVIATIONS_AMD_CONFIRM_20261203.md -type f -print0 | sort -z | xargs -0 sha256sum > results.sha256
  wc -l < results.sha256; tar -cf /tmp/amd_confirm.tar results.sha256 full-01 smoke confirm_smoke.out confirm_smoke.exit confirm_full.out confirm_full.exit DEVIATIONS_AMD_CONFIRM_20261203.md
  sha256sum /tmp/amd_confirm.tar; du -m /tmp/amd_confirm.tar'
remote=$("${SSH[@]}" 'sha256sum /tmp/amd_confirm.tar' | cut -d' ' -f1)
# 2. transfer and compare the tar hash
"${SSH[@]}" 'cat /tmp/amd_confirm.tar' > "$S/amd_confirm.tar"
local_h=$(sha256sum "$S/amd_confirm.tar" | cut -d' ' -f1)
echo "tar remote $remote local $local_h"; test "$remote" = "$local_h"
# 3. extract into a new results folder and check every file against the list written on the machine
mkdir -p "$DEST"; tar -xf "$S/amd_confirm.tar" -C "$DEST"
(cd "$DEST" && sha256sum -c --quiet results.sha256 && echo "ALL_FILES_OK $(wc -l < results.sha256)")
