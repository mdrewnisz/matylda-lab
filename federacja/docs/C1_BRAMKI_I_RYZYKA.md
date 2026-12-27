# C1: bramki odbioru i rejestr ryzyk

Stan na 27.12.2026. Podział na trzy bramki, warunki odbioru i priorytet C1 pochodzą z drugiej recenzji Michała. C1 odbiera człowiek, nie ten dokument.

## Bramki
| Bramka | Wymaganie | Co już jest | Czego brakuje | Stan |
|---|---|---|---|---|
| **C1a Containment** | program nie wychodzi poza przydzielone zasoby i katalogi | Landlock i seccomp (także sygnały), limity procesora, pamięci, dysku i plików, osobny budżet na cudze pytania | inne jądro niż 6.18; pełny dysk | atak odparty, decyzja człowieka |
| **C1b Integrity** | nie zmieni historii, pamięci, dziennika kota ani kotwicy bez wykrycia | łańcuchy, zewnętrzna kotwica, kot, monitor zdrowia, `CORROBORATED` dopiero po kocie | stałe repozytorium rejestru z blokadą nadpisywania | jedna usterka (42) poprawiona, decyzja człowieka |
| **C1c Authorization** | nie podrobi decyzji człowieka ani nie rozszerzy uprawnień | program nie ma drogi do decyzji człowieka; uprawnienia pilnuje polityka i kot | uwierzytelnienie samej decyzji | **świadomie otwarta** (decyzja Michała z 27.12: na razie wiadomość w wątku) |

## Warunki odbioru C1
1. Zaliczone C1a, C1b i C1c.
2. Czwarta runda niezależnego ataku, najlepiej modelem innej rodziny. Audytor nie dostaje listy dawnych usterek przed pierwszą próbą, a każde znalezisko ma deterministyczny skrypt. **Zrobiona 27.12** nowym agentem Claude (wybór Michała): 27 ataków, 1 usterka, poprawiona. Inna rodzina modeli nadal nie atakowała całości.
3. Próba długiej pracy. **Pierwsza część zrobiona** (27.12): 300 rund z pracą programów próbnych i 25 rund prawdziwych, bez weta i bez ręcznej naprawy; szczegóły w `MATYLDA_C_TEST_PLAN.md`. Siedem dób zwykłej pracy wciąż przed nami.
4. Brak nierozwiązanych błędów krytycznych, aktualny rejestr ryzyk i opisane granice bezpieczeństwa. Brak jakichkolwiek błędów nie jest wymagany.

Do odbioru C1 uprawnienia federacji się nie zwiększają. C2 można badać wcześniej w osobnym środowisku testowym.

## Rejestr ryzyk
| Nr | Ryzyko | Skutek | Co ogranicza | Zostaje |
|---|---|---|---|---|
| R1 | Decyzja człowieka to napis z identyfikatorem wiadomości | kto uruchamia polecenia federacji, może zapisać zgodę, której nie było | żaden program tego nie zrobi; zapis jest w audycie i da się go porównać z wątkiem | wysokie, przyjęte świadomie |
| R2 | Wszystkie cztery ataki prowadził model tej samej rodziny co autor | wspólne martwe pola; poprawkę 42 sprawdził tylko autor | testy z kontrolą; recenzja Codeksa przy każdym otwartym PR | średnie |
| R3 | Rada nie jest izolowana, a seccomp jest listą zakazów | luka w radzie albo nieznane wywołanie jądra omija barierę | próba bariery przy każdym otwarciu | średnie |
| R4 | Konto z prawem zapisu może nadpisać gałąź rejestru | utrata zewnętrznego świadka | `kotwica --github` pokazuje nadpisania | średnie, do blokady po stronie serwera |
| R5 | Dwaj wykonawcy mogą dzielić to samo błędne założenie | zgodny, ale fałszywy wynik | kot przelicza zakres własnym kodem, wspólne założenia są w rekordzie | średnie; poza światem przeliczalnym (C2) kot nie wystarczy |
| R6 | `TESTED` widać przed patrolem | fałszywy wynik jednego wykonawcy jest widoczny przez jedną rundę | nie jest potwierdzeniem; kot zatrzymuje program | niskie |
| R7 | Kot i monitor czytają łańcuchy tym samym kodem | wspólny błąd zmyliłby oba | reszta monitora jest osobna; rejestr zewnętrzny jest trzecim świadkiem | niskie |
| R8 | Program może nie oznaczyć zadania jako obsługi pytania | koszt pytań liczy się wtedy jako własny | szkodzi tylko sobie; łączny limit programu i tak obowiązuje | niskie |
| R9 | Jeden awaryjny program obniża stan całej federacji do `DEGRADED` | zatrzymuje uruchamianie nowych programów | po dwóch awariach z rzędu program jest wstrzymywany | niskie |
| R10 | Program, który nie obsłuży odmowy P-22, kończy rundę awarią i podtrzymuje `DEGRADED` | po dwóch rundach jest wstrzymany; wraca tylko przez człowieka | „algebra” odkłada propozycję; każdy nowy program musi robić to samo | niskie |

## Kontrolerzy
| Kontroler | Zadanie | Stan |
|---|---|---|
| Claude | audyt architektury i kodu | cztery rundy |
| Model innej rodziny | alternatywne luki | tylko automatyczna recenzja zmian Codeksa (2 usterki w PR 36); pełnego ataku nie było |
| Testy deterministyczne | odtworzenie każdego znaleziska | każdy z 42 punktów ma test albo próbę |
