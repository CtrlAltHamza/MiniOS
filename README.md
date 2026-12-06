# MiniOS Lab

MiniOS is a Python command shell for process management, CPU scheduling, synchronization, Banker's algorithm, memory allocation, paging, a Linux process experiment, and scheduling benchmarks. Run it on Ubuntu 22.04 or 24.04 with Python 3.10 or later.

## Setup and use

From the project directory containing `minios/`:

```bash
python3 -m minios
python3 -m minios --script workloads/demo.txt
python3 -m minios --seed 0 bench
python3 -m minios probe
python3 -m unittest discover -s tests -v
python3 analysis.py
```

The shell displays `minios>`. Type `exit` to leave it. The probe needs `taskset` and `pstree`, commonly provided by Ubuntu's `util-linux` and `psmisc` packages. Plot generation requires pandas and matplotlib. The core simulator uses only the Python standard library. The probe requires CPU 0 in the calling process's affinity and a starting nice value of zero.

## Shell commands

| Command | Effect |
|---|---|
| `help` | Show commands |
| `load <file>` | Load a CSV workload with header `pid,name,arrival,burst,priority` |
| `ps` | List all process control blocks |
| `spawn <name> <arrival> <burst> <priority>` | Create a process |
| `kill <pid>` | Mark an active process terminated |
| `reset` | Clear processes, Banker state, and memory state |
| `exit` | Leave the shell |
| `sched fcfs` | First come, first served |
| `sched sjf` | Nonpreemptive shortest job first |
| `sched srtf` | Shortest remaining time first |
| `sched rr [quantum]` | Round Robin, default quantum 4 |
| `sched priority` | Nonpreemptive priority, lower number first |
| `sync race` | Show unlocked lost updates and locked counter |
| `sync bounded-buffer [threads] [seconds]` | Run producer and consumer threads with a five-item buffer |
| `sync philosophers [threads] [seconds]` | Run deadlock-free dining philosophers |
| `bankers <file>` | Load resource matrices and print Need and a safety result |
| `request <pid> <r1 r2 ...>` | Request resources for a loaded Banker process |
| `mem init <KB>` | Initialize contiguous memory |
| `malloc <pid> <KB> <first|best|worst>` | Allocate memory |
| `free <pid>` | Release a block |
| `mem` | Show map, free total, and largest hole |
| `pagesize <bytes>` | Set paging size |
| `pagetable <pid> <f0 f1 ...>` | Define virtual page to physical frame mappings |
| `translate <pid> <logical>` | Translate an address |
| `probe` | Run the Linux child-process experiment |
| `bench` | Write scheduling benchmark CSV |

The script option runs one command per line. Empty lines and lines beginning with `#` are ignored. Filenames may be explicit paths or names found in `workloads/`.

## Results

`results/bench.csv` contains three seeded 50-process workload families across ten seeds and nine policy configurations per seed. `analysis.py` reads it and creates `results/plots/waiting.png`, `rr_quantum.png`, and `response.png`. The waiting and response plots show 95% Student t intervals over ten seeds. `results/probe.csv` holds five repetitions of six real Linux child processes. `results/system.txt` records system command output for each repetition. The included artifacts were produced before this README was added.

## Known limitations

- Scheduling uses one CPU burst per process. It has no blocking or recurrent I/O. The PCB includes the state name `WAITING` conceptually, but no command or scheduler transition enters it.
- Context switches have zero simulated time cost. CPU utilization and throughput therefore do not include switching overhead.
- Gantt idle formatting and the summary line differ from the exact layout in the lab manual. See the separate audit for examples.
- The optional Stretch commands, including process tree, MLFQ, readers-writers, deadlock detection, TLB and page replacement, are absent.
- `probe` is tied to core 0 and will reject environments where that core is unavailable. Linux process results depend on host load and kernel scheduling.
- The repository history, secret workload, change requests and signed contribution statement must be supplied from the actual course records. Their absence cannot be repaired from the program output.
