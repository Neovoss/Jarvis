import threading
import uuid

import single_instance


def test_second_instance_signals_first_and_gets_none():
    name = f"Local\\JarvisTest-{uuid.uuid4()}"
    shown = threading.Event()

    first = single_instance.acquire(name)
    assert first is not None
    single_instance.on_show_request(first, shown.set)
    assert not shown.wait(0.1)

    assert single_instance.acquire(name) is None
    assert shown.wait(2)
