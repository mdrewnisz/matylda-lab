# Recenzja: pełny cykl rdzeń → Praxis (`cykl_praxis`), 29.11

Recenzent niezależny, nastawiony wrogo. Kod nie był zmieniany. Wszystkie przebiegi kontrolne zrobiłem na kopiach w `/tmp/recenzja_cykl`.
Sumy sha256 plików w `wyniki/cykl_praxis/laczna_3` są przed i po identyczne.

Przedmiot recenzji: `matylda_rdzen/cykl_praxis.py`, `tests/test_cykl_praxis.py`, `wyniki/CYKL_PRAXIS_RAPORT.md`, `wyniki/cykl_praxis/{laczna_3,laczna_4S}`.
Punkty odniesienia: ADR 0005, 0006 i 0007 Praxis (przyjęte 29.11), `docs/PRAXIS_CONSTITUTION.md` (niezmienniki 1–10), `protocol/{lifecycle,service,preflight}.py`.

Poziomy pewności:
- **WYNIK**: sprawdzone uruchomieniem albo odczytem kodu.
- **WNIOSKOWANIE**: interpretacja oparta na faktach.
- **HIPOTEZA**: nie sprawdzone.

## Werdykt: **GOTOWE PO POPRAWKACH**

Mechanika jest poprawna. Każdy zapis przechodzi przez funkcje protokołu z `expected_revision`, liczby są zgodne z magazynami, przebiegi są odtwarzalne, a testy przechodzą.
Do poprawy zostają trzy rzeczy:
- zgodność z ADR 0007 jest dziś tylko nominalna;
- recenzent czyta kanał boczny autora, co formalnie narusza niezmiennik 4;
- bramka człowieka w `decyduj` pyta o zgodę bez pokazania tego, co człowiek zatwierdza.

## 1. Zgodność z ADR 0007 i niezmiennikami Praxis

**Jedna droga zapisu: WYNIK, zgodna.**
- `prototyp` zapisuje wyłącznie `HypothesisRecord.seed` przez `repo.save(..., expected_revision=None)`. Robi to tak samo jak `PraxisService.capture` i `ReferenceApplication.create`.
- `prowadz` używa wyłącznie `lifecycle.advance`, `lifecycle.run_preflight`, `PraxisService.benchmark` i `.review`. Każdy zapis ma `expected_revision`.
- `decyduj` używa wyłącznie `PraxisService.decide`.
- Żaden zapis nie omija lifecycle. Magazyny pokazowe zawierają po 43 i 58 rekordów, a każdy ma identyczny ciąg zdarzeń:
  `hypothesis_created, state_advanced×3, preflight_completed, benchmark_recorded, hostile_review_recorded`.
  Nie ma zdarzenia `decision_recorded` ani `DecisionMemo`. Wszystkie rekordy są w stanie `working`, a `integrity_check` daje `ok`.
- Zastrzeżenie (WNIOSKOWANIE): ADR 0007 mówi o drodze „przez `protocol/service.py`”. Serwis nie ma metod `advance` ani `preflight`, dlatego moduł woła czyste funkcje lifecycle.
  Robi to identycznie jak `ReferenceApplication.advance/preflight`, więc semantycznie nic się nie omija. Logika negatywnej pamięci jest jednak zduplikowana (zob. Z4).

**Czy prowadzący może zapisać decyzję bez człowieka? WYNIK: nie w tym kodzie.**
- `prowadz` nie woła `decide`.
- `_BezZgody.approve` zwraca `None`, więc ewentualne `svc.decide` skończyłoby się `ApprovalDenied`. To poprawna obrona w głąb, choć dziś martwa.
- `grep` po kodzie produkcyjnym rdzenia nie znajduje `lambda ...: True`. `potwierdz=lambda req: True` występuje tylko w `tests/test_cykl_praxis.py:58`, opisane jako atrapa.
- CLI `decyduj` nie wystawia `potwierdz`, więc domyślnie wywołuje `pytaj` (stdin).
- Ograniczenie wynika z biblioteki Praxis, a nie z tego modułu: każdy kod z dostępem do repo może wywołać `lifecycle.decide` z ręcznie zbudowanym `ApprovalEvidence`.

