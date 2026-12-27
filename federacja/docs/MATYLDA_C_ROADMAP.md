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
4. **Twarda izolacja:** osobny użytkownik systemu albo kontener dla każdego programu.
5. **Trwałe miejsce stanu:** prywatne repozytorium, osobna gałąź, kotwica audytu poza nim.
6. **Tydzień próby** federacji raz na dobę, obok nocnego cyklu. Dopiero potem decyzja, czy nocny cykl staje się programem `algebra`.

## Później
- Recenzent-model w etapie 4: najpierw benchmark z podłożonymi błędami, bez prawa zatwierdzania.
- Program LMM: zarejestrowany jako `DORMANT`, budzi go człowiek po spełnieniu kryteriów.
- FTAR: potrzebuje najpierw wykonawcy i mierzalnego kryterium obalenia.
- GSI jako miara zdolności badawczej federacji.

## Zależności
Punkt 4 przed 6. Punkt 5 przed 6. Budżet na tokeny dopiero po benchmarku recenzenta. Każda zmiana osobnym commitem z testem regresji.
