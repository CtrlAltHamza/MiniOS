class Memory:
    def __init__(self):
        self.blocks = []  # Each block contains [start KB, size KB, owner PID or None].
        self.page_size = None
        self.tables = {}

    def init(self, size):
        if size <= 0:
            raise ValueError('memory size must be positive')
        self.blocks = [[0, size, None]]

    def malloc(self, pid, size, policy):
        # Lectures 12–13: contiguous allocation using first, best or worst fit.
        if pid <= 0 or size <= 0 or policy not in ('first', 'best', 'worst'):
            raise ValueError('invalid allocation arguments')
        if any(b[2] == pid for b in self.blocks):
            raise ValueError('PID already owns a block')
        holes = [i for i, b in enumerate(self.blocks) if b[2] is None and b[1] >= size]
        if not holes:
            raise ValueError('no suitable free block')
        if policy == 'first':
            i = holes[0]
        elif policy == 'best':
            i = min(holes, key=lambda j: self.blocks[j][1])
        else:
            i = max(holes, key=lambda j: self.blocks[j][1])
        start, length, _ = self.blocks[i]
        self.blocks[i] = [start, size, pid]
        if length > size:
            self.blocks.insert(i+1, [start+size, length-size, None])
        return start

    def free(self, pid):
        for b in self.blocks:
            if b[2] == pid:
                b[2] = None
                break
        else:
            raise ValueError('PID has no allocated block')
        merged = []
        for b in self.blocks:
            if merged and merged[-1][2] is None and b[2] is None:
                merged[-1][1] += b[1]
            else:
                merged.append(b.copy())
        self.blocks = merged

    def fragmentation(self):
        holes = [b[1] for b in self.blocks if b[2] is None]
        return sum(holes), max(holes, default=0)

    def show(self):
        for start, size, owner in self.blocks:
            print(f'[{start}-{start+size} KB] ' + ('FREE' if owner is None else f'P{owner}'))
        total, largest = self.fragmentation()
        print(f'EXTERNAL_FRAGMENTATION={total} KB LARGEST_HOLE={largest} KB')

    def pagesize(self, size):
        if size <= 0:
            raise ValueError('page size must be positive')
        if self.page_size != size:
            self.tables.clear()
        self.page_size = size

    def pagetable(self, pid, frames):
        if not self.page_size or pid <= 0 or not frames or any(f < 0 for f in frames):
            raise ValueError('invalid page table or missing page size')
        self.tables[pid] = frames.copy()

    def translate(self, pid, logical):
        if pid not in self.tables or logical < 0:
            raise ValueError('unknown page table or negative address')
        page, offset = divmod(logical, self.page_size)
        if page >= len(self.tables[pid]):
            return 'INVALID: page beyond page table'
        frame = self.tables[pid][page]
        physical = frame * self.page_size + offset
        return f'PAGE={page} OFFSET={offset} FRAME={frame} PHYSICAL={physical}'
