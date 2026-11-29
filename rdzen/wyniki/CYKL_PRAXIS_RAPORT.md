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
