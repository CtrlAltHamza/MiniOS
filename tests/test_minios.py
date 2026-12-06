import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from minios.pcb import PCB, ProcessTable
from minios.scheduler import simulate
from minios.banker import Banker
from minios.memory import Memory
from minios.sync_lab import race, bounded_buffer, philosophers
from minios.bench import generate, benchmark
from minios.shell import Shell

ROOT = Path(__file__).resolve().parents[1]


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.table = ProcessTable()
        self.table.load(ROOT/'workloads/sample.csv')

    def check(self, algo, expected, quantum=4):
        result = simulate(self.table.workload(), algo, quantum)
        self.assertEqual(tuple(result[k] for k in ('avg_wt','avg_tat','avg_rt','switches')), expected)

    def test_fcfs(self): self.check('fcfs', (5.75,11.25,5.75,3))
    def test_sjf(self): self.check('sjf', (5.25,10.75,5.25,3))
    def test_srtf(self): self.check('srtf', (5,10.5,4.25,4))
    def test_rr(self): self.check('rr', (9.25,14.75,4,6))
    def test_priority(self): self.check('priority', (5.25,10.75,5.25,3))

    def test_idle(self):
        r = simulate([PCB(1,'A',3,2,1)], 'fcfs')
        self.assertEqual(r['gantt'], [[None,0,3],[1,3,5]])
        self.assertEqual(r['cpu_util'],40)

    def test_tie(self):
        r = simulate([PCB(2,'B',0,2,1),PCB(1,'A',0,2,1)], 'sjf')
        self.assertEqual(r['gantt'][0][0],1)

    def test_rr_arrival_before_requeue(self):
        r = simulate([PCB(1,'A',0,4,1),PCB(2,'B',2,1,1)], 'rr',2)
        self.assertEqual(r['gantt'],[[1,0,2],[2,2,3],[1,3,5]])

    def test_bad_quantum(self):
        with self.assertRaises(ValueError): simulate(self.table.workload(),'rr',0)

    def test_repeated_runs(self):
        a = simulate(self.table.workload(),'fcfs')
        b = simulate(a['processes'],'fcfs')
        self.assertEqual(a['rows'],b['rows'])


class ProcessTests(unittest.TestCase):
    def test_spawn_kill(self):
        t = ProcessTable()
        self.assertEqual(t.spawn('A',0,5,2).pid,1)
        t.kill(1)
        self.assertEqual(t.workload(),[])

    def test_bad_burst(self):
        with self.assertRaises(ValueError): PCB(1,'A',0,0,1)

    def test_bad_load_preserves_table(self):
        t = ProcessTable()
        t.spawn('A',0,1,1)
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'bad.csv'
            p.write_text('pid,name,arrival,burst,priority\n1,A,0,0,1\n')
            with self.assertRaises(ValueError): t.load(p)
        self.assertEqual(len(t.items),1)


class BankerTests(unittest.TestCase):
    def setUp(self):
        self.b = Banker()
        self.b.load(ROOT/'workloads/bankers.txt')

    def test_need(self): self.assertEqual(self.b.need[0],[7,4,3])

    def test_safe(self):
        work = self.b.available.copy()
        for pid in self.b.safety():
            self.assertTrue(all(n<=w for n,w in zip(self.b.need[pid-1],work)))
            work = [a+b for a,b in zip(work,self.b.allocation[pid-1])]

    def test_grant(self): self.assertEqual(self.b.request(2,[1,0,2]),'GRANTED')
    def test_exceeds(self): self.assertEqual(self.b.request(2,[2,0,0]),'DENIED (exceeds need)')
    def test_insufficient(self): self.assertEqual(self.b.request(1,[4,0,0]),'DENIED (insufficient available)')

    def test_unsafe_rollback(self):
        before = self.b.available.copy(), [r.copy() for r in self.b.allocation]
        self.assertEqual(self.b.request(5,[3,3,0]),'DENIED (unsafe state)')
        self.assertEqual((self.b.available,self.b.allocation),before)

    def test_unsafe(self):
        self.b.available=[0,0,0]
        self.assertIsNone(self.b.safety())


class MemoryTests(unittest.TestCase):
    def setUp(self): self.m = Memory()

    def test_merge(self):
        self.m.init(1000)
        self.m.malloc(1,100,'first')
        self.m.malloc(2,200,'first')
        self.m.free(1)
        self.m.free(2)
        self.assertEqual(self.m.blocks,[[0,1000,None]])

    def test_fits(self):
        for policy,expected in [('first',0),('best',300),('worst',550)]:
            self.m.blocks=[[0,200,None],[200,100,1],[300,150,None],[450,100,2],[550,450,None]]
            self.assertEqual(self.m.malloc(3,100,policy),expected)

    def test_fragmentation(self):
        self.m.blocks=[[0,100,None],[100,200,1],[300,300,None]]
        self.assertEqual(self.m.fragmentation(),(400,300))

    def test_translate(self):
        self.m.pagesize(4096)
        self.m.pagetable(1,[5,2,7,1])
        self.assertEqual(self.m.translate(1,9000),'PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480')
        self.assertEqual(self.m.translate(1,16400),'INVALID: page beyond page table')


class SyncTests(unittest.TestCase):
    def test_race(self):
        with contextlib.redirect_stdout(io.StringIO()): a,b = race(3000)
        self.assertLess(a,6000)
        self.assertEqual(b,6000)

    def test_buffer(self):
        with contextlib.redirect_stdout(io.StringIO()): p,c,n = bounded_buffer(4,.1)
        self.assertEqual(p-c,n)
        self.assertTrue(0<=n<=5)

    def test_philosophers(self):
        with contextlib.redirect_stdout(io.StringIO()): meals = philosophers(5,.05)
        self.assertTrue(all(m>=1 for m in meals))


class IntegrationTests(unittest.TestCase):
    def test_errors(self):
        s = Shell()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            for command in ['bad','spawn X','sched rr 0','load missing.csv','"bad','sync philosophers 5 nan']:
                self.assertTrue(s.execute(command))
        self.assertEqual(output.getvalue().count('ERR '),6)

    def test_seed(self):
        self.assertEqual(generate('mixed',1),generate('mixed',1))
        self.assertEqual(sum(p.burst>=20 for p in generate('mixed',1)),10)

    def test_bench(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            rows = benchmark(0,10,Path(folder)/'bench.csv')
        self.assertEqual(len(rows),270)


if __name__ == '__main__':
    unittest.main()
