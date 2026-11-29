# Recenzja niezależna: wariant 2 (test poza zakresem U4S + decyzje zbiorcze TEST), commit f6e7a44

Recenzent: osobny agent, bez dostępu do pamięci i raportów autora. Testy przeliczone, 6 obaleń w U4S sprawdzone własnym kodem
(łączność, A spełnione, B nie), liczby w `laczna_3/cykl.json` policzone ręcznie i zgodne.

## Ustalenia

BLOKUJĄCE: brak. Z CLI nie da się zapisać decyzji bez zgody człowieka, z potoku, dla rekordu spoza listy ani dla tezy obalonej, pustej lub redundantnej.

WAŻNE:
1. REDUNDANT liczony z pamięci rzędu 3 nie przenosi się na zakres z U4S: „unipotentna xx=yy ⇒ medialna” dostawała REJECT/REDUNDANT, choć jedyny łańcuch szedł przez krawędź „unipotentna ⇒ komutatywna” obaloną w U4S.
2. Pusty test U4S wygląda jak sprawdzenie: U4S ma 3294 z 3492 etykietowanych półgrup rzędu 4 (OEIS A023814), brak w nim półgrup zer lewo- i prawostronnych, więc dla 22 z 29 tez TEST (xy=x, xy=y) A jest puste. Teksty recenzji i kolejki tego nie mówiły wprost.
3. Test U4S zależy tylko od znacznika w `scope`: rekord bez niego (stary artefakt, REVISE) mógł wejść do zbiorczego TEST.
4. Zgoda podana z kodu (`potwierdz`) miała kanał `cli-zbiorczo`, nieodróżnialny od terminala; notatka nie zawierała listy id.
5. `ConcurrencyConflict` (RuntimeError) przerywał pętlę i gubił raport częściowy.

DROBNE: zgoda związana tylko z id (nie z wersją); tylko pierwszy znacznik `poza`; brak testu starego formatu linii; `kontrprzyklad_rzad` ustawiony przy braku kontrprzykładu.

## Odpowiedź autora (poprawki w kolejnym commicie)

1. Przyjęte: redundancja nie obowiązuje, gdy artefakt deklaruje test poza zakresem (recenzent, propozycja, grupa). Teza wraca do TEST (30 TEST, 9 REJECT).
2. Przyjęte: recenzja, `decyduj`, `decyduj-zbiorczo` i kolejka mówią wprost „A puste w próbce, test poza zakresem nic nie mówi”; licznik `TEST_z_pustym_testem_poza` (22); opis zakresu U4S ostrzega o brakujących modelach.
3. Przyjęte: rekord rzędu z wpisem w `POZA_ZAKRESEM` bez wykonanego testu w tym zakresie nie wchodzi do grupy (test).
4. Przyjęte: kanał `programowy`/`programowy-zbiorczo` dla zgody z kodu; skrót sha256 listy id w uzasadnieniu każdej notatki.
5. Przyjęte: każdy wyjątek rekordu trafia do `bledy`, pętla idzie dalej.
Drobne: więcej niż jeden znacznik `poza` → odmowa benchmarku; test starego formatu linii dodany; `kontrprzyklad_rzad` = None bez kontrprzykładu.
Nieprzyjęte (świadomie): wiązanie zgody z wersją artefaktu. `decide` zapisuje i tak notatkę dla bieżącej wersji, a `sprawdz_zgodnosc` jest wołane ponownie przy każdym zapisie. Pozostaje ryzyko wyścigu z REVISE między listą a zapisem.

# Recenzja niezależna: pełny rząd 4 dla łącznej (commit 1c2daf0)

Recenzent wyliczył uniwersum własnym algorytmem: 3492 tablice, zbiór identyczny, hash zgodny. U4S ∩ łączne ⊂ 4L. Maski pojęć i literałów niezależnie przeliczone są zgodne,
werdykty w rzędzie 4 zgodne dla 39/39 tez, 4 kontrprzykłady sprawdzone. BLOKUJĄCE: brak.

WAŻNE:
1. Raport zaniżał wniosek o S3: „quasigrupa ⇒ komutatywna”, „lewo-skracalna ⇒ medialna” i „prawo-skracalna ⇒ medialna” są fałszywe w rzędzie 6, a nie tylko „mogą być”. Pozostałe tezy spoza 22 to 4 prawdziwe ogólnie i 1 o nieznanym statusie (unipotentna ⇒ medialna, brak kontrprzykładu w rzędach 4–6).
2. `grupa_do_decyzji` przyjmowała dowolny drugi zakres, więc dla łącznej wystarczał rekord sprawdzony tylko na U4S.

DROBNE: „dowód ma jeden krok” za mocne (skracalność nie jest równaniem); `_Swiat4L` nie nadaje się na główny rząd; 4L bez słownika `negacje`; `poza_domyslne` widzi tylko jawne „łączna” w H.

## Odpowiedź autora
1. Przyjęte: raport wymienia trzy tezy fałszywe w rzędzie 6 i zaleca wyłączenie ich z decyzji zbiorczej (`--pomin`); opisuje status pozostałych 5.
2. Przyjęte: grupa wymaga drugiego zakresu DOKŁADNIE z `poza_domyslne(H, rząd)` (H z znacznika świata w artefakcie); test.
Drobne: sformułowanie poprawione; `artefakt_z_seeda` odmawia rzędu 4L jako świata seedów; `negacje` i łączność wynikająca z innych składników H świadomie poza zakresem (bezpieczny wybór U4S).

# Recenzja niezależna: grupy rzędu 5 i 6 (commit 1e0d32d)

Recenzent sprawdził uniwersum G5/G6 (30 i 480 tablic, hashe zgodne), werdykty dla 39 tez i trzy kontrprzykłady w S3. BLOKUJĄCE: brak.

WAŻNE:
1. Kolejka i `werdykt_poza` pokazywały tylko werdykt łączny zakresów dodatkowych, co ukrywało puste G5/G6 dla 23 tez TEST. Nagłówek mówił „0 rekordów z pustym testem”, sprzecznie z raportem (23). Brak informacji „tylko grupy”.
2. Linia obcięta na granicy segmentu `;poza=…` parsowała się jako poprawna z mniejszą liczbą zakresów, więc werdykt mógł się zmienić z OBALONA na NIEOBALONA.

DROBNE: parser przyjmował zdublowany zakres; tekst recenzenta „(rząd 4: tylko próbka)” także bez zakresu 4S; `_werdykt_tekst` bez „tylko grupy”; brak testu kompletności grup w systemie; raport nie mówił, że 4 przeżywające tezy są nieobalalne w grupach z konstrukcji; koszt na tezę podany bez 4L.

## Odpowiedź autora
1. Przyjęte: kolejka i tabela pokazują werdykt osobno dla każdego zakresu; licznik liczy rekord, gdy PUSTE jest w którymkolwiek zakresie (teraz 23); opis grupy mówi „G5/G6 = tylko grupy”.
2. Przyjęte: `odczytaj_werdykt_artefaktu` porównuje zbiór zakresów w linii ze znacznikami w artefakcie i rzuca ValueError przy niezgodności; używają go recenzent, `prowadz`, `decyduj` i `grupa_do_decyzji` (test).
Drobne: wszystkie przyjęte (zdublowany zakres odrzucany, „tylko próbka” tylko przy 4S, „tylko grupy” w `_werdykt_tekst`, test łącznych kwadratów łacińskich 30/480, raport uzupełniony o status 4 tez i koszt ~4000 tablic).