**Problem B1 (WNIOSKOWANIE, wysoka pewność): „rdzeń zapisuje tylko seedy” jest spełnione nominalnie.**
- Funkcja `cykl()` leży w pakiecie `matylda_rdzen`. W jednym wywołaniu uruchamia `prototyp`, a zaraz potem, automatycznie i bez udziału człowieka, robi przejścia INCUBATOR → EXPLORATION → WORKING, preflight, benchmark i recenzję.
- „Prowadzący” to tu ten sam proces i ten sam pakiet co rdzeń. Rozdział ról istnieje w docstringu, nie w wykonaniu.
- Moduł przeczy też własnemu wcześniejszemu kontraktowi z `praxis_benchmark.py`:
  - nagłówek modułu: „`artefakt_z_seeda` daje tylko propozycję artefaktu, którą **człowiek (operator Praxis) może przyjąć** przy przejściu do WORKING”;
  - docstring `artefakt_z_seeda`: „przejście SEED → WORKING należy do protokołu Praxis **i człowieka**”.
- Raport przyznaje to tylko w „Ograniczeniach” („ADR 0007 … tego wprost nie przewiduje”). W punktach 1–2 przedstawia zgodność jako fakt.
- To jest dokładnie przypadek z testu falsyfikującego ADR 0007, czyli zapis, który nie ma jasnego właściciela. ADR wymaga dla takiego przypadku osobnej decyzji, a nie interpretacji w kodzie.

**Problem B2 (WYNIK z kodu): niezmiennik 4 („recenzent dostaje artefakt i benchmark, nie prywatne uzasadnienie autora”).**
- `RecenzentRdzenia(wpisy)` dostaje w konstruktorze pamięć czuwania autora i z niej (`self._pamiec`) wyprowadza gałąź REDUNDANT.
- Ta sama informacja jest już w porcie. Według ADR 0005 `existing_solution_search` = „wynik wynikania z wiedzy”, a `kontrakt()` wpisuje tam `Pamięć czuwania rdzenia przed benchmarkiem: WYNIKA_Z_WIEDZY`. Jest też w `artifact.evidence_for`.
- Praktycznie nic nie wycieka. Formalnie jednak gałąź REDUNDANT nie spełnia warunku ADR 0005 „przez `HostileReviewer` bez dopowiedzeń”. Poprawka jest trywialna (zob. B2 niżej).

**`decyduj`: szczelność formalna tak, świadoma zgoda nie (B3, WYNIK z przebiegów na kopii).**
- `pytaj` pokazuje tylko `decision`, `artifact_id`, `artifact_version` i `rationale`. `DecisionRequest` nie niesie `reason_code`, a `decyduj` nie dopowiada tezy, werdyktu benchmarku, rekomendacji recenzji ani propozycji z kolejki.
- Na kopii zatwierdziłem `REJECT --powod REDUNDANT` dla tezy OBALONEJ. Prompt nie pokazał ani „REDUNDANT”, ani „OBALONA”.
  Skutek: obalona teza trafia na cmentarz jako `OPERATIONAL_RETIREMENT` zamiast `EPISTEMIC_NEGATIVE`. Nie blokuje więc preflightu w kolejnych cyklach. To odwrotność niezmiennika 9, a człowiek nie miał szansy tego zauważyć.
- `echo tak | python -m matylda_rdzen.cykl_praxis decyduj ...` zapisuje decyzję (WYNIK), więc skrypt może „być człowiekiem”. Praxis ma silniejszy mechanizm, jednorazowy `ApprovalBoundary` związany z rewizją, którego moduł nie używa.
- Kolejność walidacji: `REJECT` bez `--powod` najpierw pyta o „tak”, a dopiero potem odmawia (`ProtocolViolation: REJECT requires a typed reason`). Człowiek zatwierdza decyzję, która i tak nie przejdzie.
- Przy EOF na stdin pojawia się nieobsłużony `EOFError`. System domyka się bezpiecznie (nic nie zapisuje), ale komunikat jest brzydki.

## 2. Poprawność

