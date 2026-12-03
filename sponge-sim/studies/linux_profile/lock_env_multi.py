"""Set and restore the CPUFreq policies of SEVERAL physical cores and take their SMT siblings offline (Linux).

Derived on 03/12/2026 from lock_env.py (same folder, git blob of commit 103fec8; that file is unchanged) for the
multi-thread draft DRAFT_PREREG_AMD_MULTICORE_20261203.md. Differences: a CPU list instead of one CPU, boost is
always switched off system-wide, the saved state lives in /run/sponge-cpu-lock-multi, and verify loads every listed
CPU at once. NOT yet run on the AMD machine: the first use must be a smoke test (lock, verify, unlock, then compare
every policy with the values printed by `snapshot`).

Usage (root): lock_env_multi.py lock 2,3,4,5 3600000 [--seconds 35] | verify 2,3,4,5 [--seconds 10] | unlock 2,3,4,5
"""

import argparse
import fcntl
import json
import os
import signal
import subprocess
import time
from pathlib import Path


CPU_ROOT = Path('/sys/devices/system/cpu')
STATE_DIR = Path('/run/sponge-cpu-lock-multi')
BOOST = (CPU_ROOT / 'cpufreq/boost', '0')
NO_TURBO = (CPU_ROOT / 'intel_pstate/no_turbo', '1')


def read(path):
    return path.read_text().strip()


def set_value(path, value):
    if read(path) != value:
        path.write_text(value + '\n')
    deadline = time.monotonic() + 3  # CPUFreq applies constraint updates from a workqueue.
    while (actual := read(path)) != value:
        if time.monotonic() >= deadline:
            raise RuntimeError(f'{path}: requested {value}, read back {actual}')
        time.sleep(0.05)


def cpu_list(text):
    cpus = set()
    for part in text.replace(',', ' ').split():
        start, dash, end = part.partition('-')
        if not start.isascii() or not start.isdecimal() or (dash and not (end.isascii() and end.isdecimal())):
            raise ValueError(f'invalid CPU list: {text!r}')
        lo, hi = int(start), int(end or start)
        if lo > hi:
            raise ValueError(f'invalid CPU list: {text!r}')
        cpus.update(range(lo, hi + 1))
    return cpus


def set_limits(policy, low, high):
    minimum, maximum = policy / 'scaling_min_freq', policy / 'scaling_max_freq'
    if int(low) > int(read(maximum)):
        set_value(maximum, high)
        set_value(minimum, low)
    else:
        set_value(minimum, low)
        set_value(maximum, high)
    if (read(minimum), read(maximum)) != (low, high):
        raise RuntimeError('CPUFreq limits changed after setting the policy')


def snapshot_policy(policy):
    epp, boost = policy / 'energy_performance_preference', policy / 'boost'
    return dict(policy=str(policy), governor=read(policy / 'scaling_governor'),
                low=read(policy / 'scaling_min_freq'), high=read(policy / 'scaling_max_freq'),
                epp=read(epp) if epp.is_file() else None,
                boost=read(boost) if boost.is_file() else None)


def snapshot(cpus):
    online_now = cpu_list(read(CPU_ROOT / 'online'))
    targets, offline = [], {}
    for cpu in sorted(cpus):
        target = CPU_ROOT / f'cpu{cpu}'
        siblings = cpu_list(read(target / 'topology/thread_siblings_list'))
        if cpu == 0 or cpu not in siblings or 0 in siblings:
            raise RuntimeError(f'CPU {cpu}: choose non-boot physical cores with readable SMT topology')
        if cpu not in online_now:
            raise RuntimeError(f'CPU {cpu} is offline')
        if siblings & (set(cpus) - {cpu}):
            raise RuntimeError(f'CPU {cpu} shares a physical core with another listed CPU')
        policy = (target / 'cpufreq').resolve(strict=True)
        if not cpu_list(read(policy / 'related_cpus')) <= siblings:
            raise RuntimeError(f'{policy.name} also controls CPUs outside the core of CPU {cpu}')
        if 'performance' not in read(policy / 'scaling_available_governors').split():
            raise RuntimeError('performance governor is unavailable')
        targets.append(dict(cpu=cpu, policy=str(policy)))
        for s in sorted(siblings - {cpu}):
            path = CPU_ROOT / f'cpu{s}/online'
            offline[str(path)] = read(path)
    if any(value not in ('0', '1') for value in offline.values()):
        raise RuntimeError('unrecognized SMT online state')
    for boost_path, boost_off in (BOOST, NO_TURBO):
        if boost_path.is_file():
            boost_before = read(boost_path)
            if boost_before not in ('0', '1'):
                raise RuntimeError(f'unrecognized boost value in {boost_path}')
            break
    else:
        raise RuntimeError('no supported system-wide boost or turbo control found')
    policies = sorted((CPU_ROOT / 'cpufreq').glob('policy*'))  # system-wide boost: keep every policy for restore
    return dict(cpus=sorted(cpus), targets=targets, boost_path=str(boost_path), boost_before=boost_before,
                boost_off=boost_off, online=offline, policies=[snapshot_policy(p) for p in policies])


def restore(state):
    set_value(Path(state['boost_path']), state['boost_before'])
    for path, value in state['online'].items():
        set_value(Path(path), value)
    for original in state['policies']:
        policy = Path(original['policy'])
        if not policy.exists():
            continue
        if original['boost'] is not None:
            set_value(policy / 'boost', original['boost'])
        set_value(policy / 'scaling_governor', original['governor'])
        set_limits(policy, original['low'], original['high'])
        if original['epp'] is not None:
            set_value(policy / 'energy_performance_preference', original['epp'])


