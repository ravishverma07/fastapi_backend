import asyncio
import signal
import sys
from functools import partial, wraps
from typing import Any, Callable, Coroutine, Optional

import uvloop
from common.errors import SignalInterrupt
from common.script_helpers import logging
from common.script_helpers.sentinel import AbstractSentinel, DoNothingSentinel
from common.utils.rest_client import close_rest_client_sessions
from sqlalchemy.ext.asyncio import AsyncEngine

log = logging.getLogger(__name__)
BACKGROUND_TASKS = set()


def create_task(coro: Coroutine, name: Optional[str] = None) -> asyncio.Task:
    """Https://true-energy.atlassian.net/browse/FUN-371."""

    task = asyncio.create_task(coro, name=name)
    BACKGROUND_TASKS.add(task)
    task.add_done_callback(BACKGROUND_TASKS.discard)
    return task


async def cancel_tasks(timeout: float = 10.0):
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    if tasks:
        log.info("Canceling outstanding tasks")
        [task.cancel() for task in tasks]
        await asyncio.wait(
            tasks, timeout=timeout
        )  # hanging connections will never leave this statement without a timeout


async def shutdown_db(engine: Optional[AsyncEngine]):
    if engine is not None:
        ready_for_disposal = (
            engine.pool.size() == engine.pool.checkedin()  # type: ignore
            and engine.pool.checkedout() == 0  # type: ignore
            and engine.pool.overflow() == 0  # type: ignore
        )
        log.info(
            "Disposing connection pool",
            extra={
                "pool_status_before_disposal": engine.pool.status(),  # type: ignore
                "pool_ready_for_disposal": ready_for_disposal,
            },
        )

        await engine.dispose()


async def handle_exception(coro):
    try:
        await coro
    except asyncio.CancelledError:
        log.info("Coroutine canceled")
    except Exception as err:
        log.error("Exception in main loop", exc_info=True)
        raise SignalInterrupt(f"Exception in main loop by: {err!r}") from err


def signal_handler(signum: int, frame: Any):
    raise SignalInterrupt(f"Shutdown by signal: {signal.Signals(signum).name}")


def async_main(
    fn: Optional[Callable[..., Coroutine]] = None,
    engine: Optional[AsyncEngine] = None,
    sentinel: Optional[AbstractSentinel] = None,
):
    logging.init()
    if fn is None:
        return partial(async_main, engine=engine, sentinel=sentinel)

    sentinel = sentinel or DoNothingSentinel()
    signal.signal(
        signal.SIGINT, signal_handler
    )  
    if hasattr(signal, "SIGHUP"):  
        signal.signal(signal.SIGHUP, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    @wraps(fn)
    def _main(*args, **kwargs):
        uvloop.install()
        loop = asyncio.get_event_loop()
        exit_code = 0
        try:
            main_task = loop.create_task(handle_exception(fn(*args, **kwargs)))
            sentinel_task = loop.create_task(sentinel.run(main_task))
            loop.run_until_complete(asyncio.wait([main_task, sentinel_task]))
        except SignalInterrupt as err:
            log.warning(
                "Interrupted by " + repr(err), extra=dict(interruption_reason=repr(err))
            )
            exit_code = 1
        except KeyboardInterrupt:
            log.info("Keyboard-Interrupted (Ctrl-C)")
            exit_code = 2
        finally:
            log.info("Stopping")
            loop.run_until_complete(cancel_tasks())
            loop.run_until_complete(close_rest_client_sessions())
            loop.run_until_complete(shutdown_db(engine))
            loop.stop()
            loop.close()
            sys.exit(exit_code)

    return _main
