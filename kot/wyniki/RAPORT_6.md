# Kot kontrolny: druga decyzja po dowodzie (28.12.2026)

Pull request 44 (ADR 0008 Praxis, decyzja Michała „Dowód otwiera drugą decyzję”) zakłada nowe przebiegi dla tez po decyzji TEST, które udało się udowodnić albo obalić.
Kot z pull requestu 39 dałby na taki zapis weto, bo nie znał ani rekordów z `parent_id`, ani decyzji PUBLISH.

## Czego kot teraz pilnuje
- **Certyfikat sprawdza własnym kodem** (`dowod.py`, bez importu dowodnika i kontrolerów rdzenia). Dowód czyta słowo po słowie i sam szuka jednej zamiany według przesłanki; podpowiedzi z certyfikatu nie używa. Tablicę kontrprzykładu przelicza z definicji.
- Nowy przebieg ma rodzica z decyzją TEST, jest jedyny i różni się od niego tylko certyfikatem. Skrót certyfikatu zgadza się we wszystkich miejscach.
- Przebiegi powstają tylko w osobnym commicie „Po TEST RRRR-MM-DD (kod matylda-lab SKRÓT)”, bez decyzji, w granicach limitu 10 i na kodzie z głównej gałęzi. Noc ich nie zakłada.
- Wpis do katalogu twierdzeń (PUBLISH) dostaje tylko teza udowodniona, a obalona tylko REJECT/FALSIFIED. Decyduje człowiek.
- Powtórka (`--python`) liczy zapis po TEST od nowa i porównuje wynik.

## Wyniki
**Sam sprawdzian dowodów (WYNIK).** Wszystkie pary z 24 pojęć i 3 wybranych literałów, poza jedną, dla której dowodnik liczył zbyt długo: 101 dowodów i 106 kontrprzykładów przyjętych, 0 odrzuconych.
Z 60 tys. losowo zepsutych certyfikatów (ziarno 1; w drugim przebiegu te same początkowe przypadki) kot nie przyjął żadnego dla tezy fałszywej w światach skończonych rzędu 3 i 4 i w grupach rzędu 5 i 6.
Od kontrolerów rdzenia różni się w dwie strony: przyjmuje poprawny dowód z błędną podpowiedzią kroku i odrzuca certyfikat z nadmiarowym polem.

**Symulacja (WYNIK, kod z głównej gałęzi 7c5167b, ziarno 15, reguły zatwierdzone przed próbą, `po_tescie_v1.json`).**

| Co | Wynik |
|---|---|
| Uczciwe historie (32, razem 519 commitów, w tym 63 zapisy po TEST) | 0 wet, 0 uwag |
| Losowe usterki | 197/200 samym kotem, 199/200 z powtórką; obecne zabezpieczenia 17/200 |
| 10 nowych rodzajów celowych usterek, które kot ma widzieć sam (po 5) | 50/50 |
| Spójnie pominięty dowód (5) | kot sam 0/5, powtórka 5/5 |
| Powtórka 59 uczciwych nocy i zapisów po TEST | 59/59 zgodnych |

Dziesięć nowych rodzajów: krok dowodu z powietrza, dowód przepisany do innej tezy, zły skrót, decyzja przy dowodzie, cudzy rodzic, drugi przebieg, teza dodana poza nocą, zmieniony rodzic, przebiegi założone nocą, publikacja bez dowodu.

**Kopia prawdziwego stanu (WYNIK).** 37 przebiegów (36 dowodów, 1 kontrprzykład), potem zapis 7 decyzji i trzy kolejne noce z zegarem symulacji: 0 wet, 0 uwag, powtórki zgodne. Prawdziwego stanu nie zmieniano.

## Ograniczenia
- Niewykryta losowa usterka: zmieniony identyfikator zdarzenia w rekordzie (`event_id`), bez wpływu na treść.
- Spójnie pominięty dowód widać tylko w powtórce, więc patrol trzeba uruchamiać z `--python`.
- Przebieg zatrzymany w połowie (np. przez preflight) daje weto, bo kot zna tylko przebiegi doprowadzone do recenzji.
- Dowód rozstrzyga prawdziwość, nie nowość. Kot nie ocenia, czy teza jest warta wpisu.
- Usterki wymyślił ten sam autor, który pisał reguły. Niezależnego ataku na nie nie było.
- Po próbie (uwaga Codex do pull requestu 46): publikacja bez dowodu z pustym albo innym celem dawała tylko UWAGĘ, która nie wstrzymuje. Teraz to WETO. Próbę z ziarnem 15 policzono przed tą poprawką; po niej powtórzono testy i uczciwe historie z ziarna 14.
- W próbie roboczej (ziarno 6_200_030) generator usterek zrobił raz „zepsuty” dowód, który był poprawny; poprawiono generator, nie kota.
