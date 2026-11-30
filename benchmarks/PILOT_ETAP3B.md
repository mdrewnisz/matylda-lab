# Pilot etapu 3b: poprawiony format zadań, nowe ziarna (plan zamrażany przed przebiegiem)

Status: recenzja przed (osobny agent, 30.11): GOTOWE PO POPRAWKACH → poprawki 1–9 wprowadzone (§5) → ZAMROŻONY (hash w §6).
Decyzja Michała 30.11.2026 („ruszaj” na propozycję z raportu `wyniki/ETAP3_PILOT_2026-11-30.md` §6):
wprowadzić 8 poprawek i powtórzyć pilot na świeżych ziarnach pilotowych; koszt ok. 2–4 USD w ramach
zgody na kilka dolarów, twardy limit 5 USD (rejestr kosztów 1b liczony osobno od pilota 1).
Przebieg na Macu Michała przez Remote Control; ocena w chmurze (twee 2.4.2 linux).

To jest PILOT, nie test z `PREREJESTRACJA_BENCHMARK.md`. Nie zmienia sekcji 1–9 prerejestracji
(hashe §10 sprawdzane przed startem), nie dotyka ziaren testu 3000–3419. Wynik pilota NIE może
uzasadnić ogłoszenia, że harness poprawia odkrywanie. Modele są zastępstwem LMM (proxy).

## 1. Po co

1. Główny: sd sparowanych różnic B1 − A w D1' w wariancie N (metryka główna H1) → aneks z liczbą par D1'.
   W pilocie 1 wariant N był niemierzalny (prompt nie mówił o ETP; NPH*_N = 0 we wszystkich ramionach).
2. Sprawdzić, czy po poprawce wariant N jest osiągalny dla modelu: odsetek zgłoszonych pojęć spoza ETP
   na ramię (kryterium w §4).
3. Oddzielić efekt pamięci od trudności rodzin: 3 kolejności rodzin w D1' (Haiku), 2 w D2 (Haiku).
4. D2 po poprawce narzędzi: generalizacja A, B0, B1; opisowo, obok C', E, R0 na tych samych ziarnach.

## 2. Poprawki względem pilota 1 (raport 30.11, §6)

| # | Problem w pilocie 1 | Zmiana w `lmm_bench/etap3.py` |
|---|---|---|
| 1 | Prompt D1' bez wymogu spoza ETP; `enumerate` tylko ≤ 4 działań (wszystkie w ETP) | Prompt: warunek (d) „pojęcie spoza listy ETP; w praktyce ≥ 5 wystąpień `*`, nadal x, y, z i głębokość ≤ 4” z przykładem; narzędzie `etp` (czy prawo jest w ETP); `enumerate` do 5 działań, dla 5 tylko spoza ETP; informacja zwrotna podaje status ETP i nie zalicza pojęć z ETP |
| 2 | Liczba par z niezaprerejestrowanej metryki Z | Aneks liczony z wariantu N (§4) |
| 3 | Jedna kolejność rodzin (trend pozycji B1 − A) | Permutacje kolejności: D1' Haiku p = 0, 1, 2; D2 Haiku p = 0, 1; Sonnet p = 0. Pamięć płynie w obrębie permutacji; w rekordzie `perm` i `pozycja` |
| 4 | D2: `check_coefs` i informacja zwrotna akceptowały współczynniki spoza zakresu (c ≥ 13 860 nierozróżnialne na n = 4..12) | `parse_coefs` odrzuca współczynniki spoza podanego zakresu; komunikat księgowy „not recorded” do WSZYSTKICH ramion; narzędzie zwraca błąd |
| 5 | NPH-1 w D2 liczony > 4 h na epizod | Przy ocenie NPH-1 w osobnym procesie z limitem 1800 s na epizod; po limicie `nph_status` = „niepoliczone”, NPH pomijany w średnich (liczba pominiętych raportowana); generalizacja liczona zawsze. Podstawienia jednej tożsamości nadal liczone osobno przez NPH-1 (zamrożony) – ograniczenie opisane, NPH w D2 nie jest metryką kontrastu |
| 6 | 14% rund D2 Haiku obciętych przy max_tokens 16 000 | max_tokens = 24 000; budżet tokenów pilota = ta sama liczba wywołań i ten sam limit wyjścia na wywołanie dla wszystkich ramion; tokeny wejścia/wyjścia raportowane na ramię (odchylenie E1 jak w pilocie 1) |
| 7 | Restart epizodu po przerwaniu procesu niezapisany | Plik `<epizod>.w_toku` przed startem epizodu; jeśli zostaje po przerwaniu, wznowienie zapisuje błąd wykonania w `.bledy.json` (drugi = wykluczenie). Odmowy raportowane osobno, wyniki z odmowami i bez |
| 8 | `max_ops` mylone z rozmiarem prawa; puste `enumerate_laws` w D2 wzięte za „brak praw” | Opisy narzędzi: `max_ops` = DOKŁADNA łączna liczba `*` (obie strony); w D2 wprost: „puste wyniki NIE znaczą, że żadne prawo nie zachodzi” |

