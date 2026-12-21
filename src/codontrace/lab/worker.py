"""Small JSON protocol for the console's isolated worker."""

import sys

from .design import encode, load
from .runner import execute


def main() -> int:
    def emit(**kw: object) -> None:
        sys.stdout.write(encode(kw) + "\n")
        sys.stdout.flush()

    try:
        plan = load(sys.stdin.buffer.readline(65537).decode("utf8"))

        def progress(done: int, total: int) -> None:
            emit(done=done, total=total)

        if plan.get("version") == "inheritance-1":
            from .inheritance import run

            report = run(plan, progress)
        else:
            report = execute(plan, progress)
        emit(report=report)
        return 0
    except (ValueError, TypeError, ArithmeticError, RuntimeError, KeyError) as err:
        emit(error=str(err)[:256])
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
