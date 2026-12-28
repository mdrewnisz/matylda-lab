# Prerejestracja: pamięć grafu między nocami

Status: **DO ZATWIERDZENIA** (28.12.2026). Eksperyment nie był uruchamiany. Zamrożenie następuje po zatwierdzeniu przez Michała, uruchomienie dopiero po odbiorze C1.

## 1. Pytanie i hipotezy

Dziś każda noc zaczyna z pustą pamięcią grafu. Między nocami przechodzi tylko filtr powtórek w Praxis.

- **H1 (główna):** przy równej liczbie wywołań weryfikatora pamięć przeniesiona między nocami (P) daje więcej wiedzy niż noce od zera (Z).
- **H2:** sen pracujący na zebranej pamięci (P) daje więcej niż ta sama pamięć bez snu (C).

Status obu: HIPOTEZA wsparta tylko pilotem (§6).

## 2. Ramiona

Kod: `matylda_rdzen/pamiec_nocy.py`. Siedem nocy tego samego świata, intuicja domyślna rdzenia, jeden kontrprzykład na odpowiedź.

| Ramię | Pamięć między nocami | Sen | Okna obserwacji na noc | Wywołania na noc |
|---|---|---|---|---|
| Z | zerowana; wiedza = suma krawędzi ze wszystkich nocy | tak | 1 | tyle, ile zużyje (dzień do 300, sen do 50) |
| P | graf, kontrprzykłady i obserwacje | tak | do 20 | najwyżej tyle, ile tej nocy zużyło Z |
| C | jak P | nie | do 20 | najwyżej tyle, ile tej nocy zużyło Z |
| P1 | jak P | tak | 1 | tyle, ile zużyje (opisowo) |

Pierwsze okno każdej nocy (20 magm) jest wspólne dla wszystkich ramion. Dalsze okna P i C są wspólne dla tych dwóch ramion.

**Zmiana wobec szkicu z 28.12.** Szkic porównywał ramiona do chwili, w której oszczędniejsze z nich kończy pracę. Pilot pokazał, że to wada: ramię z pamięcią kończy szybko właśnie dlatego, że nie płaci za rzeczy już znane, więc porównanie urywało się na pierwszej nocy. Teraz P dostaje budżet Z i zaoszczędzone wywołania wydaje na nowe obserwacje.

## 3. Prawa i ziarna

Reguła wyboru: `pamiec_nocy_wybor_praw.py`, rząd 3, klasa większych termów, generator ziarno 10303 (jedyne użyte), Jaccard < 0,5 z każdym z 589 zużytych światów. Prawo wchodzi, gdy jedna noc od zera odkrywa średnio najwyżej połowę redukcji przechodniej (TR), a pula pierwszego snu jest niepusta w co najmniej 90% ziaren. Przeszły 22 z 80 kandydatów, wzięte jest pierwszych 15. Kwalifikacja uruchamiała wyłącznie pierwszą noc ramienia Z.

| Nr | Prawo | Magmy | TR | Maks. Jaccard | Pokrycie po 1 nocy | Pula 1. snu |
|---|---|---|---|---|---|---|
| 1 | `L:(((x*z)*(z*x))*z)=z` | 264 | 56 | 0,406 | 43% | 1,0 |
| 2 | `L:(((z*x)*x)*(z*x))=(z*x)` | 1061 | 82 | 0,443 | 49% | 1,0 |
| 3 | `L:(((y*(y*y))*z)*x)=(z*x)` | 342 | 71 | 0,424 | 46% | 1,0 |
| 4 | `L:((x*(z*(y*x)))*y)=(y*(x*y))` | 91 | 64 | 0,436 | 41% | 1,0 |
| 5 | `L:(((y*z)*(z*y))*z)=(z*z)` | 451 | 67 | 0,35 | 44% | 1,0 |
| 6 | `L:((z*(y*y))*(y*z))=z` | 233 | 69 | 0,174 | 41% | 1,0 |
| 7 | `L:((z*(z*z))*(x*z))=(z*(z*z))` | 678 | 81 | 0,362 | 48% | 1,0 |
| 8 | `L:(((z*x)*z)*(x*y))=(z*(x*z))` | 121 | 69 | 0,414 | 49% | 0,9 |
| 9 | `L:((y*z)*(z*(x*y)))=((y*z)*y)` | 235 | 78 | 0,421 | 44% | 1,0 |
| 10 | `L:(((y*x)*(z*x))*y)=(x*y)` | 165 | 60 | 0,474 | 43% | 1,0 |
| rezerwa 1 | `L:((y*z)*(z*(z*x)))=((y*y)*x)` | 124 | 75 | 0,485 | 45% | 0,9 |
| rezerwa 2 | `L:(z*(((y*z)*y)*x))=(z*(z*z))` | 561 | 69 | 0,391 | 28% | 1,0 |
| rezerwa 3 | `L:(z*(z*(x*z)))=((z*y)*z)` | 246 | 78 | 0,435 | 43% | 1,0 |
| rezerwa 4 | `L:((z*z)*(y*y))=(z*(z*y))` | 440 | 81 | 0,429 | 48% | 1,0 |
| rezerwa 5 | `L:((x*y)*(y*(z*y)))=(x*y)` | 403 | 73 | 0,479 | 48% | 1,0 |

