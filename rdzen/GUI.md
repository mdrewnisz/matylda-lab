# Panel rdzenia Matyldy (lokalny frontend)

Klient Lab nad istniejącym kodem: `cykl_praxis` (rdzeń → Praxis) i magazynem Praxis. Panel nie dodaje mechanizmów badawczych.
Zgodnie z ADR 0007 (Praxis) jest tylko klientem: rdzeń zapisuje seedy, operator prowadzi je najwyżej do recenzji,
decyzję zapisuje człowiek przez `PraxisService.decide`.

## Uruchomienie na Macu

Wymagania: Python 3.11+ oraz obie kopie repozytoriów obok siebie, np. `~/kod/matylda-lab` i `~/kod/Matylda-praxis`.

```bash
cd ~/kod
git clone https://github.com/mdrewnisz/matylda-lab.git      # albo: cd matylda-lab && git pull
git clone https://github.com/mdrewnisz/Matylda-praxis.git   # albo: cd Matylda-praxis && git pull

python3 -m venv ~/kod/.venv-matylda
source ~/kod/.venv-matylda/bin/activate
pip install numpy pytest
pip install -e ~/kod/Matylda-praxis

cd ~/kod/matylda-lab/rdzen
python -m matylda_rdzen.gui            # otwiera http://127.0.0.1:7575/ w przeglądarce
```

Kolejne uruchomienia: `source ~/kod/.venv-matylda/bin/activate && cd ~/kod/matylda-lab/rdzen && python -m matylda_rdzen.gui`.
Opcje: `--port 7575`, `--katalog ŚCIEŻKA` (gdzie trzymać sesje; domyślnie `rdzen/sesje/`, poza gitem), `--bez-przegladarki`.
Zatrzymanie: Ctrl+C w terminalu.

## Co jest w panelu

| Zakładka | Co pokazuje | Skąd dane |
|---|---|---|
| **Cykl** | Uruchomienie cyklu dla sesji (H, rząd, ziarno): czuwanie → sen → przebudzenie → Praxis → decyzja; krzywa pokrycia TR w czasie z końcem dnia 1; tabela intuicji z genealogią (powtórka / śmiałe, cykl snu, wsparcie), werdyktem czuwania i powodem odfiltrowania | `cykl_praxis.zasiej` + `prowadz_magazyn`; `przebudzenie.json` |
| **Decyzje** | Grupy TEST po przesłance A (decyzja zbiorcza: przepisz „TEST n”), pojedyncze REJECT (przepisz słowo decyzji), rekordy zatrzymane przez protokół, decyzje zapisane (kto, kanał, kiedy) | na żywo z magazynu Praxis; zapis przez `decyduj` / `decyduj_zbiorczo` |
| **Rejestr Praxis** | Wszystkie rekordy sesji; klik pokazuje artefakt, zakres, założenia, benchmark z hashami, recenzję, decyzję i historię wersji | `record_to_dict` Praxis |
| **Wyniki badań** | Raporty, recenzje i prerejestracje z `rdzen/` oraz raporty benchmarku GSI z `benchmarks/` | pliki .md, tylko odczyt |

Sesja = jeden magazyn Praxis (`praxis.sqlite3`) dla jednego H i rzędu. Kolejne cykle w tej samej sesji dzielą negatywną pamięć
i filtr duplikatów, więc obalone i odrzucone tezy nie wracają.

## Zasady wbudowane w panel

- Decyzja zawsze przez `PraxisService.decide` z `CallbackHumanApproval`. Zgoda w panelu = przepisanie słowa decyzji (jak w terminalu).
  W rekordzie zapisuje się kanał `lab-gui` albo `lab-gui-zbiorczo`, więc zgoda z panelu jest odróżnialna od zgody z terminala (`cli`).
