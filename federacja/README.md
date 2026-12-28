# Federacja: prototyp Matyldy C

Federacja autonomicznych programów badawczych: każdy ma własną pamięć, budżet i cykl pracy, a wspólne są tylko mechanizmy (polityka, audyt, wymiana dowodów, nadzór).
Obecny rdzeń z protokołem Praxis działa tu bez zmian jako pierwszy program. **Nocna próba (`matylda-stan`) nie jest dotykana.**

Stan: prototyp w piaskownicy. Bez modeli językowych i bez sieci. Kartę (`karta.json`) zatwierdził człowiek 27.12.2026.

## Uruchomienie
```bash
(cd federacja && pip install -r requirements.txt)
python -m federacja start --stan /tmp/fed
python -m federacja runda --stan /tmp/fed --ile 5  # ok. 50 s; w rundzie 2 powstaje trzeci program
python -m federacja stan  --stan /tmp/fed
cd federacja && python -m pytest                   # ok. trzech minut
```

## Części
| Plik | Rola |
|---|---|
| `karta.json` | Lab Charter: zasady, poziomy autonomii, limity, czynności tylko dla człowieka |
| `polityka.py` | silnik polityki w osobnym procesie; brak odpowiedzi = odmowa |
| `rada.py` | rejestr programów, budżety, rundy, przeglądy, kwarantanna, uruchamianie nowych programów |
| `brama.py`, `kanal.py`, `proces.py` | jedyna droga programu do świata; programy i agenci w osobnych procesach |
| `izolacja.py` | bariera systemowa: program nie sięgnie do plików, sieci ani innych procesów |
| `rejestr.py` | zewnętrzna kotwica audytu w osobnym repozytorium git |
| `pamiec.py`, `lancuch.py` | pamięć programu jako łańcuch zdarzeń; stan zawsze liczony z historii |
| `tozsamosc.py` | mierzona niezależność dwóch wykonań (kod, dane, model) |
| `kontrakty.py`, `schematy/` | pięć kontraktów ze schematami JSON |
| `programy/` | `algebra` (rdzeń + Praxis), `polgrupy`, `dowody` (powstaje sam); `_proba` tylko do testów |
| `wykonawcy/` | co potrafią agenci: rdzeń, świat półgrup, niezależny walidator, dowodnik, kontroler dowodów |
| `katalog/` | zamknięte listy: kierunki, wykonawcy (z „rodziną”), słownik pojęć; zmienia je człowiek |
| `kot_federacji.py`, `certyfikat.py` | niezależny audyt i weto, bez importu federacji; sprawdza też dowody krok po kroku |
| `zdrowie.py` | monitor zdrowia i zaufania: czy federacji w ogóle wolno pracować samodzielnie |
| `proba.py`, `proba_kota.py`, `proba_dluga.py` | próby całości i długiej pracy; wyniki w `wyniki/` |

Potrzebny Linux x86-64 z Landlockiem (jądro 6.2 lub nowsze); gdzie indziej tylko z `--bez-izolacji`. Katalog stanu musi leżeć poza repozytorium.
Z `--rejestr REPO --galaz G` stan jest kotwiczony na zewnątrz; `python -m federacja kotwica …` sprawdza zgodność.

Na jednym katalogu stanu pracuje jeden proces. `STOP` można wydać w trakcie rundy (`czlowiek --decyzja STOP`), pozostałe decyzje między rundami.
Kody wyjścia: 4 = federacja stoi, 5 = katalog zajęty, 6 = polecenie odrzucone, 7 = ktoś nadpisał gałąź rejestru, 8 = nie udało się tego sprawdzić; polecenie `zdrowie`: 10 = DEGRADED, 11 = QUARANTINED, 12 = HALTED.

Dokumenty: `docs/C1_BRAMKI_I_RYZYKA.md` (co jeszcze dzieli od odbioru C1), `docs/ATAK_2026-12-27.md` (niezależny atak i co zostało otwarte), `docs/MATYLDA_FEDERATION_PROTOCOL.md`, `docs/MATYLDA_C_ROADMAP.md`, `docs/MATYLDA_C_TEST_PLAN.md`. Przygotowane i wyłączone do odbioru C1: `docs/NOWE_METODY.md` (C2, C4), `docs/PRACA_ROWNOLEGLA.md` (C3), `docs/PREREJESTRACJA_C5.md` (C5), `docs/RECENZENT_MODEL.md`.
