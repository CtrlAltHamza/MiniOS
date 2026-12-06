import csv
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

FIELDS = ['trial', 'pid', 'kind', 'nice', 'voluntary_ctxt_switches',
          'nonvoluntary_ctxt_switches', 'user_cpu_s', 'system_cpu_s', 'wall_s']


def worker(kind, nice):
    os.nice(nice)
    print('READY', flush=True)
    if not sys.stdin.buffer.read(1):
        return
    if kind == 'CPU':
        value = 0
        for i in range(5_000_000):
            value = (value + i*i) % 1000003
    else:
        while sys.stdin.buffer.read(1):
            pass
    print(time.perf_counter(), flush=True)


def feed_io(children):
    # Lecture 4: pipe readers block for I/O and are awakened by the writer.
    try:
        for _ in range(100):
            for p in children:
                try:
                    p.stdin.write(b'x')
                    p.stdin.flush()
                except BrokenPipeError:
                    pass
            time.sleep(0.03)
    finally:
        for p in children:
            p.stdin.close()


def snapshot(pid):
    # Lectures 3, 4 and 7: read kernel process state, context switches and CPU time.
    root = Path(f'/proc/{pid}')
    status = dict(line.split(':', 1) for line in (root/'status').read_text().splitlines() if ':' in line)
    stat = (root/'stat').read_text().rsplit(')', 1)[1].split()
    hz = os.sysconf('SC_CLK_TCK')
    return status['State'].strip().startswith('Z'), {
        'voluntary_ctxt_switches': int(status['voluntary_ctxt_switches']),
        'nonvoluntary_ctxt_switches': int(status['nonvoluntary_ctxt_switches']),
        'user_cpu_s': int(stat[11])/hz, 'system_cpu_s': int(stat[12])/hz,
        'nice': int(stat[16])}


def system_snapshot():
    commands = [['uname', '-r'], ['ps', '-eo', 'pid,ni,pri,stat,comm'], ['pstree', '-p']]
    return '\n'.join('$ ' + ' '.join(cmd) + '\n' + subprocess.check_output(cmd, text=True)
                     for cmd in commands)


def trial(number):
    # Lectures 3, 4 and 7: real child processes, CPU affinity and kernel measurements.
    children = []
    feeder = None
    try:
        for kind in ('CPU', 'IO'):
            for nice in (0, 5, 10):
                start = time.perf_counter()
                p = subprocess.Popen(['taskset', '-c', '0', sys.executable, '-m',
                                      'minios.probe', '--worker', kind, str(nice)],
                                     stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=False)
                children.append((p, kind, nice, start))
        for p, _, _, _ in children:
            if p.stdout.readline().strip() != b'READY':
                raise RuntimeError(f'child {p.pid} failed to start')
        system = system_snapshot()
        baseline = {p.pid: snapshot(p.pid)[1] for p, _, _, _ in children}
        pending = []
        for p, kind, nice, _ in children:
            start = time.perf_counter()
            p.stdin.write(b's')
            p.stdin.flush()
            pending.append((p, kind, nice, start))
        feeder = threading.Thread(target=feed_io, args=([p for p,k,_,_ in children if k == 'IO'],))
        feeder.start()
        rows = []
        while pending:
            for item in pending.copy():
                p, kind, nice, start = item
                zombie, stats = snapshot(p.pid)
                if not zombie:
                    continue
                output = p.stdout.read().decode().strip()
                code = p.wait()
                p.stdout.close()
                if code or not output or stats['nice'] != nice:
                    raise RuntimeError(f'child {p.pid} failed or nice value mismatch')
                for key in ('voluntary_ctxt_switches', 'nonvoluntary_ctxt_switches', 'user_cpu_s', 'system_cpu_s'):
                    stats[key] -= baseline[p.pid][key]
                rows.append(dict(trial=number, pid=p.pid, kind=kind,
                                 wall_s=float(output)-start, **stats))
                pending.remove(item)
            time.sleep(0.005)
        return rows, system
    finally:
        for p, _, _, _ in children:
            if p.poll() is None:
                p.kill()
            p.wait()
            if p.stdout:
                p.stdout.close()
        if feeder is not None:
            feeder.join()
        for p, _, _, _ in children:
            if p.stdin and not p.stdin.closed:
                p.stdin.close()


def probe(repeats=5, directory='results'):
    # CLO3: repeat actual Linux experiments; keep all observations, not invented data.
    if not sys.platform.startswith('linux'):
        raise ValueError('probe requires Linux/Ubuntu')
    if 0 not in os.sched_getaffinity(0):
        raise ValueError('CPU 0 unavailable; use Ubuntu with core 0 accessible')
    if os.nice(0) != 0:
        raise ValueError('run MiniOS with nice value 0 for this experiment')
    if repeats < 1:
        raise ValueError('repeats must be positive')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows, snapshots = [], []
    for n in range(1, repeats+1):
        data, system = trial(n)
        rows.extend(data)
        snapshots.append(f'TRIAL {n}\n{system}')
    with (directory/'probe.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    (directory/'system.txt').write_text('\n\n'.join(snapshots), encoding='utf-8')
    print('TRIAL PID KIND NICE VOL NONVOL USER_S SYS_S WALL_S')
    for r in rows:
        print(r['trial'], r['pid'], r['kind'], r['nice'], r['voluntary_ctxt_switches'],
              r['nonvoluntary_ctxt_switches'], f"{r['user_cpu_s']:.3f}",
              f"{r['system_cpu_s']:.3f}", f"{r['wall_s']:.3f}")
    return rows


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--worker':
        worker(sys.argv[2], int(sys.argv[3]))
    else:
        probe()
