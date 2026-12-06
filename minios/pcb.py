import csv
from dataclasses import dataclass, field


@dataclass
class PCB:
    pid: int
    name: str
    arrival: int
    burst: int
    priority: int
    state: str = 'NEW'
    remaining: int = field(init=False)
    first_run: int | None = None
    finish: int | None = None

    def __post_init__(self):
        if self.pid <= 0 or not self.name.strip():
            raise ValueError('PID must be positive and name must not be empty')
        if self.arrival < 0 or self.burst <= 0 or self.priority < 0:
            raise ValueError('arrival/priority must be nonnegative and burst positive')
        self.remaining = self.burst


class ProcessTable:
    def __init__(self):
        self.items = {}
        self.killed = set()

    def spawn(self, name, arrival, burst, priority):
        pid = max(self.items, default=0) + 1
        process = PCB(pid, name, arrival, burst, priority)
        self.items[pid] = process
        return process

    def load(self, path):
        # Lecture 4: create PCBs from a workload, replacing the table only after validation.
        loaded = {}
        with open(path, newline='', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != ['pid', 'name', 'arrival', 'burst', 'priority']:
                raise ValueError('expected CSV header pid,name,arrival,burst,priority')
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError('invalid CSV row')
                p = PCB(int(row['pid']), row['name'], int(row['arrival']),
                        int(row['burst']), int(row['priority']))
                if p.pid in loaded:
                    raise ValueError('duplicate PID')
                loaded[p.pid] = p
        if not loaded:
            raise ValueError('empty workload')
        self.items = loaded
        self.killed.clear()

    def kill(self, pid):
        if pid not in self.items or self.items[pid].state == 'TERMINATED':
            raise ValueError('no active process with that PID')
        self.items[pid].state = 'TERMINATED'
        self.killed.add(pid)

    def workload(self):
        return [p for p in self.items.values() if p.pid not in self.killed]

    def show(self):
        print('PID NAME STATE ARRIVAL BURST REMAINING PRIORITY FIRST_RUN FINISH')
        for p in sorted(self.items.values(), key=lambda p: p.pid):
            print(p.pid, p.name, p.state, p.arrival, p.burst, p.remaining,
                  p.priority, p.first_run, p.finish)
