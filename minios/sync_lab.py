import threading
import time
from collections import deque


def race(iterations=1_000_000):
    # Lectures 8–9: unsynchronized read-modify-write versus a mutex.
    counter = 0
    lock = threading.Lock()
    barrier = threading.Barrier(2)

    def worker(protected):
        nonlocal counter
        for i in range(iterations):
            if protected:
                with lock:
                    counter += 1
            else:
                old = counter
                if i % 1000 == 0:
                    # Force overlapping reads periodically; still real threads.
                    barrier.wait()
                    counter = old + 1
                    barrier.wait()
                else:
                    counter = old + 1

    totals = []
    for protected in (False, True):
        counter = 0
        threads = [threading.Thread(target=worker, args=(protected,)) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        totals.append(counter)
        print(f"{'WITH LOCK' if protected else 'WITHOUT LOCK'}: total={counter} lost={2*iterations-counter}")
    return totals


def bounded_buffer(threads=2, seconds=1):
    # Lectures 8–9: producer-consumer with a mutex and two counting semaphores.
    if threads < 2 or seconds <= 0:
        raise ValueError('need at least two threads and positive duration')
    buffer = deque()
    mutex = threading.Lock()
    empty = threading.Semaphore(5)
    full = threading.Semaphore(0)
    stop = threading.Event()
    produced = consumed = 0

    def producer(number):
        nonlocal produced
        while not stop.is_set():
            if not empty.acquire(timeout=0.05):
                continue
            with mutex:
                produced += 1
                buffer.append(produced)
                print(f'Producer {number}: put {produced}, size={len(buffer)}')
            full.release()
            stop.wait(0.06)

    def consumer(number):
        nonlocal consumed
        while not stop.is_set():
            if not full.acquire(timeout=0.05):
                continue
            with mutex:
                item = buffer.popleft()
                consumed += 1
                print(f'Consumer {number}: got {item}, size={len(buffer)}')
            empty.release()
            stop.wait(0.09)

    workers = [threading.Thread(target=producer if i < threads//2 else consumer,
                                args=(i+1,)) for i in range(threads)]
    for worker in workers:
        worker.start()
    stop.wait(seconds)
    stop.set()
    for worker in workers:
        worker.join()
    print(f'PRODUCED={produced} CONSUMED={consumed} BUFFER={len(buffer)}')
    return produced, consumed, len(buffer)


def philosophers(threads=5, seconds=1):
    # Lectures 8–9: prevent circular wait by acquiring forks in numeric order.
    if threads < 2 or seconds <= 0:
        raise ValueError('need at least two philosophers and positive duration')
    forks = [threading.Lock() for _ in range(threads)]
    meals = [0] * threads
    deadline = time.monotonic() + seconds

    def dine(i):
        first, second = sorted((i, (i+1) % threads))
        while meals[i] == 0 or time.monotonic() < deadline:
            print(f'Philosopher {i+1}: hungry')
            with forks[first]:
                with forks[second]:
                    meals[i] += 1
                    print(f'Philosopher {i+1}: eating')
                    time.sleep(0.015)
            time.sleep(0.025)

    workers = [threading.Thread(target=dine, args=(i,)) for i in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    for i, count in enumerate(meals, 1):
        print(f'P{i} MEALS={count}')
    return meals