- **`odczytaj_werdykt`: WYNIK, poprawne.** Regex jest ścisły i zakotwiczony. Funkcja sprawdza spójność OBALONA ⇔ `kontrprzyklad ≥ 0` i rzuca `ValueError` przy braku albo obcięciu linii.
  Werdykty odczytane z `benchmark_results` w obu magazynach zgadzają się 1:1 z `cykl.json` (43/43 i 58/58), podobnie rekomendacje recenzji.
- **Kolejność reguł recenzenta: WYNIK, nie ukrywa tez obalonych.** OBALONA jest sprawdzana przed pamięcią, a `propozycja_decyzji` daje REDUNDANT tylko przy `NIEOBALONA` i `WYNIKA_Z_WIEDZY`.
  Teza obalona z etykietą WYNIKA_Z_WIEDZY dostałaby REJECT/FALSIFIED. W danych żadna teza nie łączy tych dwóch etykiet: wszystkie 3 + 3 przypadki WYNIKA_Z_WIEDZY są NIEOBALONE.
- **Uzasadnienie REDUNDANT: WNIOSKOWANIE, logicznie trafne w obrębie W_H.**
  - `Pamiec.wynika` to domknięcie przechodnie wyłącznie krawędzi SKONTROWANA, a każda z nich jest wyczerpująco sprawdzona na tym samym W_H, co benchmark (ten sam `zbuduj_swiat`).
  - Implikacja na skończonym W_H to inkluzja zbiorów, więc jest przechodnia. Wniosek redundantny jest więc w zakresie prawdziwy, a nie wątpliwy.
  - Dwa zastrzeżenia (Z6). Po pierwsze, wiedza, z której teza „wynika”, żyje w pamięci rdzenia, a nie w rekordach Praxis, więc REJECT/REDUNDANT odsyła tezę na cmentarz z uzasadnieniem spoza protokołu.
    Po drugie, tekst recenzji „Obalenie którejkolwiek krawędzi łańcucha przywróciłoby tezę do pracy” jest logicznie błędny: obalenie przesłanki poza W_H nie obala wniosku, a w W_H przesłanki obalić się nie da. Nie istnieje też mechanizm takiego przywrócenia.
- **Typy Praxis: WYNIK, zgodne.**
  - `REJECT` zawsze ma `RejectionReason` (FALSIFIED, REDUNDANT albo UNTESTABLE).
  - FALSIFIED należy do `EPISTEMIC_NEGATIVE_REASONS`. REDUNDANT i UNTESTABLE dają `OPERATIONAL_RETIREMENT`, zgodnie z niezmiennikiem 9.
  - Propozycje WAIT i PUBLISH nie występują. CLI przekazuje `reentry_condition` i `review_date`, ale nie przekazuje `publication_target`, więc PUBLISH przez CLI zawsze skończy się `ProtocolViolation` (zgodnie z zamiarem, ale do udokumentowania).
  - PUSTO → REJECT/UNTESTABLE da się obronić (OUT_OF_SCOPE też by pasowało). Ta gałąź nie jest jednak nigdzie wykonana, bo 0 przypadków w danych i 0 w testach.
- **Obsługa błędów (Z1).**
  - `except (ProtocolViolation, ValueError)` jest redundantne, bo `ProtocolViolation ⊂ ValueError`. Jest też za szerokie.
  - Pod etykietą `ODMOWA_PROTOKOLU` lądują trzy różne rzeczy: odmowa dostawcy (`_rozbierz`, np. A ⇒ A, obcy świat), uszkodzona linia werdyktu (`odczytaj_werdykt` w recenzencie) i dowolny `ValueError` z błędu programistycznego.
  - System domyka się bezpiecznie, bo nic nie jest zapisywane z pominięciem protokołu, ale diagnoza jest zamazana.
  - `ConcurrencyConflict` (RuntimeError) i `KeyError` nie są łapane. Przerywają cały `cykl()` w połowie: rekordy w DB są częściowo przesunięte, a `cykl.json` i `KOLEJKA_DECYZJI.md` nie powstają.
  - Brak sprawdzenia, że `wpis` odpowiada rekordowi `rekord_id`, np. że `title` zaczyna się od `a ⇒ b` (Z3). Test negatywnej pamięci sam to pokazuje: podaje seed „powrót obalonej tezy” z obcym wpisem, a protokół to przyjmuje.

