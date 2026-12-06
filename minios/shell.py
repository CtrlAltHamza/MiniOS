import shlex
from pathlib import Path
from .pcb import ProcessTable
from .scheduler import simulate, show
from .banker import Banker
from .memory import Memory
from .sync_lab import race, bounded_buffer, philosophers
from .bench import benchmark
from .probe import probe

HELP = '''help
load <file>
ps
spawn <name> <arrival> <burst> <priority>
kill <pid>
reset
exit
sched <fcfs|sjf|srtf|rr|priority> [quantum]
sync <race|bounded-buffer|philosophers> [threads] [seconds]
bankers <file>
request <pid> <r1 r2 ...>
mem init <KB>
malloc <pid> <KB> <first|best|worst>
free <pid>
mem
pagesize <bytes>
pagetable <pid> <f0 f1 ...>
translate <pid> <logical>
probe
bench'''


def require(args, minimum, maximum=None):
    maximum = minimum if maximum is None else maximum
    if not minimum <= len(args) <= maximum:
        raise ValueError('wrong number of arguments; type help')


def pid(text):
    return int(text[1:] if text.upper().startswith('P') else text)


def workload_path(text):
    path = Path(text)
    if not path.exists() and not path.is_absolute():
        alternate = Path('workloads') / path
        if alternate.exists():
            return alternate
    return path


class Shell:
    def __init__(self, seed=0):
        self.seed = seed
        self.reset()

    def reset(self):
        self.processes = ProcessTable()
        self.banker = Banker()
        self.memory = Memory()

    def execute(self, line):
        # Lecture 4: command interpretation and robust error handling in the REPL.
        try:
            tokens = shlex.split(line)
            if not tokens:
                return True
            command, *args = tokens
            if command == 'exit':
                require(args, 0)
                return False
            self.dispatch(command, args)
        except KeyboardInterrupt:
            print('ERR INTERRUPTED: command interrupted')
        except (ValueError, OSError, IndexError, RuntimeError, TypeError) as error:
            print(f'ERR COMMAND: {error}')
        except Exception as error:
            print(f'ERR INTERNAL: {error}')
        return True

    def dispatch(self, command, a):
        # Lecture 4: route each shell command to its corresponding OS subsystem.
        if command == 'help':
            require(a, 0)
            print(HELP)
        elif command == 'load':
            require(a, 1)
            self.processes.load(workload_path(a[0]))
            print(f'LOADED {len(self.processes.items)} processes')
        elif command == 'ps':
            require(a, 0)
            self.processes.show()
        elif command == 'spawn':
            require(a, 4)
            p = self.processes.spawn(a[0], *map(int, a[1:]))
            print(f'SPAWNED P{p.pid}')
        elif command == 'kill':
            require(a, 1)
            self.processes.kill(pid(a[0]))
            print(f'KILLED P{pid(a[0])}')
        elif command == 'reset':
            require(a, 0)
            self.reset()
            print('RESET')
        elif command == 'sched':
            require(a, 1, 2)
            if len(a) == 2 and a[0] != 'rr':
                raise ValueError('quantum is only for rr')
            result = simulate(self.processes.workload(), a[0], int(a[1]) if len(a) == 2 else 4)
            for p in result['processes']:
                self.processes.items[p.pid] = p
            show(result)
        elif command == 'sync':
            self.sync(a)
        elif command == 'bankers':
            require(a, 1)
            self.banker.load(workload_path(a[0]))
            self.banker.show()
        elif command == 'request':
            require(a, 2, 10000)
            print(self.banker.request(pid(a[0]), list(map(int, a[1:]))))
        elif command in ('mem', 'malloc', 'free', 'pagesize', 'pagetable', 'translate'):
            self.memory_command(command, a)
        elif command == 'probe':
            require(a, 0)
            probe()
        elif command == 'bench':
            require(a, 0)
            benchmark(self.seed)
        else:
            print(f'ERR UNKNOWN: unknown command {command}')

    def sync(self, a):
        require(a, 1, 3)
        problem = a[0]
        if problem == 'race':
            require(a, 1)
            race()
        elif problem in ('bounded-buffer', 'philosophers'):
            threads = int(a[1]) if len(a) > 1 else (5 if problem == 'philosophers' else 2)
            seconds = float(a[2]) if len(a) > 2 else 1
            if not 2 <= threads <= 64 or not 0 < seconds <= 300:
                raise ValueError('threads must be 2–64 and seconds 0–300 (positive)')
            function = bounded_buffer if problem == 'bounded-buffer' else philosophers
            function(threads, seconds)
        else:
            raise ValueError('unknown synchronization problem')

    def memory_command(self, command, a):
        # Lectures 12–13: expose contiguous memory and paging operations to the shell.
        if command == 'mem':
            if not a:
                self.memory.show()
            else:
                require(a, 2)
                if a[0] != 'init':
                    raise ValueError('use mem init <KB>')
                self.memory.init(int(a[1]))
                print('MEMORY INITIALIZED')
        elif command == 'malloc':
            require(a, 3)
            start = self.memory.malloc(pid(a[0]), int(a[1]), a[2])
            print(f'ALLOCATED AT {start} KB')
        elif command == 'free':
            require(a, 1)
            self.memory.free(pid(a[0]))
            print('FREED')
        elif command == 'pagesize':
            require(a, 1)
            self.memory.pagesize(int(a[0]))
            print('PAGE SIZE SET')
        elif command == 'pagetable':
            require(a, 2, 10000)
            self.memory.pagetable(pid(a[0]), list(map(int, a[1:])))
            print('PAGE TABLE SET')
        elif command == 'translate':
            require(a, 2)
            print(self.memory.translate(pid(a[0]), int(a[1])))

    def run(self, script=None):
        # Lecture 4: read, evaluate, print, loop interactively or from a script.
        if script:
            with open(script, encoding='utf-8') as file:
                for line in file:
                    if not line.strip() or line.lstrip().startswith('#'):
                        continue
                    print('minios> ' + line.strip())
                    if not self.execute(line):
                        break
            return
        while True:
            try:
                line = input('minios> ')
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not self.execute(line):
                break
