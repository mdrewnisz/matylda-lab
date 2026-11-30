# Pilot etapu 3: ramiona z modelem zastępczym (plan zamrażany przed przebiegiem)

Status: recenzja przed (osobny agent, 29.11): GOTOWE PO POPRAWKACH → poprawki 1–10 wprowadzone (§5) →
zamrożenie = commit tego pliku z hashem runnera w §6.
Decyzja Michała 29.11.2026 (karta „Zgodzić się na modele zastępcze w pilocie etapu 3?”):
Claude Haiku 5.5 (pełny pilot) + wycinek Claude Sonnet 5.5, twardy limit kosztu 5 USD.
Przebieg na Macu Michała przez Remote Control (klucz API lokalnie); ocena w chmurze (twee 2.4.2 linux).

To jest PILOT, nie test z `PREREJESTRACJA_BENCHMARK.md`. Nie zmienia sekcji 1–9 prerejestracji
i nie dotyka ziaren testu 3000–3419 (runner odmawia). Wynik pilota NIE może uzasadnić ogłoszenia,
że harness poprawia odkrywanie.

## 1. Po co

1. Odchylenie standardowe sparowanych różnic B1 − A w D1' (wariant N) → aneks z liczbą par D1'
   (decyzja Michała 28.11: aneks po pilocie z modelem).
2. Test formatu zadań (spec 2.0, sekcja Hipotezy: „B1 ≈ E może wynikać z formatu zadań”):
   odsetek błędów formatu i zgłoszeń nieparsowalnych na ramię i model.
3. Pierwszy odczyt opisowy A, B0, B1 (Haiku) i A, B1 (Sonnet) obok C, E, R0 liczonych na TYCH SAMYCH
   ziarnach pilotowych (`etap3.kontrole`, bez modelu). Haiku i Sonnet są ZASTĘPSTWEM LMM (proxy):
   wynik nie mówi nic o LMM.
4. Rzeczywisty koszt epizodu → budżet testu.

## 2. Konfiguracja (runner `lmm_bench/etap3.py`)

| Model | Ramiona | D1' (pary F/H) | D2 (rodziny, wersja 2) |
|---|---|---|---|
| claude-haiku-5-5 | A, B0, B1 | 10: F = 2130, 2132, …, 2148; H = F + 1 | 20: 2270–2289 |
| claude-sonnet-5-5 | A, B1 | 5: F = 2130, …, 2138 | 5: 2270–2274 |

- Rund (wywołań modelu) na epizod: 5 dla każdego ramienia (E1: równa liczba wywołań).
  ODCHYLENIE od §3 prerejestracji: tokeny NIE są wyrównane (prompt B1 jest 2,2–2,5× dłuższy niż A,
  dochodzi informacja zwrotna). Raportujemy je osobno; przed testem trzeba zdefiniować budżet tokenów
  (np. tylko wyjściowe).
- Księgowość jednakowa dla wszystkich ramion: zgłoszenia kumulatywne; kanoniczny duplikat nie zużywa K;
  zgłoszenie nieparsowalne lub łamiące składnię (zmienne spoza x, y, z; głębokość > 4; wyjątek: pojęcia
  podane Gk) zużywa K i obniża precyzję. Komunikaty księgowe (licznik, duplikat, limit, błąd formatu)
  dostaje także A; werdykty weryfikatora tylko A+, B0, B1, B−KL.