## 3. Liczby i poziomy pewności w raporcie

**Tabela: WYNIK, zgodna z plikami.**

| | seedy | do decyzji | NIEOBALONA / OBALONA | REJECT (FALS. / RED.) / TEST | decyzje |
|---|---|---|---|---|---|
| laczna_3, `cykl.json` | 43 | 43 | 36 / 7 | 10 (7 / 3) / 33 | 0 |
| laczna_4S, `cykl.json` | 58 | 58 | 28 / 30 | 33 (30 / 3) / 25 | 0 |

- Ponowne uruchomienie `cykl('łączna', 3|'4S', 0)` w `/tmp` daje identyczny zbiór (teza, werdykt, rekomendacja, propozycja) oraz te same `seedy`, `werdykty`, `rekomendacje`, `wywolania_rdzenia` i `intuicja` (WYNIK).
  Przebiegi są odtwarzalne semantycznie. Bajty SQLite się różnią, bo identyfikatory i znaczniki czasu są losowe.
- Zdanie „3 NIEROZSTRZYGNIĘTE obalone, 3 WYNIKA_Z_WIEDZY nieobalone, brak sprzeczności z pamięcią” jest WYNIKIEM.
  W 4S jest podobnie (15 NIEROZSTRZYGNIĘTYCH obalonych, 3 WYNIKA_Z_WIEDZY nieobalone, 0 sprzeczności), ale raport tego nie podaje.
  ADR 0005 nazywał tę samą obserwację „obserwacją, nie wynikiem”, a raport nazywa ją WYNIKIEM. Etykieta da się obronić jako fakt o tym przebiegu, ale warto ujednolicić.
- Raport pomija fakt istotny dla tezy o wąskim gardle: **4/43 (rząd 3) i 15/58 (4S) seedów było już OBALONYCH w pamięci czuwania** przed benchmarkiem.
  Rdzeń kieruje więc do kolejki człowieka tezy, których status sam zna. Część „wąskiego gardła” wynika z przyjętego projektu, a nie z natury protokołu (WNIOSKOWANIE).
- „Wiele z nich to trywialne konsekwencje literałów” to twierdzenie bez liczby, umieszczone w sekcji WYNIK. Należy je policzyć albo oznaczyć jako WNIOSKOWANIE.

**Drugi cykl (duplikaty, 37/42): WYNIK, odtworzony dokładnie.**
- Kopia `laczna_3` → `cykl('łączna', 3, 1, kopia)` daje 42 seedy, 37 zatrzymanych w PREFLIGHT z jedynym problemem `active_duplicate:claim`, 5 doszło do decyzji (werdykty 3 NIEOBALONA i 2 OBALONA, rekomendacje 3 REJECT i 2 TEST).
- Po przebiegu magazyn ma 85 rekordów, wszystkie `working`, w tym 37 z niezaliczonym ostatnim preflightem. Twierdzenie „nikt ich nie sprząta” to WYNIK.
- Wniosek raportu, że to sprawa dla ADR, a nie bocznej furtki, jest trafny (WNIOSKOWANIE). Dla zatrzymanych rekordów nie istnieje żadne przejście protokołu: `decide` wymaga recenzji, a benchmark wymaga zaliczonego preflightu.
- HIPOTEZA, niesprawdzona: po decyzji REJECT/REDUNDANT na oryginale (CEMETERY, pamięć operacyjna) ponowny `run_preflight` na „zombie” by przeszedł, więc teza redundantna mogłaby wrócić do pracy tylnymi drzwiami.
- Uwaga: przebieg nie jest zapisany i raport nie podaje komendy do jego odtworzenia. Co gorsza, uruchomienie go w tym samym katalogu `--wyj` **nadpisuje** `przebudzenie.json`, `cykl.json` i `KOLEJKA_DECYZJI.md` pierwszego cyklu (Z5).

## 4. Testy

- `cd rdzen && PYTHONPATH=.:/home/user/Matylda-praxis/src python3 -m pytest -q` daje 55 passed i 1 skipped (`torch`, `test_rdzen.py:167`), czas ok. 42 s.
  `tests/test_cykl_praxis.py` daje 4/4 passed (WYNIK). Uwaga: przy braku `matylda_praxis` cały plik po cichu się pomija (`skipif`). Tutaj pakiet jest dostępny, więc testy rzeczywiście się wykonały.