Do analizy wchodzi pierwszych 10 **ważnych** praw. Ważność (niepusta pula pierwszego snu ramienia Z w co najmniej 90% z 40 ziaren) zależy tylko od pierwszej nocy, wspólnej dla Z i P1.

Ziarna: pilot 5290–5299, kwalifikacja 5300–5309, **eksperyment 5310–5349**, recenzja przed 5350–5359, recenzja po 5360–5369. Wolne od 5370.

## 4. Miara i kryteria

M = średnie pokrycie TR na wywołanie od końca pierwszego dnia do liczby wywołań zużytej przez Z w siedmiu nocach, jako ułamek TR. Ramię, które skończyło wcześniej, zachowuje ostatnie pokrycie. Różnice są parowane po ziarnach, przedział 95% z bootstrapu (10 000 prób, `s0.ci95`).

Dla H1 (P − Z) i H2 (P − C) osobno:

- **lepsza:** dolna granica > 0 w co najmniej 8 z 10 praw i w żadnym prawie górna granica < 0;
- **gorsza:** więcej praw z górną granicą < 0 niż z dolną > 0;
- **nieinformatywny:** mniej niż 10 ważnych praw;
- **nierozstrzygnięta:** pozostałe przypadki.

| H1 | H2 | Skutek (propozycja, decyduje Michał) |
|---|---|---|
| lepsza | lepsza | przenosić pamięć między nocami i zostawić sen |
| lepsza | gorsza | przenosić pamięć, noc bez fazy snu |
| lepsza | nierozstrzygnięta | przenosić pamięć ze snem jak dziś, o śnie nic nie twierdzić |
| pozostałe | dowolna | nocny cykl bez zmian |

Opisowo, bez wpływu na werdykt: P1 − Z, C − Z, pokrycie po każdej nocy, liczba wywołań i okien.

## 5. Uruchomienie bez Claude

Eksperyment nie używa modelu językowego. Trwa około pół godziny na 4 rdzeniach.

1. Na GitHubie w matylda-lab otwórz **Actions**, wybierz **Pamięć między nocami** i **Run workflow**.
2. W polu zgody wpisz `C1 ODEBRANE`. Inny tekst zatrzymuje uruchomienie.
3. Raport pojawi się w podsumowaniu przebiegu i na gałęzi `wyniki/pamiec-nocy`.

Na własnym komputerze: `pip install numpy==2.5.5`, potem w katalogu `rdzen` polecenie
`python -m matylda_rdzen.pamiec_nocy_walidacja --zgoda "C1 ODEBRANE" --operator IMIĘ`.

Runner odmawia, gdy prerejestracja nie jest zamrożona, zmienił się którykolwiek plik z §8, lista praw albo środowisko liczące, drzewo ma zmiany lub wynik już istnieje. Uruchomienie nie włącza nocnego cyklu i nie dotyka Praxis ani `matylda-stan`.

Po wyniku potrzebna jest niezależna recenzja, zanim cokolwiek zostanie wdrożone. Bez Claude może ją zrobić inny model albo człowiek: ma dostać ten plik, `wyniki/pamiec_nocy.json` i kod, ma odtworzyć werdykt z surowych wierszy oraz policzyć jedno prawo na ziarnach 5360–5369.

## 6. Co było wiadome przed zamrożeniem

Pilot na zużytych światach (ziarna 5290–5294, 12 światów po jednym ziarnie i 4 światy po pięć ziaren):

- P miało pokrycie nie mniejsze niż Z po każdej nocy w każdym z 12 światów. Przewaga w mierze M wynosiła od 0 do 27 punktów procentowych.
- P było lepsze od C w 11 z 12 światów, a w jednym równe.
- P1 kończyło z takim samym pokryciem jak Z przy 4–7 razy mniejszej liczbie wywołań. Samo przeniesienie pamięci głównie oszczędza wywołania; dodatkowa wiedza pochodzi z obserwacji kupionych za tę oszczędność.

Dlatego wynik „lepsza” w H1 jest spodziewany i byłby raczej potwierdzeniem działania mechanizmu niż odkryciem.

## 7. Ograniczenia

- P ogląda więcej okien obserwacji niż Z (w pilocie około 121 wobec 7). Test nie rozdziela wartości pamięci od wartości dodatkowych obserwacji; koszt obserwacji jest tu zerowy.
- Tylko rząd 3, światy zadane jedną równością i zamknięte na izomorfizm, słownik „literaly”.
- Prawa dobrano tak, by jedna noc nie wystarczała. Wynik nie dotyczy światów takich jak „łączna, rząd 3”, gdzie jedna noc daje ponad 90% pokrycia.
- Pokrycie mierzy odtworzenie zależności prawdziwych w skończonym świecie, nie ich nowość ani wartość dla matematyki.
- Wdrożenie w nocnym cyklu wymaga osobnego kodu: zapisu pamięci w stanie sesji i zmiany polityki kota.

## 8. Hashe

pamiec_nocy_walidacja.py: `198f72c85297c57183faac7fa73c277424c78d7e3b52677f3d2cf6e37da41be6`
pamiec_nocy.py: `cb718f3524f5f4d109a951d7ee15f3ac4e0b44e42aab85fa98c87bf0c50849a0`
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
PRAWA: `7be92d6ae62c97191d0c27e697c3081cff0616eb02252e436e7c3ea8a7532208`
KONTROLA: `e18a03dbfdd523b239611236220ba6cd0eeb3aa989ab1e0738994a0fd2c92048`
