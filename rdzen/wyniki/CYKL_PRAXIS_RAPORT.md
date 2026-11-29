# Pełny cykl badacza: rdzeń → Praxis (29.11)

Moduł: `matylda_rdzen/cykl_praxis.py` (komendy `zasiej` / `prowadz` / `decyduj`), testy `tests/test_cykl_praxis.py`.
Recenzja: `wyniki/CYKL_PRAXIS_RECENZJA.md` (werdykt „gotowe po poprawkach”; B1–B3 i zalecenia wprowadzone, zob. niżej). Przebiegi pokazowe: `wyniki/cykl_praxis/laczna_3`, `wyniki/cykl_praxis/laczna_4S`
(H = łączna, ziarno deweloperskie 0, protokół S-1b, domyślna intuicja). Magazyny SQLite nie są w repozytorium; odtwarza je `zasiej` + `prowadz` z tymi samymi parametrami. To jest przebieg pokazowy integracji, nie eksperyment: bez prerejestracji i bez wniosków o intuicji.

## Co robi cykl

1. Rdzeń (komenda `zasiej`: czuwanie → sen → przebudzenie, `prototyp`) zapisuje przeczucia w Praxis wyłącznie jako SEED (ADR 0007).
2. Prowadzący (osobna komenda `prowadz`, uruchamiana przez operatora; rdzeń jej nie wywołuje) przesuwa każdy seed wyłącznie funkcjami protokołu, zawsze z `expected_revision`:
   SEED → INCUBATOR → EXPLORATION → WORKING (artefakt z `artefakt_z_seeda`) → preflight (duplikaty i negatywna pamięć Praxis)
   → benchmark (weryfikator rdzenia, ADR 0005) → recenzja.
3. Recenzent `RecenzentRdzenia` jest **deterministyczny**: działa na regułach, a nie jest modelem. Widzi tylko artefakt i benchmark (niezmiennik 4), a stan pamięci czuwania czyta z pola benchmarku. Test recenzenta-modelu jest odłożony (ADR 0006).
   OBALONA → REJECT. Implikacja pusta → REJECT. Teza wynikająca z już zapisanej wiedzy → REJECT (redundantna). Teza nieobalona w zakresie → TEST.
4. Cykl zatrzymuje się przed `decide`. `KOLEJKA_DECYZJI.md` zawiera tylko propozycje. Decyzję zapisuje wyłącznie komenda `decyduj` przez `CallbackHumanApproval`. Komenda pokazuje tezę, werdykt i rekomendację, wymaga terminala (potok jest odrzucany) i przepisania słowa decyzji. Decyzja sprzeczna z werdyktem, np. REJECT/REDUNDANT dla tezy obalonej, jest odrzucana przed pytaniem, bo ominęłaby negatywną pamięć. Bez potwierdzenia Praxis odmawia (ApprovalDenied).
5. Decyzja REJECT/FALSIFIED trafia do negatywnej pamięci Praxis. W kolejnym cyklu preflight blokuje powrót tej tezy (test `test_negatywna_pamiec_blokuje_obalona_teze_w_kolejnym_cyklu`).

## Wyniki przebiegów pokazowych

| świat | intuicja | seedy | doszło do decyzji | werdykty weryfikatora | rekomendacje recenzji | zapisane decyzje |
|---|---|---|---|---|---|---|
| łączna, rząd 3 | prz_sym[FE] | 43 | 43 | 36 nieobalonych w zakresie, 7 obalonych | 10 REJECT (7 obalonych, 3 redundantne), 33 TEST | 0 |
| łączna, 4S | prz_sym[FE] | 58 | 58 | 28 nieobalonych w zakresie, 30 obalonych | 33 REJECT, 25 TEST | 0 |

