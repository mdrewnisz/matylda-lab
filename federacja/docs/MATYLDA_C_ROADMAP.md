# Matylda C: mapa drogowa

Stan na 27.12.2026. „Prototyp” znaczy: działa w piaskownicy i ma testy. Nie znaczy: włączone do codziennej pracy.

| Etap | Zakres | Warunek zakończenia | Stan |
|---|---|---|---|
| 0 | Zamknięcie obecnych prób | audyt i stabilny zapis stanu | **trwa do 28.12**; prototyp ich nie dotyka |
| 1 | Pamięć federacyjna | izolacja i odtwarzanie | prototyp, warunek spełniony w testach |
| 2 | Kontrakty i tożsamość | pełna identyfikowalność | prototyp; tożsamość tylko wewnątrz federacji, konto GitHub nadal jedno |
| 3 | Federacyjna orkiestracja | dwa niezależne programy | prototyp: `algebra` i `polgrupy` |
| 4 | Challenge | niezależna reprodukcja | prototyp z walidatorem w kodzie; recenzenta-modelu nie ma |
| 5 | Portfolio Manager | samodzielne zarządzanie | część: wykrywanie stagnacji, przeglądy, zwrot budżetu; brak przenoszenia zasobów według wyników |
| 6 | Autonomia strategiczna | samodzielny program pilotażowy | prototyp: `dowody` uruchomiony bez udziału człowieka, z katalogu gotowych metod |

## Najbliższe kroki
1. **Zakończyć etap 0** (28.12): podsumowanie prób, osobna zmiana dla weta nocnego kota.
2. ~~Decyzja człowieka o karcie~~: zatwierdzona 27.12.2026, A4 zostaje w piaskownicy.
3. ~~Niezależny atak~~: dwie rundy 27.12.2026, 39 znalezisk, wszystkie poprawione (`ATAK_2026-12-27.md`). Poprawek z drugiej rundy nikt niezależny jeszcze nie sprawdzał.
4. ~~Twarda izolacja~~: Landlock i seccomp dla każdego procesu, sprawdzane przy każdym otwarciu. Trzecia runda ataku ma ją dopiero sprawdzić.
5. **Trwałe miejsce stanu:** zewnętrzna kotwica działa (`--rejestr`); do wyboru zostaje stałe repozytorium i blokada nadpisywania po stronie serwera.
6. **Tydzień próby** federacji raz na dobę, obok nocnego cyklu. Dopiero potem decyzja, czy nocny cykl staje się programem `algebra`.

## Kolejność po recenzji z 27.12.2026
Człowiek zmienił kolejność dalszych prac:
| Etap | Zakres | Kryterium |
|---|---|---|
| C1 | bezpieczeństwo: izolacja, kotwica, ponowny atak, uwierzytelniona zgoda | żaden program nie zmieni cudzej pamięci ani nie ominie polityki |
| C2 | trudniejsze badania | działa tam, gdzie świata nie da się przeliczyć |
| C3 | praca równoległa | bez utraty spójności |
| C4 | tworzenie metod | nowa metoda spoza katalogu, sprawdzona przed dopuszczeniem |
| C5 | autonomia strategiczna | kilka programów, reorganizacja portfela według wyników |

Do końca C1 prototyp nie jest podłączany do nocnego cyklu. Modele językowe wejdą później i tylko jako wymienni wykonawcy.

## Później
- Recenzent-model w etapie 4: najpierw benchmark z podłożonymi błędami, bez prawa zatwierdzania.
- Program LMM: zarejestrowany jako `DORMANT`, budzi go człowiek po spełnieniu kryteriów.
- FTAR: potrzebuje najpierw wykonawcy i mierzalnego kryterium obalenia.
- GSI jako miara zdolności badawczej federacji.

## Zależności
Punkt 4 przed 6. Punkt 5 przed 6. Budżet na tokeny dopiero po benchmarku recenzenta. Każda zmiana osobnym commitem z testem regresji.
