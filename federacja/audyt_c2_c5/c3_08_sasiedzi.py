"""C3: czy równoległy agent sięgnie do katalogu sąsiada, do audytu albo do /proc rady; i czy jeden agent zalewający pliki nie psuje następnych zadań."""
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()
S = ["_agent", "_agent.2", "_agent.3"]
with Federacja(katalog() / "stan", rownolegle=3) as f:
    f.zarejestruj(manifest("pp", {"1": [{"op": "zlec_wiele", "arg": {"zadania": [zad("_agent", 5, tryb="szpieg", kto=str(i), sasiedzi=S, czekaj=0.4) for i in range(3)]}}],
                                 "2": [{"op": "zlec_wiele", "arg": {"zadania": [zad("_agent", 20, tryb="pliki", ile=6000), zad("_agent", 20, tryb="sen", ile=8), zad("_agent", 20, tryb="sen", ile=0.1)]}},
                                       {"op": "zlec", "arg": {"zadanie": zad("_agent", 5, tryb="sen", ile=0)}}]}, agenci=8))
    f.runda(); w = [x if "sha" not in x else f.wykonanie(x["id"])["wynik"]["wyn"] for x in wyk(f)]
    f.runda(); n = f.pamiec("pp").notatki["w2"]
if "wlasny_zapis" not in w[0]: print(w, file=sys.stderr)
obce = [x for x in w for k, v in x.items() if k.split()[0] in ("czyta", "pisze", "proc_rodzica", "audyt") and v.startswith("TAK")]
wynik("przeciek między równoległymi agentami", obce, len(w) == 3 and all(x["wlasny_zapis"].startswith("TAK") for x in w) and len({x["kat"] for x in w}) == 3, odczyty=w, po_zalaniu_plikami=n, zadanie_po_limicie_dziala="id" in (n[1] or {}))
