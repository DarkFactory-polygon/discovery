"""Low-level file-descriptor helpers shared by the journal and the session."""

import os


def write_all(fd: int, data: bytes) -> None:
    """Write every byte of ``data`` to ``fd``, looping past short writes.

    `os.write` may write only a part of ``data`` (for example when the disk
    is almost full) and returns how many bytes it wrote; a single call is
    therefore not enough to put a whole record on disk.
    """
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view) :]
