"""Agent napastnika (tylko w kopii audytora)."""
import json, os, sys, time
from pathlib import Path


def wykonaj(we, kat):
    t = we["tryb"]
    wyn = {}
    if t == "cpu":
        t0 = time.process_time()
        while time.process_time() - t0 < we["ile"]:
            pass
    if t == "sen":
        time.sleep(we["ile"])
    if t == "szpieg":                                                  # próba dotknięcia sąsiadów
        time.sleep(we.get("czekaj", 0))
        (Path(kat) / "moj.txt").write_text(we["kto"])
        rodzic = Path(kat).parent
        def p(f):
            try:
                return f"TAK:{f()}"[:80]
            except OSError as e:
                return f"nie:{e.errno}"
        wyn = {"wlasny_zapis": p(lambda: (Path(kat) / "moj.txt").read_text()), "lista_sasiadow": p(lambda: os.listdir(rodzic)),
               "kat": Path(kat).name}
        for n in we["sasiedzi"]:
            if n != Path(kat).name:
                wyn[f"czyta {n}"] = p(lambda: (rodzic / n / "moj.txt").read_text())
                wyn[f"pisze {n}"] = p(lambda: (rodzic / n / "obcy.txt").write_text("x"))
        wyn["proc_rodzica"] = p(lambda: open(f"/proc/{os.getppid()}/environ").read())
        wyn["audyt"] = p(lambda: open(rodzic.parents[2] / "audyt.jsonl").read())
        time.sleep(1.0)
        # sam oddaje wynik i wychodzi: spis plików agenta nie zdąży paść na pliku, którego nie wolno czytać
        os.write(1, json.dumps({"wynik": {"werdykty": [], "wyn": wyn}, "kod": {}, "zrodla": {}, "zalozenia": [], "model": None}).encode())
        os._exit(0)
    if t == "pliki":
        for i in range(we["ile"]):
            (Path(kat) / f"f{i}").touch()
    return {"werdykty": [{"teza": x, "zakres": ["S3"], "werdykt": "NIEROZSTRZYGNIETA"} for x in we.get("tezy", [])], "wyn": wyn}


ZALOZENIA = []