def lock(state, frequency):
    set_value(Path(state['boost_path']), state['boost_off'])
    for path in state['online']:
        set_value(Path(path), '0')
    for t in state['targets']:
        policy = Path(t['policy'])
        minimum, maximum = int(read(policy / 'cpuinfo_min_freq')), int(read(policy / 'cpuinfo_max_freq'))
        if not minimum <= frequency <= maximum:
            raise RuntimeError(f'{frequency} kHz is outside the non-boost range {minimum}-{maximum} kHz of CPU {t["cpu"]}')
        if cpu_list(read(policy / 'affected_cpus')) != {t['cpu']}:
            raise RuntimeError(f'the policy of CPU {t["cpu"]} still affects other CPUs')
        set_value(policy / 'scaling_governor', 'performance')
        set_limits(policy, str(frequency), str(frequency))


def check_config(state, frequency):
    if read(Path(state['boost_path'])) != state['boost_off'] or any(read(Path(p)) != '0' for p in state['online']):
        raise RuntimeError('boost or SMT state changed')
    for t in state['targets']:
        policy = Path(t['policy'])
        if (read(policy / 'scaling_governor'), read(policy / 'scaling_min_freq'),
                read(policy / 'scaling_max_freq')) != ('performance', str(frequency), str(frequency)):
            raise RuntimeError(f'CPUFreq governor or limits of CPU {t["cpu"]} changed')
        if cpu_list(read(policy / 'affected_cpus')) != {t['cpu']}:
            raise RuntimeError(f'affected CPUs of CPU {t["cpu"]} changed')


def verify(state, seconds):
    cpus = [str(c) for c in state['cpus']]
    frequency = state['frequency_khz']
    check_config(state, frequency)
    monitor = ['turbostat', '--quiet', '--cpu', ','.join(cpus), '--show', 'CPU,Busy%,Bzy_MHz',
               '--interval', '1', '--num_iterations', str(seconds)]
    loads = [subprocess.Popen(['taskset', '-c', c, 'sha256sum', '/dev/zero'], stdout=subprocess.DEVNULL) for c in cpus]
    try:
        report = subprocess.run(monitor, timeout=seconds + 10, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    finally:
        for p in loads:
            p.terminate()
        for p in loads:
            p.wait()
    if report.returncode:
        raise RuntimeError(f'turbostat failed: {report.stdout.strip()}')
    samples = {c: [] for c in cpus}
    for line in report.stdout.splitlines():
        row = line.split()
        if len(row) == 3 and row[0] in samples:
            samples[row[0]].append(tuple(map(float, row[1:])))
    bad = {c: s for c, s in samples.items() if len(s) != seconds or any(busy < 95 for busy, _ in s)}
    if bad:
        raise RuntimeError(f'expected {seconds} turbostat samples per CPU at >=95% busy; got {bad}')
    check_config(state, frequency)
    target_mhz = frequency / 1000
    observed = [mhz for s in samples.values() for _, mhz in s]
    result = dict(cpus=state['cpus'], target_khz=frequency, samples_per_cpu=seconds,
                  min_busy_pct=min(b for s in samples.values() for b, _ in s),
                  min_bzy_mhz=min(observed), max_bzy_mhz=max(observed), tolerance_pct=1,
                  per_cpu={c: dict(min_bzy_mhz=min(m for _, m in s), max_bzy_mhz=max(m for _, m in s)) for c, s in samples.items()})
    print(json.dumps(result), flush=True)
    if any(not (0.99 * target_mhz <= mhz <= 1.01 * target_mhz) for mhz in observed):
        raise RuntimeError('effective frequency exceeds the ±1% tolerance')


def interrupted(signum, _frame):
    raise InterruptedError(f'received signal {signum}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='mode', required=True)
    for mode in ('lock', 'verify', 'unlock'):
        command = commands.add_parser(mode)
        command.add_argument('cpus', help='comma-separated CPU list, e.g. 2,3,4,5')
        if mode == 'lock':
            command.add_argument('frequency_khz', type=int)
        if mode != 'unlock':
            command.add_argument('--seconds', type=int, choices=range(3, 121), default=20, metavar='3..120')
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('run as root')
    cpus = sorted(cpu_list(args.cpus))
    if not cpus or (args.mode == 'lock' and args.frequency_khz <= 0):
        parser.error('give at least one CPU and a positive frequency')

    for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, interrupted)
    STATE_DIR.mkdir(mode=0o700, exist_ok=True)
    saved = STATE_DIR / 'original.json'
    with (STATE_DIR / 'lock').open('a') as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        if args.mode != 'lock':
            state = json.loads(read(saved))
            if state['cpus'] != cpus:
                parser.error(f"the saved lock belongs to CPUs {state['cpus']}")
            if args.mode == 'verify':
                verify(state, args.seconds)
                return
            restore(state)
            saved.unlink()
            print(f'CPUs {cpus}: original settings restored')
            return
        if saved.exists() or (Path('/run/sponge-cpu-lock') / 'original.json').exists():
            parser.error('an active lock (single- or multi-core) or incomplete rollback already exists')
        state = snapshot(cpus)
        state['frequency_khz'] = args.frequency_khz
        pending = saved.with_suffix('.tmp')
        pending.write_text(json.dumps(state) + '\n')
        pending.replace(saved)
        try:
            lock(state, args.frequency_khz)
            verify(state, args.seconds)
        except BaseException as lock_error:
            try:
                restore(state)
                saved.unlink()
            except Exception as error:
                raise RuntimeError(f'lock failed: {lock_error}; rollback incomplete: {error}; saved state: {saved}') from error
            raise
        print(f'CPUs {cpus}: effective frequency verified at {args.frequency_khz} kHz (±1%)')
        print(f'Original settings saved in {saved}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        raise SystemExit(f'CPU lock: {error}')
