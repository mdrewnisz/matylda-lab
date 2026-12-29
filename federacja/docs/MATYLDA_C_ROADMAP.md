# Matylda C: mapa drogowa

Stan na 28.12.2026. „Prototyp” znaczy: działa w piaskownicy i ma testy. Nie znaczy: włączone do codziennej pracy.

| Etap | Zakres | Warunek zakończenia | Stan |
|---|---|---|---|
| 0 | Zamknięcie obecnych prób | audyt i stabilny zapis stanu | próby zakończone 28.12; nocny cykl wstrzymany do odbioru C1 |
| 1 | Pamięć federacyjna | izolacja i odtwarzanie | prototyp, warunek spełniony w testach |
| 2 | Kontrakty i tożsamość | pełna identyfikowalność | prototyp; tożsamość tylko wewnątrz federacji, konto GitHub nadal jedno |
| 3 | Federacyjna orkiestracja | dwa niezależne programy | prototyp: `algebra` i `polgrupy` |
| 4 | Challenge | niezależna reprodukcja | prototyp z walidatorem w kodzie; recenzenta-modelu nie ma |
| 5 | Portfolio Manager | samodzielne zarządzanie | część: wykrywanie stagnacji, przeglądy, zwrot budżetu; brak przenoszenia zasobów według wyników |
| 6 | Autonomia strategiczna | samodzielny program pilotażowy | prototyp: `dowody` uruchomiony bez udziału człowieka, z katalogu gotowych metod |

## Najbliższe kroki
1. **Zakończyć etap 0** (28.12): podsumowanie prób, osobna zmiana dla weta nocnego kota.
2. ~~Decyzja człowieka o karcie~~: zatwierdzona 27.12.2026, A4 zostaje w piaskownicy.
3. ~~Niezależny atak~~: dwie rundy 27.12.2026, 39 znalezisk, wszystkie poprawione (`ATAK_2026-12-27.md`). Trzecia runda objęła izolację i kotwicę: 2 znaleziska, poprawione.
4. ~~Twarda izolacja~~: Landlock i seccomp dla każdego procesu, sprawdzane przy każdym otwarciu. Trzecia runda ataku jej nie przełamała.
5. **Trwałe miejsce stanu:** zewnętrzna kotwica działa (`--rejestr`); do wyboru zostaje stałe repozytorium i blokada nadpisywania po stronie serwera.
6. **Tydzień próby** federacji raz na dobę, obok nocnego cyklu. Dopiero potem decyzja, czy nocny cykl staje się programem `algebra`.

## Kolejność po recenzji z 27.12.2026
Człowiek zmienił kolejność dalszych prac. **C1 jest jedynym priorytetem implementacyjnym**; C2–C5 to zatwierdzony kierunek, bez rozszerzania uprawnień federacji. Bramki C1a, C1b i C1c: `C1_BRAMKI_I_RYZYKA.md`.

| Etap | Zakres | Kryterium |
|---|---|---|
| C1 | bezpieczeństwo: izolacja, kotwica, ponowny atak, uwierzytelniona zgoda | żaden program nie zmieni cudzej pamięci ani nie ominie polityki |
| C2 | trudniejsze badania | działa tam, gdzie świata nie da się przeliczyć |
| C3 | praca równoległa | bez utraty spójności |
| C4 | tworzenie metod | nowa metoda spoza katalogu, sprawdzona przed dopuszczeniem |
| C5 | autonomia strategiczna | kilka programów, reorganizacja portfela według wyników |

### Co jest już przygotowane (28.12.2026)
Wszystko poniżej jest wyłączone. Trwająca próba C1 działa na starszym, przypiętym kodzie i tych części nie widzi.

| Etap | Gotowe | Czego brakuje do włączenia | Opis |
|---|---|---|---|
| C2 | `konstrukcje`: kontrprzykłady do 32 elementów | decyzja człowieka o dopuszczeniu, potem program, który z niej korzysta | `NOWE_METODY.md` |
| C3 | paczki zadań, do 8 agentów naraz | poprawki po niezależnym ataku (Z1, Z2), użycie w prawdziwych programach | `PRACA_ROWNOLEGLA.md` |
| C4 | egzamin nowych metod z 19 podłożonymi usterkami | poprawki po niezależnym ataku (Z8, Z9); każdą metodę dopuszcza człowiek | `NOWE_METODY.md` |
| C5 | portfel według wyników, symulator, skrypt eksperymentu | poprawki po niezależnym ataku (Z3–Z7) i decyzja człowieka; eksperyment (+14,6%) powtórzony niezależnie na nowych ziarnach (+13,1%) | `WYNIK_C5.md` |

Niezależny atak na zmiany C2–C5 i powtórzenie C5 wykonano 29.12.2026 (`ATAK_NIEZALEZNY_C2-C5.md`). Kolejność po odbiorze C1: poprawki po ataku, dopuszczenie `konstrukcje`, praca równoległa w prawdziwych programach, na końcu decyzja człowieka o portfelu. Żaden z tych kroków nie podnosi limitów karty.

Do końca C1 prototyp nie jest podłączany do nocnego cyklu. Modele językowe wejdą później i tylko jako wymienni wykonawcy.

## Eksperyment C5: federacja adaptacyjna i statyczna
Wykonany 28.12.2026: plan w `PREREJESTRACJA_C5.md`, wynik w `WYNIK_C5.md`.
- **Układ:** trzy programy: jeden w zastoju, drugi potrzebuje zasobów, trzeci znajduje nową zależność. Grupa kontrolna ma stały podział budżetu, eksperymentalna sama go przesuwa. Ta sama pula i te same ziarna.
- **Miary:** wartość nowych wyników, liczba rozstrzygniętych problemów, zużycie zasobów, koszt zmiany organizacyjnej, czas reakcji na zastój, liczba błędnych decyzji alokacyjnych.
- **Sukces:** lepszy wynik przy porównywalnym budżecie, a nie więcej operacji.

## Później
- Recenzent-model w etapie 4: benchmark z podłożonymi błędami jest gotowy (`RECENZENT_MODEL.md`), żaden model go jeszcze nie zdawał. Bez prawa zatwierdzania.
- Program LMM: zarejestrowany jako `DORMANT`, budzi go człowiek po spełnieniu kryteriów.
- FTAR: potrzebuje najpierw wykonawcy i mierzalnego kryterium obalenia.
- GSI jako miara zdolności badawczej federacji.

## Zależności
Punkt 4 przed 6. Punkt 5 przed 6. Budżet na tokeny dopiero po benchmarku recenzenta. Każda zmiana osobnym commitem z testem regresji.