- `test_wszystkie_seedy_dochodza_do_decyzji_i_zadna_nie_jest_zapisana` sprawdza to, co deklaruje: stan, ostatnie zdarzenie, brak `DecisionMemo` i integralność. Jest dobry.
- `test_recenzja_zgodna_z_werdyktem_i_pamiecia` jest słaby.
  - Nie sprawdza, że REDUNDANT pojawia się **tylko** przy WYNIKA_Z_WIEDZY w pamięci, ani że teza OBALONA z WYNIKA_Z_WIEDZY daje FALSIFIED. To kluczowa własność „nie ukrywa obalonych”.
  - Zakodowany w nim niezmiennik `(REJECT) == (powod == REDUNDANT)` dla nie-OBALONYCH jest **fałszywy dla PUSTO** (REJECT/UNTESTABLE). Test przechodzi tylko dlatego, że w fiksturze nie ma przypadku PUSTO.
  - Brakują jednostkowe testy 4 gałęzi `RecenzentRdzenia` na syntetycznych `ReviewRequest`.
- `test_bez_zgody_czlowieka_praxis_odmawia` testuje `CallbackHumanApproval(lambda: False)`, a nie domyślną ścieżkę `pytaj`: odpowiedź inna niż „tak”, EOF, wielkość liter.
  Nie sprawdza też, że po odmowie rekord jest niezmieniony (rewizja, brak memo).
- `test_negatywna_pamiec_blokuje_obalona_teze_w_kolejnym_cyklu` sprawdza właściwy kod (`negative_memory_match`, a nie `active_duplicate`, bo oryginał jest w CEMETERY), więc w swoim zakresie jest rzetelny.
  Nazwa przesadza: to nie jest „kolejny cykl”, tylko ręcznie zbudowany seed z obcym tytułem i bezpośrednie wywołanie `prowadz`.
  Brakuje testu odwrotnego: REJECT/REDUNDANT i UNTESTABLE **nie** trafiają do negatywnej pamięci (niezmiennik 9).

## 5. Magazyny SQLite w `wyniki/` i inne ryzyka

- Byłyby to pierwsze pliki binarne w `wyniki/`, bo `git ls-files` nie pokazuje żadnego `*.sqlite*` (WYNIK). Mają łącznie ok. 760 KB, a ich bajty są niedeterministyczne (losowe id i czasy).
  Wartość dowodowa jest umiarkowana: odtwarzają się semantycznie, a `cykl.json` zawiera wszystkie liczby.
- Największe ryzyko (WNIOSKOWANIE): `KOLEJKA_DECYZJI.md` każe wywołać `decyduj --magazyn .../praxis.sqlite3` na pliku pokazowym.
  Prawdziwa decyzja człowieka zmieniłaby zacommitowany artefakt (oraz utworzyła `-wal` i `-shm`, bo baza jest w trybie WAL). Przebieg pokazowy zmieszałby się wtedy z decyzjami badawczymi.
- Dokumentacja jest nieaktualna: `praxis_benchmark.py` nadal nazywa ADR 0005 i ADR 0007 „propozycją”, choć oba są przyjęte 29.11.
- `decyzje_zapisane` liczy decyzje w całym magazynie, a nie w tym cyklu. Przy wielu cyklach na jednym magazynie ta liczba będzie myląca.

## Lista poprawek

**B — blokujące**

- **B1.** Rozstrzygnąć status automatycznego „prowadzącego” względem ADR 0007:
  - albo krótka decyzja Michała / dopisek do ADR 0007, że automatyczne przejścia SEED → WORKING, preflight, benchmark i recenzja wykonywane przez klienta po stronie operatora są dozwolone;
  - albo rozdzielenie wykonania: `cykl` kończy się na seedach, a `prowadz` jest osobną komendą uruchamianą przez operatora.
  
  Ujednolicić docstringi `praxis_benchmark.py` z `cykl_praxis.py`. W raporcie przenieść to z „Ograniczeń” do statusu zgodności.
