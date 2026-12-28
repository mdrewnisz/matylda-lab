# Prerejestracja: pamięć grafu między nocami

Status: **DO ZATWIERDZENIA** (28.12.2026, wersja 2 po recenzji). Eksperyment nie był uruchamiany. Zamrożenie następuje po zatwierdzeniu przez Michała, uruchomienie dopiero po odbiorze C1.

## 1. Pytania

Dziś każda noc zaczyna z pustą pamięcią grafu i ogląda jedno okno 20 losowych magm. Między nocami przechodzi tylko filtr powtórek w Praxis.

| Kontrast | Pytanie | Status przed testem |
|---|---|---|
| **P − O (główny)** | Czy pamięć przeniesiona między nocami przyspiesza poznawanie przy tych samych obserwacjach? | HIPOTEZA |
| **O − Z** | Czy samo zwiększenie liczby obserwacji na noc przyspiesza poznawanie? | HIPOTEZA |
| **P − C** | Czy sen dokłada coś do pamięci, gdy dzień może sprawdzać te same słabo wsparte krawędzie? | HIPOTEZA |

## 2. Ramiona

Kod: `matylda_rdzen/pamiec_nocy.py`. Siedem nocy tego samego świata, domyślna intuicja rdzenia, jeden kontrprzykład na odpowiedź.

| Ramię | Pamięć między nocami | Sen | Okna na noc | Wywołania weryfikatora na noc |
|---|---|---|---|---|
| Z | zerowana, jak dziś; wiedza = suma krawędzi ze wszystkich nocy | tak | 1 | tyle, ile zużyje |
| P | graf, kontrprzykłady i obserwacje | tak | kolejno do 20 | najwyżej tyle, ile tej nocy zużyło Z |
| O | zerowana, jak w Z | tak | te same co P, ale wszystkie na początku nocy | jak P |
| C | jak P | nie; dzień proponuje też krawędzie o wsparciu 1 | kolejno do 20 | jak P |
| P1 (opisowo) | jak P | tak | 1 | tyle, ile zużyje |

- Na każde okno przypada najwyżej 300 wywołań w dzień i 50 we śnie, jak w dzisiejszym cyklu.
- Okna mają te same ziarna we wszystkich ramionach.
- Obserwacje są darmowe. Limit wywołań dla P, O i C zwykle nie jest wyczerpywany, w pilocie P zużywało 14–24% tego, co Z. Wiąże je liczba okien.
- W ramionach ze snem krawędź oparta na jednej obserwacji może zaproponować tylko sen. C dostaje tę możliwość w dzień. Bez tego miałoby niższy sufit z samej konstrukcji.

## 3. Miara

- **Osiągalne krawędzie** to krawędzie redukcji przechodniej (TR) bez krawędzi do pojęcia „zawsze prawdziwe” (⊤). Żadna faza rdzenia ich nie proponuje, więc nie da się ich zdobyć w żadnym ramieniu.
- **M (tempo)** to średnie pokrycie osiągalnych krawędzi na wywołanie, od zera do liczby wywołań zużytej przez Z w siedmiu nocach. Ramię, które skończyło wcześniej, zachowuje ostatnie pokrycie.
- M mówi, kto uczy się **szybciej**. Pokrycie końcowe jest raportowane osobno i nie wchodzi do werdyktu.
- Różnice są parowane po ziarnach. Przedział 95% pochodzi z bootstrapu (10 000 prób, `s0.ci95`).

## 4. Kryteria

Zysk w prawie: dolna granica przedziału > 0 i średnia różnica co najmniej 2 punkty procentowe. Strata: to samo w drugą stronę.

Każdy z trzech kontrastów dostaje jedną kategorię:

- **lepsza:** zysk w co najmniej 8 z 10 praw i strata w żadnym;
- **gorsza:** strata w co najmniej 8 z 10 praw i zysk w żadnym;
- **nieinformatywny:** mniej niż 10 ważnych praw;
- **nierozstrzygnięta:** pozostałe przypadki.

| Kontrast | Propozycja przy „lepsza” | Propozycja przy „gorsza” | W pozostałych przypadkach |
|---|---|---|---|
| P − O | przenosić pamięć między nocami | nie przenosić | bez zmian |
| O − Z | dać nocy więcej okien obserwacji | nie zwiększać | bez zmian |
| P − C | zostawić sen | w nocy z pamięcią pominąć sen | bez zmian |

