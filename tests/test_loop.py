import asyncio
import threading

from labgrid.util.loop import ensure_event_loop, is_new_loop


def run_in_thread(func):
    """Run func in a fresh thread, so no event loop is set initially."""
    errors = []

    def wrapper():
        try:
            func()
        except BaseException as e:  # pylint: disable=broad-except
            errors.append(e)

    thread = threading.Thread(target=wrapper)
    thread.start()
    thread.join()
    if errors:
        raise errors[0]


def test_creates_and_reuses_loop():
    def worker():
        loop = ensure_event_loop()
        try:
            assert is_new_loop(loop)
            assert ensure_event_loop() is loop
            assert asyncio.get_event_loop() is loop
        finally:
            loop.close()

    run_in_thread(worker)


def test_uses_existing_loop():
    def worker():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            assert ensure_event_loop() is loop
            assert not is_new_loop(loop)
        finally:
            loop.close()

    run_in_thread(worker)


def test_replaces_closed_loop():
    def worker():
        loop = ensure_event_loop()
        loop.close()
        new = ensure_event_loop()
        try:
            assert new is not loop
            assert not new.is_closed()
            assert is_new_loop(new)
        finally:
            new.close()

    run_in_thread(worker)


def test_external_loop():
    loop = asyncio.new_event_loop()
    try:
        assert ensure_event_loop(loop) is loop
        assert not is_new_loop(loop)
    finally:
        loop.close()


def test_running_loop():
    async def main():
        assert ensure_event_loop() is asyncio.get_running_loop()

    asyncio.run(main())


def test_threads_use_own_loops():
    loops = {}

    def worker(i):
        loops[i] = ensure_event_loop()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    try:
        assert len({id(loop) for loop in loops.values()}) == 4
    finally:
        for loop in loops.values():
            loop.close()
