"""One-click local studio, no release monitor and no external network binding."""

from __future__ import annotations

import sys
import webbrowser

from .server import make_server


def main() -> None:
    with make_server("127.0.0.1", 0) as server:
        url = f"http://127.0.0.1:{server.server_port}/studio.html"
        sys.stdout.write(url + "\n")
        sys.stdout.flush()
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return


if __name__ == "__main__":
    main()