Każda odpowiedź dotyczy tylko światów z §5, w których jedna noc odkrywa najwyżej 75% osiągalnych krawędzi. W pilocie poza tą grupą P − O wynosiło 0–3 punkty. Próg 75% ustalono po pierwszej recenzji, więc zawęża zakres wniosku.

Propozycje są niezależne od siebie. Decyduje Michał, po niezależnej recenzji wyniku.

## 5. Prawa i ziarna

Reguła: `pamiec_nocy_wybor_praw.py`, rząd 3, klasa większych termów, generator ziarno 10303 (jedyne użyte), Jaccard < 0,5 z każdym z 589 zużytych światów, 80 kandydatów. Prawo wchodzi, gdy jedna noc od zera odkrywa średnio najwyżej 75% osiągalnych krawędzi, a pula pierwszego snu jest niepusta w co najmniej 90% ziaren. Kwalifikacja uruchamia wyłącznie pierwszą noc ramienia Z. Siedem praw, na których pierwsza recenzja uruchamiała ramiona z pamięcią, jest wykluczonych (`SPALONE`). Zostało 14 praw, wzięte są wszystkie.

| Nr | Prawo | Magmy | TR | Osiągalne | Maks. Jaccard | Pokrycie po 1 nocy | Pula 1. snu |
|---|---|---|---|---|---|---|---|
| 1 | `L:(((x*z)*(z*x))*z)=z` | 264 | 56 | 36 | 0,406 | 67% | 1,0 |
| 2 | `L:(((z*x)*x)*(z*x))=(z*x)` | 1061 | 82 | 61 | 0,443 | 66% | 1,0 |
| 3 | `L:((x*(z*(y*x)))*y)=(y*(x*y))` | 91 | 64 | 38 | 0,436 | 70% | 1,0 |
| 4 | `L:((z*(y*y))*(y*z))=z` | 233 | 69 | 43 | 0,174 | 65% | 1,0 |
| 5 | `L:(((y*z)*x)*(y*y))=((y*x)*y)` | 173 | 72 | 72 | 0,485 | 71% | 1,0 |
| 6 | `L:((z*(z*z))*(x*z))=(z*(z*z))` | 678 | 81 | 60 | 0,362 | 65% | 1,0 |
| 7 | `L:(((z*x)*z)*(x*y))=(z*(x*z))` | 121 | 69 | 48 | 0,414 | 70% | 0,9 |
| 8 | `L:((y*z)*(z*(x*y)))=((y*z)*y)` | 235 | 78 | 51 | 0,421 | 68% | 1,0 |
| 9 | `L:((x*(y*x))*(x*y))=(x*y)` | 732 | 76 | 76 | 0,442 | 72% | 1,0 |
| 10 | `L:((y*z)*(z*(z*x)))=((y*y)*x)` | 124 | 75 | 49 | 0,485 | 69% | 0,9 |
| rezerwa 1 | `L:(z*(((y*z)*y)*x))=(z*(z*z))` | 561 | 69 | 41 | 0,391 | 48% | 1,0 |
| rezerwa 2 | `L:(z*(z*(x*z)))=((z*y)*z)` | 246 | 78 | 50 | 0,435 | 66% | 1,0 |
| rezerwa 3 | `L:((z*z)*(y*y))=(z*(z*y))` | 440 | 81 | 60 | 0,429 | 64% | 1,0 |
| rezerwa 4 | `L:((x*y)*(y*(z*y)))=(x*y)` | 403 | 73 | 52 | 0,479 | 67% | 1,0 |

Do analizy wchodzi pierwszych 10 **ważnych** praw. Ważność (niepusta pula pierwszego snu ramienia Z w co najmniej 90% z 40 ziaren) zależy tylko od pierwszej nocy Z.

Ziarna: pilot 5290–5299, kwalifikacja 5300–5309, **eksperyment 5310–5349**, recenzja przed 5350–5359, recenzja po 5360–5369. Wolne od 5370.

## 6. Co było wiadome przed zamrożeniem

Pilot: `pamiec_nocy_dev.py`, wynik `wyniki/pamiec_nocy_dev.json`, 12 zużytych światów i 7 praw spalonych, po 4 ziarna. Średnie różnice M w punktach procentowych, najmniejsza i największa w grupie:

