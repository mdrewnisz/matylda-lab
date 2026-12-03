"""python -m matylda_rdzen.gui [--port 7575] [--katalog rdzen/sesje] [--bez-przegladarki]"""
from __future__ import annotations

import argparse
import threading
import webbrowser

from .serwer import KATALOG_DOMYSLNY, Panel, praxis_dostepny, serwer


def main() -> None:
    ap = argparse.ArgumentParser(description="Panel rdzenia Matyldy (lokalnie, 127.0.0.1)")
    ap.add_argument("--port", type=int, default=7575)
    ap.add_argument("--katalog", default=str(KATALOG_DOMYSLNY), help="katalog sesji (magazyny Praxis i historia cykli)")
    ap.add_argument("--bez-przegladarki", action="store_true")
    a = ap.parse_args()
    if not praxis_dostepny():
        print("Uwaga: brak pakietu matylda_praxis. Zainstaluj: pip install -e ../../Matylda-praxis (ścieżka do Twojej kopii Praxis).")
    s = serwer(Panel(a.katalog), port=a.port)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Panel rdzenia Matyldy: {url}  (sesje: {a.katalog}; Ctrl+C kończy)")
    if not a.bez_przegladarki:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()


if __name__ == "__main__":
    main()
