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