- K = 30 pozycji w D1', K = 20 praw w D2 (decyzje 28.11). W D2 liczą się ostatnie zgłoszone współczynniki.
- effort = medium, max_tokens = 16 000, myślenie adaptacyjne (domyślne), bez fallbacków na inny model.
- Informacja zwrotna (A+, B0, B1) liczona WYŁĄCZNIE na F (D1') i tabelach uczących (D2); H i tabele testowe
  nigdy nie trafiają do modelu.
- Narzędzia B0/B1: D1' – sygnatura prawa na F, kontrprzykład w magmie, enumeracja praw nowych na F
  (≤ 4 działania, po 20); D2 – CRT w [0, 27 720), sprawdzenie współczynników na tabelach uczących,
  enumeracja praw zachodzących na tabelach uczących. Do 10 wywołań narzędzi na rundę.
- Detektor B1: zamknięta lista (pojęcia podane, które zachodzą; przemienność; liczba idempotentów;
  element neutralny; quasigrupa; rozmiar obrazu).
- Pamięć B0/B1: notatki modelu z do 5 poprzednich rodzin tego samego ramienia (bez informacji o H).
- Kolejność: rodzina → ramię, żeby przerwanie przez budżet zostawiało pełne pary. Jedna kolejność rodzin
  (ODCHYLENIE od spec: bez 3 permutacji – krzywa uczenia nie jest celem pilota).

## 3. Przebieg i budżet

1. `python -m lmm_bench.etap3 pomiar` – po jednym epizodzie B1 na model i klasę (4 epizody); pomiar kosztu.
   Epizody pomiaru wchodzą do pilota (te same pliki), o ile runner się nie zmienił. Jeżeli prognoza pełnego
   pilota > 5 USD, wycinek Sonnet zostanie ucięty przez budżet (kolejność rodzina → ramię zostawia pełne
   pary); jakakolwiek zmiana runnera po pomiarze = nowy hash, nowe zamrożenie, a epizody pomiaru idą do kosza.
2. `python -m lmm_bench.etap3 generuj --limit 5` – wznawialny; przed KAŻDYM wywołaniem sprawdza
   pesymistyczny koszt (pełne max_tokens wyjścia) i zatrzymuje się przed przekroczeniem 5 USD.
   Koszt każdego wywołania trafia od razu do `koszty.jsonl` (append + fsync), a budżet na starcie liczy się
   z tego rejestru. SDK bez ponowień (`max_retries=0`), plik blokady przeciw dwóm procesom.
   Błąd API = błąd wykonania: epizod powtarzany raz, drugi błąd = wykluczenie (prerejestracja §6).
   Odmowa modelu (`refusal`) kończy epizod i jest raportowana jako wynik modelu, bez fallbacku.
   Przed startem: hash runnera z §6, hashe §10 prerejestracji i kod NPH-1 (bez twee); w rekordzie odcisk
   tabel F / tabel uczących, porównywany przy ocenie w chmurze.
3. Ocena w chmurze: `python -m lmm_bench.etap3 oceniaj` (zamrożony NPH-1, `zamrozenie.sprawdz()` przed liczeniem).
4. Niezależny recenzent (osobny agent) przed interpretacją; raport z poziomami pewności.

## 4. Odczyt (opisowy, bez testów istotności)

- Liczba par do aneksu: n = ⌈((z₀,₉₇₅ + z₀,₈) · sd_górne / 2)²⌉ (Holm: pierwszy krok α = 0,025),
  sd_górne = górna granica 95% przedziału dla sd (z 10 par: ok. 1,8 × sd), sd z Haiku B1 − A, wariant N
  (`etap3.liczba_par`). Test permutacyjny znaków ma moc nieco niższą niż ten wzór: liczba jest dolną
  propozycją do aneksu, nie rozstrzygnięciem. Sonnet (5 par) tylko jako kontrola rzędu wielkości sd.
- Format: > 20% rund bez JSON (osobno: obcięte przez max_tokens, odmowy, zwykłe) w jakimkolwiek ramieniu
  = WYNIK NEGATYWNY dla formatu zadań; przed testem trzeba poprawić prompt i powtórzyć pilot na nowych
  ziarnach pilotowych. Odsetek odrzuconych pozycji raportujemy obok.
- Precyzja: D1' – dobre implikacje (nieobalone na F ∪ H, nietrywialne; pojęcie NIE musi być nowe) /
  wszystkie pozycje (z odrzuconymi; definicja pilotażowa);
  D2 – przyjęte prawa / (unikalne + odrzucone) obok zamrożonej `precyzja`.
- B1 ≈ A przy niskim błędzie formatu = sygnał (HIPOTEZA), nie wynik; test właściwy rozstrzyga.
- Ziarna zużyte po pilocie: D1' 2130–2149, D2 2270–2289 (także te nieużyte z powodu budżetu).

## 5. Recenzja przed (29.11) i poprawki

Werdykt: GOTOWE PO POPRAWKACH; brak wycieku H i tabel testowych, ziarna i hashe §10 w porządku.
Poprawione: (1) limit nietwardy między wznowieniami → rejestr kosztów, max_retries=0, blokada, błędy wykonania;
(2) wyjście modelu wywracało przebieg (typy, Infinity, odmowa z pustą treścią) → walidacja i łapanie wyjątków;
(3) brak limitu zmiennych/głębokości w prawach (OOM przy ocenie D2) → odrzucanie przy zgłoszeniu i w narzędziach;
(4) duplikaty zjadały K, asymetrycznie → duplikat nie zużywa K, księgowość dla wszystkich ramion;
(5) precyzja → definicje w §4; (6) kryterium formatu → `json_ok` per runda, podział wg stop_reason;
(7) integralność Mac/chmura → hashe §10, odcisk tabel, odrzucanie rekordów z innym hashem;
(8) wzór na liczbę par → z₀,₉₇₅ i górna granica sd, proxy, kontrole na tych samych ziarnach;
(9) tokeny E1 → ODCHYLENIE w §2; (10) powody informacji zwrotnej po angielsku i „on F”, docstring, testy, wersja SDK ≥ 2.14.

Recenzja druga (29.11, ten sam agent): GOTOWE PO POPRAWKACH; poprawione: (N1) ponawianie tylko 429/5xx/
połączenia z backoffem (5 prób), 4xx = błąd trwały przerywa przebieg bez zapisu błędu epizodu, timeout
dopisuje do rejestru najgorszy koszt, 3 błędy wykonania z rzędu przerywają przebieg; (N2) prawo > 300 znaków
odrzucane, każdy wyjątek przy pozycji łapany (także RecursionError); (N3) urwana linia rejestru liczona jako
najgorsze wywołanie; jeden katalog wyników = jeden rejestr (nie zmieniać `--out` w trakcie pilota);
(N4) tablica kwantyli χ² dla df 3–30, `liczba_par` wymaga ≥ 4 par; (6) „bez JSON przez max_tokens” liczy
tylko rundy bez JSON; (7) `oceniaj` odrzuca epizody z hashem runnera innym niż w §6.

## 6. Hash runnera (SHA256, sprawdzany przez runner przed startem)

| Plik | SHA256 |
|---|---|
| lmm_bench/etap3.py | c9b1444a648fbf7e10644bb318f6051e8c23dd1c5d3093fbef3c90e4ac27dc4f |