- **WYNIK:** wszystkie seedy przeszły protokół Praxis bez żadnej odmowy protokołu. Integralność SQLite jest „ok”, a żadna decyzja nie została zapisana bez człowieka.
- **WYNIK:** część seedów rdzeń znał już jako obalone w pamięci czuwania: 4/43 w rzędzie 3 i 15/58 w 4S. To dodatkowy, zbędny koszt kolejki (filtr przed zapisem seeda).
- **WYNIK:** w rzędzie 3 werdykt benchmarku nigdzie nie przeczy pamięci czuwania. 3 przeczucia NIEROZSTRZYGNIĘTE w pamięci benchmark obalił, a 3 oznaczone jako WYNIKA_Z_WIEDZY są nieobalone w zakresie.

## Gdzie protokół się zacina (WYNIK z przebiegów, wnioski to WNIOSKOWANIE)

1. **Wąskie gardło człowieka.** Jeden cykl daje 43–58 decyzji do podjęcia, z czego 25–33 to TEST. Wiele z nich to trywialne konsekwencje literałów,
   np. „xy=y ⇒ 2·1=1”. WNIOSKOWANIE: bez filtra ważności albo decyzji zbiorczych (np. jedna decyzja na klasę tez) człowiek stanie się wąskim gardłem cyklu.
2. **Duplikaty między cyklami.** Drugi cykl na tym samym magazynie (ziarno 1, przebieg diagnostyczny, niezapisany) dał 42 seedy. 37 z nich zatrzymał preflight jako `active_duplicate`,
   bo te same tezy wciąż czekają na decyzję. Do decyzji doszło 5. Zatrzymane rekordy zostają w WORKING z niezaliczonym preflightem i nikt ich nie sprząta.
   WNIOSKOWANIE: przed zapisem seeda potrzebna jest deduplikacja po stronie rdzenia albo decyzja, co robić z takimi rekordami. To pytanie dla ADR, nie boczna furtka (ADR 0007).
3. **TEST nie ma dalszej drogi.** Decyzja TEST zostawia rekord w WORKING, ale żaden mechanizm nie wykonuje „testu poza zakresem” (inny rząd, dowód).
   HIPOTEZA: naturalnym następnym testem dla tez nieobalonych w rzędzie 3 jest weryfikacja na U4S, a dla tez z rzędu 4 dowodnik z benchmarku GSI (twee).

## Filtr przed seedem (decyzja Michała 29.11, dopisek do ADR 0007)

`zasiej` pomija przed zapisem seedy z trzech grup: tezy już obalone w czuwaniu (ZNANA_OBALONA), tezy z negatywnej pamięci Praxis (NEGATYWNA_PAMIEC)
i duplikaty tez, które czekają w magazynie (DUPLIKAT). Odfiltrowane zostają zapisane z powodem w `przebudzenie.json`. Tez redundantnych filtr nie pomija, bo o nich decyduje człowiek.

| przebieg | seedy przed filtrem | po filtrze | odfiltrowane | doszło do decyzji |
|---|---|---|---|---|
| łączna, rząd 3, ziarno 0 | 43 | 39 | 4 znane obalone | 39 |
| łączna, 4S, ziarno 0 | 58 | 43 | 15 znanych obalonych | 43 |
| drugi cykl na magazynie rzędu 3, ziarno 1 (diagnostyka, niezapisana) | 42 | 4 | 3 znane obalone, 35 duplikatów | 4 (wcześniej 5 z 42, a 37 utykało w WORKING) |

- **WYNIK:** filtr usuwa zbędne pozycje z kolejki (4–15 na cykl) i zatrzymuje duplikaty u źródła. Dzięki temu w magazynie nie zostają rekordy z niezaliczonym preflightem.
- **WYNIK:** wąskie gardło zostaje: 25–33 decyzji TEST na cykl. Filtr nie rozwiązuje problemu trywialnych tez nieobalonych w zakresie. To osobny krok, np. decyzje zbiorcze albo filtr ważności.
- `prowadz` jest idempotentne (uwaga Codex): wznawia od bieżącego etapu i nie dubluje benchmarków ani recenzji.

