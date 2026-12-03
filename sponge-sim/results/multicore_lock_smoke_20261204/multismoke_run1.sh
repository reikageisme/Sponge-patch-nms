set -u
snap() { for f in /sys/devices/system/cpu/online /sys/devices/system/cpu/cpufreq/boost /sys/devices/system/cpu/cpu*/online /sys/devices/system/cpu/cpufreq/policy*/{scaling_governor,scaling_min_freq,scaling_max_freq,energy_performance_preference,boost}; do [ -e "$f" ] && echo "$f $(cat $f)"; done; }
echo "sha $(sha256sum /tmp/lock_env_multi.py | cut -c1-64)"; date -u; uname -r
test -e /run/sponge-cpu-lock/original.json && echo "SINGLE LOCK STILL ACTIVE" && exit 3
snap > /tmp/pre.txt
for set in 2,3 2,3,4,5 1,2,3,4,5; do
  echo "=== $set lock"; sudo -n python3 /tmp/lock_env_multi.py lock $set 3600000 --seconds 20; echo "rc $?"
  echo "online now: $(cat /sys/devices/system/cpu/online)"
  echo "=== $set verify"; sudo -n python3 /tmp/lock_env_multi.py verify $set --seconds 10; echo "rc $?"
  echo "=== $set unlock"; sudo -n python3 /tmp/lock_env_multi.py unlock $set; echo "rc $?"
  snap > /tmp/post.txt; if diff /tmp/pre.txt /tmp/post.txt; then echo "RESTORED_IDENTICAL $set"; else echo "DIFF_AFTER $set"; fi
done
date -u
