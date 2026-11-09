import asyncio
import warnings
import weakref


_created_loops = weakref.WeakSet()


def ensure_event_loop(external_loop=None):
    """Get the event loop for this thread, or create a new event loop."""
    if external_loop:
        return external_loop

    with warnings.catch_warnings():
        # Python < 3.14 warns if no current event loop is set
        warnings.simplefilter("ignore", DeprecationWarning)
        try:
            # the running loop if called from async code, otherwise the thread's current loop
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = None

    if loop is None or loop.is_closed():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        _created_loops.add(loop)

    return loop


def is_new_loop(loop):
    """Check whether the given loop was created in ensure_event_loop() before."""
    return loop in _created_loops
