"""Small IO helpers for CLI logging."""
from __future__ import annotations

import sys
from types import TracebackType
from typing import TextIO


class Tee:
    """Write text to multiple streams."""

    def __init__(self, *streams: TextIO):
        self.streams = streams

    def write(self, data: str) -> int:
        for stream in self.streams:
            stream.write(data)
            stream.flush()
        return len(data)

    def flush(self) -> None:
        for stream in self.streams:
            stream.flush()

    def isatty(self) -> bool:
        return any(getattr(stream, "isatty", lambda: False)() for stream in self.streams)


class OutputTee:
    """Context manager that mirrors stdout/stderr to a file and restores them."""

    def __init__(self, path: str):
        self.path = path
        self.file: TextIO | None = None
        self.old_stdout: TextIO | None = None
        self.old_stderr: TextIO | None = None

    def install(self) -> "OutputTee":
        self.file = open(self.path, "w", encoding="utf-8", errors="replace")
        self.old_stdout = sys.stdout
        self.old_stderr = sys.stderr
        sys.stdout = Tee(sys.stdout, self.file)  # type: ignore[assignment]
        sys.stderr = Tee(sys.stderr, self.file)  # type: ignore[assignment]
        print(f"Saving output to {self.path}")
        return self

    def close(self) -> None:
        if self.old_stdout is not None:
            sys.stdout = self.old_stdout
        if self.old_stderr is not None:
            sys.stderr = self.old_stderr
        if self.file is not None and not self.file.closed:
            self.file.close()

    def __enter__(self) -> "OutputTee":
        return self.install()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()


def install_output_tee(path: str | None) -> OutputTee | None:
    if not path:
        return None
    return OutputTee(path).install()