| Grupa | P − O | O − Z | P − C |
|---|---|---|---|
| 7 praw spalonych (najbliższe prawom testu) | 3,7 do 11,4 | 10,2 do 23,6 | 1,1 do 3,4 |
| 4 zużyte światy, gdzie jedna noc daje ≤ 75% | 5,3 do 12,2 | 1,1 do 15,9 | 0,8 do 1,2 |
| 8 zużytych światów, gdzie jedna noc daje > 75% | 0,0 do 2,9 | 0,0 do 12,7 | 0,0 do 1,0 |

- Spodziewane są zyski w P − O i O − Z. Największą część daje sama liczba obserwacji.
- Wynik „gorsza” w P − O jest praktycznie niemożliwy, bo O musi ponownie płacić za to, co P już wie. Ten kontrast sprawdza głównie, **jak duży** jest zysk na nowych prawach, a nie czy istnieje.
- Zysk ze snu jest w pilocie mały, przeważnie poniżej progu 2 punktów. Spodziewane jest „nierozstrzygnięta”.
- Po siedmiu nocach P, O i C kończyły w pilocie z pokryciem 95–100%, Z z 66–100%. Pamięć daje więc głównie tempo, a nie dalszy zasięg.
- P1 zużywało 5–7 razy mniej wywołań niż Z. Końcowe pokrycie miało równe albo niższe, najwyżej o 8 punktów.

Wersja 1 miała błędny mianownik, przypisywała pamięci efekt darmowych obserwacji i mierzyła próg wsparcia zamiast snu. Znalazła to niezależna recenzja, zanim cokolwiek policzono na prawach testu.

## 7. Ograniczenia

- Tylko rząd 3, światy zadane jedną równością i zamknięte na izomorfizm, słownik „literaly”.
- Prawa dobrano tak, by jedna noc nie wystarczała. Wynik nie dotyczy światów takich jak „łączna, rząd 3”, gdzie jedna noc daje około 93%.
- P ogląda w siedem nocy do 121 okien po 20 magm, więc małe światy (najmniejszy ma 91 magm) widzi w całości. W świecie, którego nie da się obejrzeć, wynik może być inny.
- P i O różnią się także kolejnością: O widzi wszystkie okna nocy naraz, P po jednym. W pierwszej nocy oba oglądają jedno okno i są identyczne z Z.
- **P − O mierzy głównie to, że P nie płaci drugi raz za sprawdzone pary.** Recenzent dał ramieniu O samą listę rozstrzygniętych par i na 7 prawach spalonych różnica spadła z 3–10 punktów do mniej niż 0,5. Wynik „lepsza” uzasadnia więc zapamiętywanie sprawdzonych par. Nie dowodzi, że potrzebna jest cała pamięć grafu.
- Koszt obserwacji jest zerowy. Gdyby kosztowały, wniosek z O − Z mógłby się odwrócić.
- Pokrycie mierzy odtworzenie zależności prawdziwych w skończonym świecie, nie ich nowość ani wartość dla matematyki.
- Wdrożenie wymaga osobnego kodu (zapis pamięci w stanie sesji, liczba okien) i zmiany polityki kota.

## 8. Uruchomienie bez Claude

Eksperyment nie używa modelu językowego ani płatnych usług. Trwa około godziny.

1. Na stronie repozytorium matylda-lab otwórz **Actions**.
2. Z listy po lewej wybierz **Pamięć między nocami**, a potem **Run workflow**.
3. W polu zgody wpisz `C1 ODEBRANE` i potwierdź.
4. Po około godzinie otwórz przebieg. Raport jest w podsumowaniu, a pełne dane na gałęzi `wyniki/pamiec-nocy` i w pliku do pobrania na dole strony przebiegu.