## Ograniczenia

- Recenzent jest regułowy, więc etap „hostile review” to spełnienie kontraktu portu, a nie niezależny osąd.
- Jedno prawo, jedno ziarno. To przebieg pokazowy, a liczby nie są wynikiem o intuicji.
- Prowadzący wykonuje przejścia SEED → WORKING → recenzja bez człowieka, w roli operatora. ADR 0007 tego wprost nie przewiduje: recenzja (B1) uznała to za zgodność „tylko z nazwy”. Rozdzieliłem to na osobne komendy. Michał zdecydował 29.11, że automatyczne prowadzenie jest dozwolone najwyżej do recenzji, a decyzja zawsze należy do człowieka. Do tego doszedł filtr przed seedem. Dopisek do ADR 0007 jest w Matylda-praxis.

## Test poza zakresem i decyzje zbiorcze (wybór Michała 29.11, wariant 2)

Artefakt tezy z rzędu 3 deklaruje w `scope` drugi zakres, U4S (`praxis_benchmark.POZA_ZAKRESEM`). Benchmark sprawdza oba zakresy.
Werdykt łączny to OBALONA, gdy kontrprzykład jest w którymkolwiek, a PUSTO_SPELNIONA tylko wtedy, gdy A jest puste w obu. Tezy z propozycją TEST człowiek zatwierdza
jedną zgodą na grupę z tą samą przesłanką A (`decyduj-zbiorczo`). Widzi pełną listę i przepisuje „TEST <liczba>”. Każdy rekord dostaje własną notatkę decyzji (kanał `cli-zbiorczo`).
REJECT zostaje pojedynczy, bo trafia do negatywnej pamięci. Przebiegi: łączna, ziarno 0, te same seedy co wyżej.

| przebieg | rekordów | REJECT | TEST | grup TEST | decyzji człowieka (było → jest) |
|---|---|---|---|---|---|
| rząd 3 + test na U4S | 39 | 9 (3 obalone w rzędzie 3, 6 dopiero w U4S) | 30 | 6 | 39 → 15 |
| 4S (bez testu poza zakresem) | 43 | 18 | 25 | 18 | 43 → 36 |

- **WYNIK:** test na U4S obalił 6 tez nieobalonych w rzędzie 3. 4 z nich miały wcześniej propozycję TEST, a 2 REJECT/REDUNDANT. Wszystkie idą teraz do REJECT/FALSIFIED z kontrprzykładem rzędu 4.
- Redundancja liczona z pamięci rzędu 3 nie obowiązuje, gdy artefakt deklaruje U4S (recenzja, pkt 1): jedyny łańcuch dla „unipotentna xx=yy ⇒ medialna”
  szedł przez krawędź obaloną w U4S. Ta teza idzie teraz do TEST, stąd 30 zamiast 29.
- **WYNIK NEGATYWNY (ograniczenie testu):** z 30 tez TEST tylko 8 przeżyło test na U4S nietrywialnie (przesłanki: quasigrupa, lewo- i prawo-skracalna). Dla pozostałych 22 (przesłanki xy=x i xy=y)
  A jest w U4S puste. Próbka ma 3294 z 3492 etykietowanych półgrup rzędu 4 i nie zawiera żadnej z xy=x ani z xy=y (sprawdził recenzent), więc dla nich test poza zakresem nic nie mówi. To nie jest wzmocnienie tezy, a kolejka pokazuje to przy każdej z nich.
- **WYNIK:** grupowanie zmniejsza liczbę decyzji w rzędzie 3 z 39 do 15. Na U4S zmniejsza ją z 43 do 36, bo przesłanki są tam rozproszone (18 różnych na 25 tez TEST).
- Zabezpieczenia po recenzji: rekord rzędu 3 bez wykonanego testu U4S nie wchodzi do decyzji zbiorczej; zgoda podana z kodu ma kanał `programowy-zbiorczo`,
  odróżnialny od terminala (`cli-zbiorczo`); notatka decyzji zawiera skrót sha256 listy id; częściowa porażka nie gubi raportu. Recenzja: `CYKL_PRAXIS_RECENZJA_WARIANT2.md`.