- Decyzja zbiorcza obejmuje dokładnie listę, którą widzisz; jeśli na serwerze lista jest inna, zapis jest odrzucany.
- Decyzja sprzeczna z werdyktem weryfikatora (np. TEST dla tezy obalonej) jest odrzucana przez `sprawdz_zgodnosc`, jak w CLI.
- **Po decyzji TEST** (ADR 0008 Praxis): `python -m matylda_rdzen.po_tescie --katalog …/sesje [--sucho]` szuka dowodu albo kontrprzykładu dla
  wszystkich półgrup. Teza rozstrzygnięta wraca na listę jako nowy, powiązany rekord: PUBLISH (wpis do katalogu twierdzeń) albo REJECT/FALSIFIED.
  Certyfikat sprawdzają dwa osobne kontrolery, także przy każdym odczycie. Decyduje człowiek. Noc tego polecenia nie uruchamia.
- Serwer słucha tylko na 127.0.0.1, odrzuca obcy Host i Origin (ochrona przed DNS rebinding), a zapisy wymagają nagłówka wysyłanego przez panel.
- Linki w raportach otwierają się tylko dla http(s); inne schematy są pokazywane jako tekst.
- Przebiegi z panelu są pokazowe: nie są prerejestrowane i nie zużywają rejestru ziaren. Ziarna ≥ 5000 należą do eksperymentów rdzenia;
  panel je przyjmuje, ale ostrzega.

## Stary dashboard Lab

`python run.py` w katalogu głównym nadal uruchamia dashboard Lab z lipca (biblioteka wątków, desk, DARKROOM, Sleeping Matylda).
Nie zna rdzenia ani Praxis; panel rdzenia go nie zastępuje i nie zmienia. GUI samego Praxis (`python -m matylda_praxis serve --db
rdzen/sesje/<sesja>/praxis.sqlite3`) też działa na magazynie sesji, jeśli chcesz zobaczyć rekord w widoku referencyjnym Praxis.

## Praca nocna (próba, decyzja Michała 21.12)

`python -m matylda_rdzen.nocny --katalog ~/kod/matylda-stan/sesje` wykonuje jeden cykl na dobę na trwałym stanie i zapisuje
`raporty/RRRR-MM-DD.md` oraz pełną `KOLEJKA_DECYZJI.md` (ze wszystkich nocy). Nie używa modelu ani sieci i nigdy nie zapisuje decyzji.
Nowych tez nie sieje, gdy czeka co najmniej 10 decyzji (`--limit`) albo gdy 3 kolejne cykle nie dały nic nowego.
Po nocy też nie czeka więcej niż 10 decyzji. Tezy, które się nie zmieściły, leżą w `zapas.json` i wchodzą do kolejki w następne noce, przed nowym cyklem (stan `ZAPAS`).

**Nie zapisuj w panelu decyzji ani cykli w sesji „proba” z `matylda-stan`.** Panel nie odświeża `KOLEJKA_DECYZJI.md`, więc kot da weto (KOT-10)
i noce staną. Decyzje o nocnych tezach zapisujesz komentarzem na GitHubie (`matylda-stan/INSTRUKCJA_BEZ_CLAUDE.md`) albo przez `matylda-stan/decyzje.sh`.
Oglądać można, najlepiej na osobnej kopii repozytorium. Magazyn to plik binarny, git go nie scala.

### Decyzje w wątku (decyzja Michała 21.12)

Zamiast panelu wystarczy odpowiedź w wątku. `python -m matylda_rdzen.watek pokaz --katalog …/sesje` numeruje czekające decyzje
i podaje skrót listy; po odpowiedzi człowieka `… watek zapisz --skrot … --operator … --dowod <id odpowiedzi: gh_… albo cmsg_…> --wszystkie`
(albo `--pozycje 1,2,6-17`, `--zamiast 4=REJECT/OUT_OF_SCOPE`) zapisuje ją przez protokół Praxis, kanał `watek`.
Jeśli lista zmieniła się od pokazania, zapis jest odrzucany. Jedna odpowiedź może objąć wiele REJECT; w panelu REJECT jest nadal
pojedynczy. Program nie sprawdzi, kto napisał odpowiedź: gwarancją jest zasada i ślad `--dowod` w uzasadnieniu decyzji.
