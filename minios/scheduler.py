from collections import deque
from .pcb import PCB

ALGORITHMS = ('fcfs', 'sjf', 'srtf', 'rr', 'priority')


def order(p):
    return p.arrival, p.pid


def select(ready, algo):
    if algo == 'rr':
        return ready.popleft()
    if algo == 'sjf':
        key = lambda p: (p.burst, *order(p))
    elif algo == 'srtf':
        key = lambda p: (p.remaining, *order(p))
    elif algo == 'priority':
        key = lambda p: (p.priority, *order(p))
    else:
        key = order
    p = min(ready, key=key)
    ready.remove(p)
    return p


def add_tick(gantt, pid, tick):
    if gantt and gantt[-1][0] == pid:
        gantt[-1][2] = tick + 1
    else:
        gantt.append([pid, tick, tick + 1])


def simulate(workload, algo, quantum=4):
    # Lecture 7: tick-driven CPU scheduling, ready queue and preemption.
    if algo not in ALGORITHMS or quantum <= 0:
        raise ValueError('invalid algorithm or quantum')
    processes = [PCB(p.pid, p.name, p.arrival, p.burst, p.priority) for p in workload]
    if not processes:
        raise ValueError('no processes to schedule')
    pending = deque(sorted(processes, key=order))
    ready = deque()
    gantt = []
    running = None
    tick = used = busy = switches = 0
    last_pid = None
    while pending or ready or running:
        while pending and pending[0].arrival <= tick:
            p = pending.popleft()
            p.state = 'READY'
            ready.append(p)
        if running and (algo == 'srtf' or (algo == 'rr' and used == quantum)):
            running.state = 'READY'
            ready.append(running)
            running = None
        if running is None and ready:
            running = select(ready, algo)
            running.state = 'RUNNING'
            used = 0
        if running is None:
            add_tick(gantt, None, tick)
            last_pid = None
        else:
            if last_pid is not None and last_pid != running.pid:
                switches += 1
            last_pid = running.pid
            if running.first_run is None:
                running.first_run = tick
            add_tick(gantt, running.pid, tick)
            running.remaining -= 1
            used += 1
            busy += 1
            if running.remaining == 0:
                running.finish = tick + 1
                running.state = 'TERMINATED'
                running = None
        tick += 1
    return summarize(processes, gantt, busy, tick, switches)


def summarize(processes, gantt, busy, elapsed, switches):
    # Lecture 7: completion, turnaround, waiting and response-time metrics.
    rows = []
    for p in sorted(processes, key=lambda p: p.pid):
        tat = p.finish - p.arrival
        rows.append((p.pid, p.finish, tat, tat - p.burst, p.first_run - p.arrival))
    n = len(rows)
    return {'processes': processes, 'gantt': gantt, 'rows': rows,
            'avg_wt': sum(r[3] for r in rows) / n,
            'avg_tat': sum(r[2] for r in rows) / n,
            'avg_rt': sum(r[4] for r in rows) / n,
            'cpu_util': busy / elapsed * 100,
            'throughput': n / elapsed, 'switches': switches}


def show(result):
    segments = [f'[{a}-IDLE-{b}]' if pid is None else f'[{a}-P{pid}-{b}]'
                for pid, a, b in result['gantt']]
    print('GANTT: ' + ' '.join(segments))
    print('PID  CT   TAT  WT   RT')
    for pid, ct, tat, wt, rt in result['rows']:
        print(f'{"P" + str(pid):<5}{ct:<5}{tat:<5}{wt:<5}{rt}')
    print(f"AVG_WT={result['avg_wt']:.2f} AVG_TAT={result['avg_tat']:.2f} "
          f"AVG_RT={result['avg_rt']:.2f} CPU_UTIL={result['cpu_util']:.2f}% "
          f"THROUGHPUT={result['throughput']:.2f} SWITCHES={result['switches']}")