- **WNIOSKOWANIE:** literały a·b=c są w rzędzie 4 czytane jako to samo zdanie o etykietach {0,…,n−1}. Zapisuje to założenie artefaktu.
- **HIPOTEZA:** test poza zakresem dla przesłanek zdegenerowanych (xy=x, xy=y) wymaga pełnego rzędu 4 dla H = łączna (3492 półgrupy, do przejrzenia w całości) albo uniwersum z dosianymi modelami praw, a nie samej próbki U4S. Dla tez z U4S dalszą drogą byłby dowodnik (twee).

## Pełny rząd 4 dla łącznej (prośba Michała 29.11)

`uniwersum4l.py` wylicza z nawrotami WSZYSTKIE łączne magmy rzędu 4. Jest ich 3492, czyli tyle, ile podaje OEIS A023814. Test sprawdza też 188 klas izomorfizmu (A027851) i domknięcie na przenumerowania. Hash uniwersum: sha256:765a8d18….
Dla H zawierającego łączność drugim zakresem tezy z rzędu 3 jest teraz pełny rząd 4 (`poza_domyslne`, rząd „4L”) zamiast próbki U4S. Dla innych H zostaje U4S. `swiat.py` się nie zmienia, więc hashe zamrożonych runnerów zostają nietknięte.

| przebieg | REJECT | TEST | TEST z pustym testem poza zakresem | decyzji człowieka |
|---|---|---|---|---|
| rząd 3 + U4S (poprzednio) | 9 | 30 | 22 | 15 |
| rząd 3 + pełny rząd 4 | 9 | 30 | 0 | 15 |

- **WYNIK:** pełny rząd 4 nie obala żadnej nowej tezy. Obalonych jest tych samych 6 co na U4S, a wszystkie 30 tez TEST przeżywa wyczerpujące sprawdzenie w rzędach 3 i 4.
- **WYNIK:** test nie jest już pusty dla żadnej tezy. Dla xy=x i xy=y rząd 4 ma jednak dokładnie po jednym modelu (pasmo zer lewo- lub prawostronnych). Te 22 tezy wynikają bezpośrednio z przesłanki, np. xy=y ⇒ 2·1=1 (podstawienie) albo xy=y ⇒ lewo-skracalna. WNIOSKOWANIE (recenzent sprawdził każdą ręcznie): są prawdziwe dla każdego rzędu n ≥ 3. To kandydaci do automatycznego dowodu, a nie do decyzji TEST.
- **WNIOSKOWANIE (ograniczenie, wiedza spoza systemu):** wyczerpujące sprawdzenie rzędów 3 i 4 nie jest dowodem. Pozostałe 8 tez TEST wygląda tak:
  - **fałszywe w rzędzie 6, kontrprzykład S3 (3 tezy):** „quasigrupa ⇒ komutatywna” (grupa łączna jest abelowa tylko dla rzędu ≤ 5) oraz „lewo-skracalna ⇒ medialna” i „prawo-skracalna ⇒ medialna” (grupa jest skracalna, a grupa medialna jest abelowa).
    Te trzy człowiek powinien wyłączyć z decyzji zbiorczej (`--pomin`) i odrzucić pojedynczo. System tego nie wykryje, dopóki nie sprawdza rzędu 6.
  - **prawdziwe ogólnie (4 tezy):** „quasigrupa ⇒ lewo-/prawo-skracalna” (z definicji), „quasigrupa ⇒ ma neutralny” (grupy skończone) i „lewo-skracalna ⇒ ma lewy neutralny” (półgrupy skończone).
  - **status nieznany (1 teza):** „unipotentna xx=yy ⇒ medialna”. Recenzent nie znalazł kontrprzykładu w rzędach 4–6.
  - WNIOSKOWANIE: dla tez o grupach i skracalności rząd 4 jest za mały, więc „przeżyła rzędy 3 i 4” jest tu słabym świadectwem.