| Co widać | Co zrobić |
|---|---|
| „Prerejestracja nie jest jeszcze zatwierdzona” | Nic nie policzono. Brakuje zatwierdzenia i scalenia pull requesta |
| „W polu zgody trzeba wpisać dokładnie…” | Uruchom ponownie z tym tekstem |
| „Eksperyment był już wykonany” | Otwórz podany link do raportu |
| „to środowisko liczy inaczej” | Nic nie policzono. Nie poprawiać hashy; trzeba przywrócić numpy 2.5.5 i Pythona 3.13 |
| Czerwony ostatni krok, a wcześniejsze zielone | Wynik jest policzony. Zaloguj się i pobierz plik z dołu strony, znika po 90 dniach |
| Błąd w kroku „Eksperyment” | Uruchom ponownie. Rachunek jest deterministyczny, więc wynik będzie ten sam |

Workflow liczy zawsze zatwierdzony commit wpisany w nim jako `ZAMROZONY`, także gdy główna gałąź się zmieni.

Na własnym komputerze (Python 3.13, git): `git clone` repozytorium, `git checkout` commitu z pola `ZAMROZONY`, `pip install numpy==2.5.5`, a potem w katalogu `rdzen`:
`python -m matylda_rdzen.pamiec_nocy_walidacja --zgoda "C1 ODEBRANE" --operator IMIĘ`

Uruchomienie nie włącza nocnego cyklu i nie dotyka Praxis ani `matylda-stan`.

**Recenzja po wyniku.** Zanim cokolwiek zostanie wdrożone, inny model albo człowiek dostaje ten plik, `wyniki/pamiec_nocy.json` i kod. Ma odtworzyć kategorie z surowych wierszy własnym skryptem i policzyć jedno prawo na ziarnach 5360–5369.

**Próba przycisku.** Wpisanie `PRÓBA` zamiast zgody sprawdza w minutę całą drogę zapisu na pliku próbnym. Niczego nie liczy i można to zrobić przed odbiorem C1.

**Jak zamrozić.** Po zatwierdzeniu: status `**ZAMROŻONA**` i commit; pełny, 40-znakowy numer tego commitu wpisany drugim commitem jako `ZAMROZONY` w workflow; `--sprawdz` na zamrożonym commicie; scalenie do main.

## 9. Hashe

pamiec_nocy_walidacja.py: `23ba42effbbea1203df8e101c29d0411816ce3cd1f31335e06827c8b11634c9c`
__init__.py: `3d93020876eb6a883ef095268d4d5889cee4f7dc8f3ca6b7710bb3d45e2feb1e`
pamiec_nocy.py: `b002190ef7e0d833ddb591ceef366ed1961fbcc36546a6eaf4a40a416b48768e`
petla.py: `7e84d40161ae5562e0e995a89e0f34067be2aa6d67307e3909d69782edc56ee3`
fazy.py: `b581c4157a91993a8532bd6a31277dc5b157503cd02a30528e64ea4a5831d363`
pamiec.py: `d945cfbeb5a5e826227361a6ea6b8e455bc8df203fc85baa262c7e1516c2576b`
swiat.py: `10974cdca0e96249aa99d11320d409d1fcf587b5ffdf78b12dbb95074a738dae`
intuicja.py: `47f4277862a8731acc5edc7bc50aa2ae837aabecd51f433b60c4253a79a25a2c`
heurystyki.py: `bbbf3a71c2da07d94391a35c8f865ba0c99f12d53f60e7510d0075bca5ed8931`
heurystyki_przyrostu.py: `fec8b2f092591414fa2f5a6eee50497974bbac992ec630cf22efa66cadfd1250`
prawdziwosc.py: `c89b4dbb70c3c2650ea4c5a1aa8cab974009c76026a32dd622bb335a57816754`
wyrocznie.py: `9618877d6cbe1f032242625e49ea5a1edc0998580adc6606db11cdda59afa951`
prawa_losowe.py: `8bc523cf33f01ebf75713f69533ad3b48f932a99544dbb25d89825f955c31ed1`
s0.py: `e0120cefe32f25f887b2b85cb5e62766d9d783d10d0011bbf169a951d38dc5f2`
s1.py: `9c65b6eac392b1c67f20937f225dee4291980c266b1e411bf91891d4c53b1422`
s1b.py: `d35676bb28bea2ec6be210dd28cde0370c48665f327ba7d70ee9401d4fb8e3df`
PRAWA: `09a7ebc411ec75a992aef1dc71dc3c64e9f409ff6b6f4ee9e308bd03621182cd`
KONTROLA: `1871816ffcfc8cd6b835f986f75a8c18af57dd8af3dec94330682b7cb4ab47cb`
