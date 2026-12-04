#!/usr/bin/env bash
# Copy the multi-core session back from the AMD (no sftp), verify SHA-256 on both sides. Tar written on the persistent overlay, not /tmp.
set -euo pipefail
S="C:/Users/ptuan/AppData/Local/Temp/claude/011fdcb0d52e1819/6126b95c-6b6e-48fb-8b76-888341797a16/scratchpad"
SSH=(ssh -i "$HOME/.ssh/codex_xubuntu_0fec8029" -o BatchMode=yes -o ConnectTimeout=15 -o UserKnownHostsFile="$S/known_hosts_amd" xubuntu@192.168.1.154)
DEST="C:/Data/Sponge-patch-nms-main/sponge-sim/results/amd_multicore_20261204"
test ! -e "$DEST"
"${SSH[@]}" 'set -e; cd ~/ws/repo/runs/amd-multicore
  cp ../../mc_smoke.out ../../mc_full.out .
  cp ../../sponge-sim/prereg/DEVIATIONS_AMD_MULTICORE_20261204.md .
  find full-01 smoke mc_smoke.out mc_full.out DEVIATIONS_AMD_MULTICORE_20261204.md -type f -print0 | sort -z | xargs -0 sha256sum > results.sha256
  wc -l < results.sha256; tar -cf ~/ws/amd_multicore.tar results.sha256 full-01 smoke mc_smoke.out mc_full.out DEVIATIONS_AMD_MULTICORE_20261204.md
  sha256sum ~/ws/amd_multicore.tar; du -m ~/ws/amd_multicore.tar'
remote=$("${SSH[@]}" 'sha256sum ~/ws/amd_multicore.tar' | cut -d' ' -f1)
"${SSH[@]}" 'cat ~/ws/amd_multicore.tar' > "$S/amd_multicore.tar"
local_h=$(sha256sum "$S/amd_multicore.tar" | cut -d' ' -f1)
echo "tar remote $remote local $local_h"; test "$remote" = "$local_h"
mkdir -p "$DEST"; tar --force-local -xf "$S/amd_multicore.tar" -C "$DEST"
(cd "$DEST" && sha256sum -c --quiet results.sha256 && echo "ALL_FILES_OK $(wc -l < results.sha256)")
