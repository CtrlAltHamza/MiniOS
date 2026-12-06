import csv
import random
from pathlib import Path
from .pcb import PCB
from .scheduler import simulate

FIELDS = ['workload', 'seed', 'algo', 'quantum', 'avg_wt', 'avg_tat', 'avg_rt',
          'cpu_util', 'throughput', 'switches']
WORKLOADS = ('cpu-heavy', 'interactive', 'mixed')
CONFIGS = [('fcfs', 0), ('sjf', 0), ('srtf', 0), ('priority', 0)] + [('rr', q) for q in (1, 2, 4, 8, 16)]


def generate(kind, seed):
    # Lecture 7: seeded workloads with different CPU-burst distributions.
    rng = random.Random(seed)
    if kind not in WORKLOADS:
        raise ValueError('unknown workload type')
    long_jobs = set(rng.sample(range(50), 10)) if kind == 'mixed' else set()
    processes = []
    for i in range(50):
        long = kind == 'cpu-heavy' or i in long_jobs
        burst = rng.randint(20, 50) if long else rng.randint(1, 8)
        arrival = rng.randint(0, 100)
        priority = rng.randint(1, 5)
        processes.append(PCB(i+1, f'P{i+1}', arrival, burst, priority))
    return processes


def benchmark(seed=0, count=10, path='results/bench.csv'):
    # Lecture 7 / CLO3: compare policies using identical workloads across algorithms.
    if count < 10:
        raise ValueError('at least 10 seeds required')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in WORKLOADS:
        for s in range(seed, seed+count):
            processes = generate(kind, s)
            for algo, q in CONFIGS:
                result = simulate(processes, algo, q or 4)
                row = dict(workload=kind, seed=s, algo=algo, quantum=q)
                row.update({key: result[key] for key in FIELDS[4:]})
                rows.append(row)
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f'BENCH: {len(rows)} runs saved to {path}')
    return rows
