"""Record non-mechanical identities for deterministic manual-save replay."""
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID, uuid4

_ids = ContextVar('runtime_ids', default=None)


def new_id() -> str:
    context = _ids.get()
    if context is None:
        return str(uuid4())
    output, replay = context
    if replay is None:
        value = str(uuid4())
    else:
        if len(output) >= len(replay):
            raise ValueError('Manual save is incompatible with this engine version.')
        value = str(UUID(replay[len(output)]))
    output.append(value)
    return value


@contextmanager
def identities(replay: list[str] | None = None):
    output = []
    token = _ids.set((output, replay))
    try:
        yield output
        if replay is not None and len(output) != len(replay):
            raise ValueError('Manual save is incompatible with this engine version.')
    finally:
        _ids.reset(token)
