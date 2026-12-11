"""Start the unit viewer and open it in the browser.

    viewer.py [--port 8757] [--no-browser] [--mod NAME ...]

--mod names a folder under <game>/mods/ to list live (read from disk as you edit it). The default is SS6.3;
repeat --mod to list several mods.
"""
from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

TK = Path(__file__).resolve().parent
sys.path.insert(0, str(TK))

from unitlib import server, sources  # noqa: E402

GAME = TK.parent.parent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8757)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--mod", action="append", metavar="NAME",
                    help="a mod folder under mods/ to list live (default SS6.3); repeat for several")
    a = ap.parse_args(argv)
    if a.mod:
        sources.LIVE = tuple(a.mod)
    httpd = server.make_server(GAME, a.port)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"Unit viewer running at {url}  (close this window to stop it)", flush=True)
    if not a.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