- **B2.** `RecenzentRdzenia` ma brać informację o WYNIKA_Z_WIEDZY z `request.benchmark.existing_solution_search` (kontrakt ADR 0005), a nie z `wpisy` autora. Usunąć `wpisy` z konstruktora.
- **B3.** Przed `input()` w `decyduj` pokazać człowiekowi tezę (`artifact.claim`), `reason_code`, werdykt benchmarku, rekomendację recenzji i propozycję z kolejki.
  Wyraźnie ostrzec przy rozbieżności z propozycją, zwłaszcza przy REDUNDANT, UNTESTABLE i innych powodach nie-epistemicznych dla tezy OBALONEJ.
  Walidować typ i powód (REJECT ⇒ powód, WAIT ⇒ warunek i data) **przed** pytaniem o zgodę.

**Z — zalecenia**

- **Z1.** Rozdzielić łapane wyjątki na trzy przypadki: `ProtocolViolation` → `ODMOWA_PROTOKOLU`, odmowa dostawcy → `ODMOWA_BENCHMARKU`, uszkodzony werdykt → `BLAD_WERDYKTU`.
  Nie łapać ogólnego `ValueError`. Przy `ConcurrencyConflict` zapisać częściowy `cykl.json`.
- **Z2.** Testy:
  - jednostkowe dla 4 gałęzi recenzenta, w tym OBALONA + WYNIKA_Z_WIEDZY → FALSIFIED oraz PUSTO;
  - poprawić niezmiennik w `test_recenzja_*` dla PUSTO;
  - `decyduj` z monkeypatchowanym `input` („nie”, EOF);
  - niezmieniony rekord po odmowie;
  - REDUNDANT i UNTESTABLE nie blokują preflightu;
  - test negatywnej pamięci przez prawdziwy drugi `cykl` na tym samym magazynie albo zmiana jego nazwy.
- **Z3.** W `prowadz` sprawdzać, że `repo.get(rekord_id).title` odpowiada `wpis` (teza `a ⇒ b`).
- **Z4.** Użyć `ReferenceApplication.advance/preflight` (albo dodać przejścia do serwisu w Praxis w osobnym ADR) zamiast powielać `negatywna_pamiec`.
- **Z5.** Raport:
  - podać rozbicie 4S (30 FALSIFIED + 3 REDUNDANT);
  - podać brak sprzeczności z pamięcią także w 4S;
  - podać, że 4/43 i 15/58 seedów było już OBALONYCH w pamięci czuwania;
  - policzyć „trywialne” tezy;
  - podać komendę odtworzenia drugiego cyklu na kopii.
  
  W kodzie: nie nadpisywać plików poprzedniego cyklu w tym samym `--wyj`, np. dodać sufiks ziarna.
- **Z6.** Poprawić tekst recenzji REDUNDANT, czyli usunąć zdanie o „przywróceniu po obaleniu krawędzi”. Zapisać w artefakcie albo benchmarku listę krawędzi łańcucha, żeby uzasadnienie redundancji było w Praxis.
- **Z7.** Magazyny SQLite są do przyjęcia jako artefakt pokazowy tylko z ochroną: w `KOLEJKA_DECYZJI.md` napisać „decyduj na KOPII” albo odmawiać w `decyduj` dla ścieżek pod `wyniki/`. Dodać `*.sqlite3-wal` i `*.sqlite3-shm` do `.gitignore`.
  Alternatywa: nie commitować baz i polegać na deterministycznym `cykl.json` oraz komendzie regeneracji.
- **Z8.** Zaktualizować statusy ADR w docstringu `praxis_benchmark.py`.
- **Z9.** Rozważyć `ApprovalBoundary` z Praxis (jednorazowy, związany z rewizją) i sprawdzenie `sys.stdin.isatty()` w `decyduj`, żeby skrypt nie mógł „podpisać” decyzji przez potok.
- **Z10.** Zarejestrować (do ADR po B1) problem rekordów „zombie” po `active_duplicate`, w tym HIPOTEZĘ o powrocie tezy redundantnej przez ponowny preflight.
  Rozważyć deduplikację po stronie rdzenia przed `HypothesisRecord.seed`, czyli przed zapisem i bez furtki.
