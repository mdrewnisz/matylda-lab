# Federacja: prototyp Matyldy C

Federacja autonomicznych programów badawczych: każdy ma własną pamięć, budżet i cykl pracy, a wspólne są tylko mechanizmy (polityka, audyt, wymiana dowodów, nadzór).
Obecny rdzeń z protokołem Praxis działa tu bez zmian jako pierwszy program. **Nocna próba (`matylda-stan`) nie jest dotykana.**

Stan: prototyp w piaskownicy. Bez modeli językowych i bez sieci. Wartości liczbowe w `karta.json` są propozycją i czekają na decyzję człowieka.

## Uruchomienie
```bash
(cd federacja && pip install -r requirements.txt)
python -m federacja start --stan /tmp/fed
python -m federacja runda --stan /tmp/fed --ile 5  # ok. 50 s; w rundzie 2 powstaje trzeci program
python -m federacja stan  --stan /tmp/fed
cd federacja && python -m pytest                   # ok. minuty i pół
```

## Części
| Plik | Rola |
|---|---|
| `karta.json` | Lab Charter: zasady, poziomy autonomii, limity, czynności tylko dla człowieka |
| `polityka.py` | silnik polityki w osobnym procesie; brak odpowiedzi = odmowa |
| `rada.py` | rejestr programów, budżety, rundy, przeglądy, kwarantanna, uruchamianie nowych programów |
| `brama.py`, `proces.py` | jedyna droga programu do świata; programy i agenci w osobnych procesach |
| `pamiec.py`, `lancuch.py` | pamięć programu jako łańcuch zdarzeń; stan zawsze liczony z historii |
| `tozsamosc.py` | mierzona niezależność dwóch wykonań (kod, dane, model) |
| `kontrakty.py`, `schematy/` | pięć kontraktów ze schematami JSON |
| `programy/` | `algebra` (rdzeń + Praxis), `polgrupy`, `dowody` (powstaje sam); `_proba` tylko do testów |
| `wykonawcy/` | co potrafią agenci: rdzeń, świat półgrup, niezależny walidator, dowodnik, kontroler dowodów |
| `kot_federacji.py` | niezależny audyt i weto, bez importu federacji |
| `proba.py`, `proba_kota.py` | próby całości; wyniki w `wyniki/` |

Dokumenty: `docs/MATYLDA_FEDERATION_PROTOCOL.md`, `docs/MATYLDA_C_ROADMAP.md`, `docs/MATYLDA_C_TEST_PLAN.md`.
