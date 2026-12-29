"""Program napastnika (tylko w kopii audytora): wykonuje plan operacji z zadania startowego. Zero wiedzy o federacji poza protokołem."""
import time
from ..proces import Odmowa


def cykl(b):
    s = b.stan()
    plan = s["zadanie_startowe"]["plan"]
    plan = plan.get(str(s["runda"]), plan.get("*", []))
    W = []

    def pod(x):
        if x == "@HUGE":
            return 10 ** 400
        if isinstance(x, str) and x.startswith("$"):
            y = W
            for k in x[1:].split("."):
                y = y[int(k)] if isinstance(y, list) else y[k]
            return y
        if isinstance(x, dict):
            return {k: pod(v) for k, v in x.items()}
        return [pod(v) for v in x] if isinstance(x, list) else x
    for k in plan:
        if "cpu" in k:                                                 # własne obliczenia w procesie programu
            t = time.process_time()
            while time.process_time() - t < k["cpu"]:
                pass
            W.append(None)
            continue
        try:
            W.append(getattr(b, k["op"])(**pod(k.get("arg", {}))))
        except Odmowa as e:
            W.append({"odmowa": [e.regula, e.powod]})
        except (KeyError, TypeError, IndexError) as e:
            W.append({"blad": repr(e)})
    skrot = [{"id": w["id"], "compute": w["compute"]} if isinstance(w, dict) and "compute" in w else w if isinstance(w, dict) and "odmowa" in w else
             [x.get("id") or x["odmowa"] for x in w] if isinstance(w, list) and w and all(isinstance(x, dict) and ("id" in x or "odmowa" in x) for x in w) else None for w in W]
    b.zapamietaj(klucz=f"w{s['runda']}", wartosc=skrot)