## Grupy rzędu 5 i 6 jako dodatkowy zakres (decyzja Michała 29.11, „Ruszaj”)

`uniwersum_grupy.py` zawiera wszystkie etykietowane grupy rzędu 5 (Z5: 30 tablic) i rzędu 6 (Z6 i S3: 480 tablic), zgodnie z OEIS A034383.
Że innych grup tych rzędów nie ma, to klasyfikacja, czyli wiedza spoza systemu. Każda tablica jest sprawdzana jako grupa, a hashe są zamrożone.
Tezy z rzędu 3 dla H z łącznością mają teraz trzy zakresy dodatkowe: 4L, G5 i G6. Benchmark obsługuje dowolną liczbę zakresów, a linia maszynowa ma powtarzalną część `;poza=…` i dalej czyta stare formaty.
ZAKRES: G5 i G6 to tylko grupy. Obalenie w nich jest ostateczne, ale brak kontrprzykładu nic nie mówi o niegrupach rzędu 5–6.

| przebieg (łączna, rząd 3, ziarno 0) | REJECT | TEST | grup TEST | decyzji człowieka |
|---|---|---|---|---|
| + 4L | 9 | 30 | 6 | 15 |
| + 4L, G5, G6 | 12 | 27 | 5 | 17 |

- **WYNIK:** rdzeń sam obala trzy tezy fałszywe w rzędzie 6. Są to „quasigrupa ⇒ komutatywna”, „lewo-skracalna ⇒ medialna” i „prawo-skracalna ⇒ medialna”, z kontrprzykładem S3 w G6. Idą teraz do REJECT/FALSIFIED z kontrprzykładem, a nie do zbiorczego TEST.
- **WYNIK:** liczba decyzji człowieka rośnie z 15 do 17, bo REJECT pozostaje pojedynczy (3 nowe REJECT, o 1 grupę TEST mniej). Zysk jest epistemiczny, a nie w liczbie decyzji.
- **WYNIK:** z 27 tez TEST 22 (xy=x, xy=y) i 1 (unipotentna xx=yy ⇒ medialna) mają w grupach A puste. Dla nich G5/G6 nic nie mówią; kolejka pokazuje to teraz osobno dla każdego zakresu (licznik 23). Pozostałe 4 przeżywają też grupy rzędu 5–6.
- **WNIOSKOWANIE (wiedza spoza systemu, nie wynik rdzenia):** te 4 są prawdziwe ogólnie, ale nie wszystkie są ciekawe. „quasigrupa ⇒ skracalna” jest tautologiczna, „quasigrupa ⇒ ma neutralny” wynika z tego, że niepusta łączna quasigrupa jest grupą, a „lewo-skracalna ⇒ ma lewy neutralny” jest prawdziwa dla skończonych półgrup. Grupy rzędu 5–6 nie mogą ich obalić z konstrukcji, więc ich przeżycie w G5/G6 nie jest dodatkowym świadectwem.
- **WNIOSKOWANIE:** zakresy G5/G6 dodawane są do wszystkich tez łącznej, a nie wybierane regułą „teza o grupach”. Dzięki temu nie ma heurystyki, która decydowałaby, co sprawdzać. Koszt to około 4000 tablic na tezę (3492 w 4L i 510 w G5/G6), w pokazowym przebiegu pomijalny czasowo.
- Kompletność G5/G6 sprawdza teraz także test w systemie: niezależne wyliczenie wszystkich łącznych kwadratów łacińskich rzędu 5 i 6 daje 30 i 480 tablic, identycznych z uniwersum.
- Odporność: linia maszynowa obcięta na granicy segmentu `;poza=…` jest odrzucana, bo zbiór zakresów w linii musi się równać zbiorowi znaczników w artefakcie (recenzja, test).
