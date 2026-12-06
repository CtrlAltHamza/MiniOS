class Banker:
    def __init__(self):
        self.available = []
        self.allocation = []
        self.maximum = []

    @property
    def need(self):
        return [[m - a for m, a in zip(max_row, alloc_row)]
                for max_row, alloc_row in zip(self.maximum, self.allocation)]

    def load(self, path):
        # Lectures 10–11: validate resource vectors and matrices before loading.
        with open(path, encoding='utf-8') as file:
            lines = [line.strip() for line in file if line.strip()]
        if not lines or lines[0].split()[0] != 'available':
            raise ValueError('missing available vector')
        available = list(map(int, lines[0].split()[1:]))
        a, m = lines.index('allocation'), lines.index('max')
        if a != 1 or m <= a + 1:
            raise ValueError('invalid matrix sections')
        def parse(line):
            return list(map(int, line.split() if len(line.split()) > 1 or len(available) == 1 else list(line)))
        allocation = [parse(line) for line in lines[a+1:m]]
        maximum = [parse(line) for line in lines[m+1:]]
        n = len(available)
        if not n or not allocation or len(allocation) != len(maximum):
            raise ValueError('invalid matrix sizes')
        if any(len(row) != n or any(x < 0 for x in row)
               for row in [available] + allocation + maximum):
            raise ValueError('invalid resource vector')
        if any(x > y for ar, mr in zip(allocation, maximum) for x, y in zip(ar, mr)):
            raise ValueError('allocation exceeds maximum')
        self.available, self.allocation, self.maximum = available, allocation, maximum

    def safety(self):
        # Lectures 10–11: find a safe sequence by simulating process completion.
        if not self.available:
            raise ValueError('load a banker file first')
        work = self.available.copy()
        remaining = list(range(len(self.allocation)))
        sequence = []
        need = self.need
        while remaining:
            candidate = next((i for i in remaining
                              if all(n <= w for n, w in zip(need[i], work))), None)
            if candidate is None:
                return None
            remaining.remove(candidate)
            sequence.append(candidate + 1)
            work = [w + a for w, a in zip(work, self.allocation[candidate])]
        return sequence

    def request(self, pid, resources):
        # Lectures 10–11: provisional allocation and rollback if unsafe.
        if not self.available or not 1 <= pid <= len(self.allocation):
            raise ValueError('invalid process or no banker data')
        if len(resources) != len(self.available) or any(x < 0 for x in resources):
            raise ValueError('invalid request vector')
        i = pid - 1
        if any(r > n for r, n in zip(resources, self.need[i])):
            return 'DENIED (exceeds need)'
        if any(r > a for r, a in zip(resources, self.available)):
            return 'DENIED (insufficient available)'
        old_available = self.available.copy()
        old_allocation = self.allocation[i].copy()
        self.available = [a - r for a, r in zip(self.available, resources)]
        self.allocation[i] = [a + r for a, r in zip(self.allocation[i], resources)]
        if self.safety() is None:
            self.available, self.allocation[i] = old_available, old_allocation
            return 'DENIED (unsafe state)'
        return 'GRANTED'

    def show(self):
        print('Need:')
        for i, row in enumerate(self.need, 1):
            print(f'P{i}', *row)
        seq = self.safety()
        print('UNSAFE' if seq is None else 'SAFE: <' + ','.join(f'P{i}' for i in seq) + '>')