Bez zmian: rundy 5 na epizod, K = 30 (D1') i 20 (D2), effort medium, bez fallbacków, księgowość,
detektor, pamięć (≤ 5 notatek z tej samej permutacji), zamrożony NPH-1 i kod §10.

## 3. Konfiguracja i budżet

| Model | Ramiona | D1' (pary F/H, kolejności) | D2 (rodziny, wersja 2, kolejności) |
|---|---|---|---|
| claude-haiku-5-5 | A, B0, B1 | 10: F = 2150, 2152, …, 2168; H = F + 1; p = 0, 1, 2 | 20: 2290–2309; p = 0, 1 |
| claude-sonnet-5-5 | A, B1 | 5: F = 2150, …, 2158; p = 0 | 5: 2290–2294; p = 0 |

Epizodów: 90 + 120 + 20 = 230. Prognoza z kosztów pilota 1: ok. 3,5–4,2 USD. Kolejność wykonania =
priorytet: Haiku D1' (cel główny) → Haiku D2 → Sonnet. Twardy limit 5 USD: runner zatrzymuje się przed
wywołaniem, którego pesymistyczny koszt przekroczyłby limit; przerwanie zostawia pełne pary ramion
(kolejność rodzina → ramię), więc wycinek Sonnet może zostać ucięty – wtedy raportujemy to wprost.
Przebieg: `python -m lmm_bench.etap3 pomiar` (4 epizody B1; wchodzą do pilota), potem `generuj --limit 5`
do katalogu `wyniki/etap3_pilot1b` (osobny rejestr `koszty.jsonl`). Jeśli prognoza po pomiarze > 5 USD,
nie zmieniamy runnera – ucina budżet. Pesymistyczny check (pełne max_tokens wyjścia): dla Haiku najgorsze
wywołanie ≈ 0,013 USD, dla Sonneta ≈ 0,25–0,32 USD, więc cięcie Sonneta nastąpi przy ok. 4,7 USD wydanych.
Ocena w chmurze: `python narzedzia/ocen_etap3_rownolegle.py 4 etap3_pilot1b PILOT_ETAP3B.md` – ta sama
`etap3.oceniaj` na pojedynczych epizodach, 4 procesy; NPH-1 w D2 z limitem 1800 s na epizod, więc
najgorszy przypadek ≈ 130 × 0,5 h / 4 ≈ 16 h (w pilocie 1 typowo minuty, 2 epizody po kilka godzin).

## 4. Odczyt (opisowy, bez testów istotności; zaimplementowane w `etap3.aneks_d1p_N` i `podsumuj`)

- Osiągalność wariantu N (cel 2), Haiku, na ramię: odsetek epizodów z ≥ 1 pojęciem zaliczonym w wariancie N
  oraz odsetek epizodów z NPH*_N > 0; obok odsetek pojęć spoza ETP (mianownik: unikalne parsowalne pojęcia).
  Jeśli we WSZYSTKICH ramionach Haiku odsetek epizodów z NPH*_N > 0 jest < 20%, wariant N pozostaje
  praktycznie niemierzalny dla tego proxy = WYNIK NEGATYWNY dla formatu D1' → zamiast aneksu decyzja
  o przedefiniowaniu H1.
- Liczba par do aneksu (cel 1): różnice B1 − A w wariancie N, Haiku, para = (kolejność, rodzina), 30 par.
  GŁÓWNE: sd pojedynczej kolejności (sd z 30 par), bo w teście każda rodzina wystąpi w jednej kolejności;
  przedział i liczba par z df = liczba rodzin − 1 = 9 (klastry rodzin, konserwatywnie):
  n = ⌈((z₀,₉₇₅ + z₀,₈) · sd_górne / 2)²⌉ (`etap3.liczba_par`). Obok jako DOLNE oszacowanie: sd średnich
  rodzin z 3 kolejności. Reguła podłogi: jeśli > 50% par ma obie wartości 0 (albo sd = 0), liczby par
  nie podajemy. Sonnet tylko jako kontrola rzędu wielkości.
- Efekt kolejności: średnia B1 − A w pozycjach 0–4 vs 5–9 (pamięć); opisowo.
- Format: > 20% rund bez JSON (osobno max_tokens, odmowy, zwykłe) w jakimkolwiek ramieniu = WYNIK
  NEGATYWNY dla formatu. Odmowy: wyniki z odmowami i bez.
- D2: generalizacja (metryka kontrastu), liczba odrzuconych współczynników spoza zakresu, liczba przyjętych
  praw; NPH-1 obok z liczbą „niepoliczonych”.
- Kontrole C_N, E_N, R0_N liczone na puli wariantu N BEZ praw o głębokości 5 (model nie może ich zgłosić);
  dlatego nieporównywalne z kontrolami *_N pilota 1.
- Precyzja jak w pilocie 1 (§4 `PILOT_ETAP3.md`).
- B1 ≈ A przy niskim błędzie formatu = sygnał (HIPOTEZA), nie wynik; test właściwy rozstrzyga.
- Ziarna zużyte po pilocie 1b: D1' 2150–2169, D2 2290–2309 (także nieużyte z powodu budżetu).
- Uwaga do testu właściwego: przykład prawa w prompcie D1' (`(((x*x)*(x*y))*y)*z = y`) nie jest
  pojęciem ok_new w rodzinach pilota; przed testem trzeba to sprawdzić także na ziarnach testu.

## 5. Recenzja przed (30.11, osobny agent)

Werdykt: GOTOWE PO POPRAWKACH. Potwierdzone: prompt mówi prawdę (wszystkie 1476 praw ≤ 4 działań w ETP,
≥ 5 działań poza ETP z konstrukcji), `d1prime.score(variant_N=True)` zalicza takie pojęcia, brak wycieku H
i tabel testowych, zakres współczynników zgodny z generatorem (prawdziwe współczynniki 2290–2309 przechodzą),
permutacje, pamięć i nazwy epizodów pomiaru zgodne z `generuj`, prognoza 3,6–4,1 USD.
Poprawione: (1) przykład w prompcie był ważnym pojęciem we wszystkich parach (darmowe pojęcie) → przykład
z 5 działaniami, który nie jest ok_new w rodzinach 2150–2169, plus zdanie, że przykład nie jest pojęciem
(test); (2) NPH w procesie: wyjątek w procesie potomnym wieszał `q.get()`, a `kill` osieracał twee → wynik
z etykietą, `get(timeout)`, własna grupa procesów i `killpg` (test); (3) `BladTrwaly` zostawiał `.w_toku`
(fałszywy restart po naprawie klucza) i kolejność zapisu błędu → poprawione (test); (4) hash planu: dokładnie
jeden wiersz tabeli (test); (5) reguła odczytu była antykonserwatywna (średnia z 3 kolejności) → główne sd
pojedynczej kolejności z df = 9, średnie rodzin jako dolne oszacowanie (`aneks_d1p_N`, test); (6) kryterium
osiągalności z mianownikiem i progiem 20% epizodów z NPH*_N > 0, reguła podłogi; (7) `enumerate` z leniwym
buforem (bez pełnego skanu przy dużym offsecie); (8) kontrole *_N bez praw o głębokości 5; (9) ocena
równoległa i szacunek czasu, próg cięcia Sonneta.



### Poprawka po pierwszym zamrożeniu (30.11, przed jakimkolwiek wywołaniem API)

Pierwsza próba `pomiar` (runner 29f73bc0…) nie wysłała żadnego zapytania: SDK anthropic 2.14 odmawia
po stronie klienta wywołania bez strumienia przy max_tokens = 24 000 („Streaming is required…”), 0 USD.
Runner liczył to jako błąd wykonania (3 pliki `.bledy.json`, przerwanie po 3 z rzędu). Zmiana: wywołanie
przez `messages.stream(...).get_final_message()` (ta sama wiadomość końcowa); błąd w trakcie strumienia
= możliwe fakturowanie → najgorszy koszt do rejestru i błąd wykonania; odmowa klienta SDK (ValueError,
TypeError) = błąd trwały (konfiguracja), nie błąd epizodu. Test na atrapie klienta. Pliki `.bledy.json`
z próby bez wywołań przeniesione poza katalog wyników (nie są błędami epizodów). Nowe zamrożenie poniżej.

## 6. Hash runnera (SHA256, sprawdzany przez runner przed startem)

| Plik | SHA256 |
|---|---|
| lmm_bench/etap3.py | cd985a1358ffab15b8dfc09558d5d550c6c59a3cf513063be40436c549c1ca46 |
