"""Pamięć i dziennik kota, weto i jego zdejmowanie. Pamięć leży poza zasięgiem nocnego cyklu (osobna gałąź albo katalog)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .kot import DECYZJE, NOC, PO_TESCIE, POLITYKA, UWAGA, WETO, Alarm, NieRozumiem, asdict, git, historia, ocen


class Pamiec:
    """`dziennik.jsonl`: łańcuch wpisów, każdy z hashem poprzedniego. Bieżący stan wynika wyłącznie z dziennika."""

    def __init__(self, katalog):
        self.plik = Path(katalog) / "dziennik.jsonl"
        self.plik.parent.mkdir(parents=True, exist_ok=True)
        self.wpisy = [json.loads(x) for x in self.plik.read_text(encoding="utf-8").splitlines()] if self.plik.exists() else []
        self.obce: set[int] = set()                         # miejsca wpisów, które bieżący patrol właśnie unieważnia
        poprz = "0" * 64
        for w in self.wpisy:
            if w["poprzedni"] != poprz or w["hash"] != self._hash(w):
                raise NieRozumiem(f"dziennik kota naruszony przy wpisie {w.get('nr')}")
            poprz = w["hash"]

    @staticmethod
    def _hash(w: dict) -> str:
        return hashlib.sha256(json.dumps({k: v for k, v in w.items() if k != "hash"}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

    def dopisz(self, rodzaj: str, **dane) -> dict:
        w = {"nr": len(self.wpisy) + 1, "czas": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rodzaj": rodzaj, **dane,
             "poprzedni": self.wpisy[-1]["hash"] if self.wpisy else "0" * 64}
        w["hash"] = self._hash(w)
        with self.plik.open("a", encoding="utf-8") as f:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
        self.wpisy.append(w)
        return w

    @property
    def wazne(self) -> list[dict]:
        """Wpisy bez unieważnionych. Liczy się miejsce w dzienniku, nie wpisany numer: numer i listę unieważnień może podać każdy, kto dopisuje.

        Idę od końca: unieważnia tylko wpis, który sam nie jest unieważniony, i tylko wpisy przed sobą. Wpis z cudzym numerem nie liczy się nigdy.
        """
        zle, dobre = set(self.obce), []
        for i in range(len(self.wpisy), 0, -1):
            w = self.wpisy[i - 1]
            if i in zle or w.get("nr") != i:
                continue
            dobre.append(w)
            if w["rodzaj"] == "patrol":
                zle |= {n for n in w.get("uniewaznione", ()) if n < i}
        return dobre[::-1]

    @property
    def zle_numery(self) -> list[int]:
        """Miejsca wpisów z cudzym numerem, których żaden ważny patrol jeszcze nie unieważnił."""
        znane = {n for w in self.wazne if w["rodzaj"] == "patrol" for n in w.get("uniewaznione", ())}
        return [i for i, w in enumerate(self.wpisy, 1) if w.get("nr") != i and i not in znane]

    def po_kotwicy(self, kotwica: str) -> list[int] | None:
        """Miejsca wpisów dopisanych po zakotwiczonym; None, gdy zakotwiczonego wpisu nie ma."""
        nr, h = int(kotwica.split(":")[0]), kotwica.split(":")[1]
        if len(h) < 16 or not 1 <= nr <= len(self.wpisy) or not self.wpisy[nr - 1]["hash"].startswith(h):
            return None
        return list(range(nr + 1, len(self.wpisy) + 1))

    @property
    def ostatni_patrol(self) -> dict | None:
        return next((w for w in reversed(self.wazne) if w["rodzaj"] == "patrol"), None)

    @property
    def ostatni(self) -> str | None:
        return self.ostatni_patrol and self.ostatni_patrol["do"]

    @property
    def weta(self) -> list[dict]:
        """Weta jeszcze niezdjęte przez człowieka."""
        zdjete = {w["weto"] for w in self.wazne if w["rodzaj"] == "zdjecie"}
        return [w for w in self.wazne if w["rodzaj"] == "patrol" and w["nr"] not in zdjete and any(a["poziom"] == WETO for a in w["alarmy"])]

    @property
    def dowody(self) -> set[str]:
        return {d for w in self.wazne if w["rodzaj"] == "dowod" for d in w["potwierdzone"]}


def patrol(stan, pamiec, lab=None, galaz: str = "origin/main", python: str | None = None, kotwica: str | None = None,
           kronikarz: dict | None = None) -> dict:
    """`kronikarz`: wynik `kot kronikarz --wynik`; jego alarmy trafiają do dziennika, więc też wstrzymują noc.

    Z kotwicą kot ufa tylko wpisom, które sam zapisał: reszta dziennika nie przesuwa początku oceny, nie zdejmuje wet i nie potwierdza zgód."""
    p = Pamiec(pamiec)
    do = git(stan, "rev-parse", f"{galaz}^{{commit}}").strip()
    alarmy, obce = [], []
    if kotwica:
        obce = p.po_kotwicy(kotwica)
        if obce is None:
            alarmy.append(Alarm("KOT-16", WETO, do[:10], "dziennik nie zawiera zakotwiczonego wpisu; oceniam całą historię od nowa"))
            obce = list(range(1, len(p.wpisy) + 1))
        elif obce:
            alarmy.append(Alarm("KOT-16", WETO, do[:10], f"wpisy {obce} dopisał do dziennika ktoś inny niż patrol; pomijam je"))
    elif obce := p.zle_numery:
        alarmy.append(Alarm("KOT-16", WETO, do[:10], f"wpisy na miejscach {obce} mają cudze numery; pomijam je"))
    # unieważnienie obejmuje też tę ocenę, zanim trafi do dziennika
    p.obce = set(obce)
    od, dowody, weta = p.ostatni, set(), p.weta
    if od:
        try:
            git(stan, "merge-base", "--is-ancestor", od, do)
        except NieRozumiem:
            alarmy.append(Alarm("KOT-01", WETO, do[:10], f"historia stanu przepisana: nie ma w niej znanego commitu {od[:10]}"))
            od = None
    commity = historia(stan, od, do)
    a, dowody = ocen(stan, commity, lab)
    alarmy += a
    if python and lab:
        from .powtorka import powtorz
        for c in commity:
            alarmy += powtorz(stan, c, lab, python)
    if weta and POLITYKA.get("tryb") == "weto":
        for c in commity:
            tytul = git(stan, "log", "-1", "--format=%s", c).strip()
            if NOC.match(tytul) or PO_TESCIE.match(tytul):
                alarmy.append(Alarm("KOT-13", WETO, c[:10], f"„{tytul[:18].strip()}” ruszyło mimo weta nr {weta[0]['nr']}"))
    if kronikarz is not None:
        if kronikarz["do"] != do:
            alarmy.append(Alarm("KRO-00", WETO, do[:10], f"kronikarz sprawdzał inny stan ({kronikarz['do'][:10]})"))
        znane = {(x["kod"], x["commit"], x["opis"]) for w in p.wazne if w["rodzaj"] == "patrol" for x in w["alarmy"] if "opis" in x}
        alarmy += [x for x in (Alarm(**d) for d in kronikarz["alarmy"]) if (x.kod, x.commit, x.opis) not in znane]     # raz rozstrzygnięty nie wraca co noc
    z_kronikarzem = kronikarz is not None and kronikarz.get("zakotwiczony") is True      # bez kotwicy nie sprawdził dziennika ani kodu kota
    pierwszy = z_kronikarzem and not (p.ostatni_patrol or {}).get("kronikarz")
    if commity or alarmy or not p.wpisy or pierwszy:
        w = p.dopisz("patrol", od=od, do=do, commitow=len(commity), alarmy=[asdict(x) for x in alarmy], dowody=sorted(dowody), powtorzono_noce=bool(python and lab),
                     kronikarz=z_kronikarzem, **({"uniewaznione": obce} if obce else {}))
    else:
        w = {"nr": None, "commitow": 0, "alarmy": [], "do": do}
    niepotwierdzone = sorted({d for x in p.wazne if x["rodzaj"] == "patrol" for d in x["dowody"]} - p.dowody)
    return {**w, "niepotwierdzone_dowody": niepotwierdzone, "weta": [x["nr"] for x in p.weta]}


def przeszkody(stan, pamiec, galaz: str = "origin/main") -> list[str]:
    """Dlaczego noc nie może ruszyć. Brak sprawdzenia też jest przeszkodą, inaczej wystarczyłoby nie uruchomić patrolu."""
    p = Pamiec(pamiec)
    out = [f"czynne weto nr {w['nr']}: " + "; ".join(sorted({a["kod"] for a in w["alarmy"] if a["poziom"] == WETO})) for w in p.weta]
    if p.zle_numery:
        out.append(f"w dzienniku są wpisy z cudzymi numerami (miejsca {p.zle_numery})")
    o = p.ostatni_patrol
    if o is None:
        return out + ["dziennik nie zawiera żadnego patrolu"]
    if not o.get("kronikarz"):
        out.append("ostatni patrol odbył się bez kronikarza z kotwicą")
    try:
        git(stan, "merge-base", "--is-ancestor", o["do"], galaz)
    except NieRozumiem:
        return out + ["historia stanu nie zawiera commitu z ostatniego patrolu"]
    for c in historia(stan, o["do"], galaz):
        tytul = git(stan, "log", "-1", "--format=%s", c).strip()
        if not DECYZJE.match(tytul):
            out.append(f"commit {c[:10]} („{tytul}”) nie był sprawdzony przez patrol")
            continue
        # decyzje zapisane po porannym patrolu są zwykłe, ale sam tytuł niczego nie dowodzi; zgodę w wątku sprawdzi następny patrol
        zle = sorted({x.kod for x in ocen(stan, [c])[0] if x.poziom == WETO})
        if zle:
            out.append(f"commit {c[:10]} („{tytul}”) nie przechodzi oceny: {', '.join(zle)}")
    return out


def zdejmij(pamiec, weto: int, operator: str, dowod: str) -> dict:
    p = Pamiec(pamiec)
    if weto not in {w["nr"] for w in p.weta}:
        raise ValueError(f"nie ma czynnego weta nr {weto}")
    if operator not in POLITYKA["operatorzy"] or not dowod.strip():
        raise ValueError("weto zdejmuje tylko uprawniony człowiek, z odnośnikiem do odpowiedzi")
    return p.dopisz("zdjecie", weto=weto, operator=operator, dowod=dowod)


def potwierdz(pamiec, dowody: list[str], jak: str) -> dict:
    """Odnotowuje, że odpowiedzi człowieka sprawdzono u źródła (w wątku), a nie w magazynie Matyldy."""
    if not jak.strip():
        raise ValueError("podaj, jak sprawdzono dowody")
    return Pamiec(pamiec).dopisz("dowod", potwierdzone=sorted(dowody), jak=jak)


def tekst(w: dict) -> str:
    al = w["alarmy"]
    n = {k: sum(a["poziom"] == k for a in al) for k in (WETO, UWAGA)}
    out = [f"Kot: {w['commitow']} nowych commitów, WETO {n[WETO]}, UWAGA {n[UWAGA]} (stan {w['do'][:10]})."]
    out += [f"- {a['poziom']} {a['kod']} [{a['commit']}] {a['opis']}" for a in al[:20]]
    if len(al) > 20:
        out.append(f"- … i {len(al) - 20} kolejnych")
    if w["niepotwierdzone_dowody"]:
        out.append("Do sprawdzenia w wątku (czy naprawdę odpowiedział człowiek): " + ", ".join(w["niepotwierdzone_dowody"]))
    if w["weta"]:
        out.append(f"Czynne weta: {w['weta']}. Zdejmuje je tylko człowiek.")
    return "\n".join(out)
