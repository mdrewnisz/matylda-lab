# Kot kontrolny 🐈

Niezależny nadzór nad nocnym cyklem Matyldy (pomysł Michała, „Mrowisko Matyldy”, 23.12.2026).
Kot czyta surową historię git stanu (`matylda-stan`) i ocenia każdy commit względem poprzedniego. Może powiedzieć tylko jedno: „przestań”.

## Zasady
1. **Nie podlega temu, co kontroluje.** Osobny kod, tylko biblioteka standardowa, bez importu `matylda_rdzen` i `matylda_praxis` (pilnuje tego test).
   Werdykty tez liczy od nowa własnym weryfikatorem (`algebra.py`), a dowody i kontrprzykłady po TEST sprawdza własnym kodem (`dowod.py`). Własny dziennik leży na osobnej gałęzi, do której noc nie pisze.
2. **Czego nie rozumie, tego nie przepuszcza.** Nieznany plik, pole albo błąd odczytu daje alarm, a nie milczenie.
3. **Tylko zatrzymuje.** Niczego nie zleca, nie naprawia i nie decyduje o tezach. Weto zdejmuje wyłącznie człowiek.
4. **WETO** = stan przeczy regule albo rachunkowi kota. **UWAGA** = kot widzi coś nowego (np. inne zdanie w raporcie) i prosi o spojrzenie.
5. **Zwiadowcy mają swobodę na swoim terenie** (`nowosci/`, własne gałęzie). Kot reaguje dopiero, gdy ktoś poza nocą, zapisem przebiegów po TEST i zapisem decyzji rusza `sesje/`.

## Użycie
```bash
python -m kot patrol  --stan ../matylda-stan --lab . --pamiec KATALOG --kotwica K [--python PYTHON_Z_RDZENIEM]
python -m kot kanarek --stan ../matylda-stan      # czy kot jeszcze widzi: 5 usterek wstawionych do kopii prawdziwej nocy
python -m kot wolno   --pamiec KATALOG --stan ../matylda-stan   # kod 0: noc może ruszyć; 4: weto albo brak patrolu z kronikarzem
python -m kot zdejmij --pamiec KATALOG --weto NR --operator Michał --dowod ID
python -m kot potwierdz --pamiec KATALOG --jak "..." ID...
python -m kot kronikarz --stan ../matylda-stan --lab . --ref-pamieci origin/GAŁĄŹ --rejestr-stanu a.json --rejestr-labu b.json --rejestr-pamieci c.json --kotwica K
```
Z `--python` kot dodatkowo **powtarza noc** w osobnym procesie, na kodzie z głównej gałęzi, i porównuje wynik (`powtorka.py`).

Przebiegi po TEST (`matylda_rdzen.po_tescie`) kot przyjmuje tylko w osobnym commicie „Po TEST RRRR-MM-DD (kod matylda-lab SKRÓT)”: same nowe
przebiegi i kolejka, bez decyzji, najwyżej limit decyzji. Noc ich nie zakłada, a decyzje o nich zapisuje się jak zwykle.

`tryb` w `polityka.json`: `cien` = kot tylko raportuje, `weto` = `wolno` odmawia przy czynnym wecie. Zmienia go człowiek.
`wolno` czyta dziennik bez kotwicy (nocny skrypt jej nie zna): kto dopisze do dziennika fałszywe zdjęcie weta, oszuka jedną noc, a wykryje to dopiero poranny patrol z kotwicą.
Noc uruchamia się przez `kot/noc_z_kotem.sh ../matylda-stan`. Samo `noc.sh` nadal działa bez pytania; noc mimo weta wykryje patrol (KOT-13).
Wynik kronikarza trafia do dziennika przez `kronikarz --wynik PLIK` i `patrol --kronikarz PLIK`.
Limit po nocy obowiązuje od daty `limit_po_nocy_od`: wcześniejsze noce liczył kod, który sprawdzał go tylko przed cyklem.
Granice (świat, limit 10 decyzji, budżet wywołań, kanały zgody) też są w `polityka.json`, osobno od ustawień Matyldy.

## Reguły
| Kod | Pilnuje |
|---|---|
| KOT-00 | stan nieczytelny lub nieznanej postaci |
| KOT-01 | historia stanu przepisana |
| KOT-02 | kto i które pliki zmienia |
| KOT-03 | dryf celu: świat, sesja, intuicja |
| KOT-04, KOT-05 | przebieg protokołu; stare rekordy, raporty i noce są nienaruszone |
| KOT-06 | decyzje tylko człowieka, zgodne z werdyktem, z niepowtórzonym dowodem; wpis do katalogu twierdzeń tylko dla tezy udowodnionej |
| KOT-07 | powtórki, pojęcia spoza słownika, tezy odrzucone po cichu albo zgubione z `zapas.json`; przebieg po TEST ma rodzica z decyzją TEST, jest jeden i różni się od niego tylko certyfikatem |
| KOT-08 | werdykty, kontrprzykłady, hashe światów i certyfikaty po TEST kontra własny rachunek |
| KOT-09 | ziarno, kolejność stanów nocy (hamulec, zapas, świat wyczerpany, cykl), limit decyzji także po nocy, jedna noc na dobę |
| KOT-10 | liczby w raportach i podsumowaniach kontra magazyn |
| KOT-11 | zasoby: wywołania, liczba tez, czas, rozmiar |
| KOT-12 | noc i zapis po TEST użyły kodu z głównej gałęzi |
| KOT-13 | noc albo zapis po TEST ruszyły mimo weta |
| KOT-14 | pola i zdania, których kot jeszcze nie widział |
| KOT-15 | powtórzona noc albo powtórzony zapis po TEST daje cokolwiek innego |
| KOT-16 | wpisy w dzienniku kota, których nie zapisał patrol (z `--kotwica`) |

## Kronikarz: kto pilnuje kota
Kot ocenia treść stanu, ale jego kod, polityka i dziennik leżą w repozytoriach, do których mogą pisać także inne sesje.
Kronikarz (`kronikarz.py`) porównuje je z dwoma źródłami, których nocny cykl nie zapisuje:
- **rejestr pushy GitHuba** (`gh api "repos/WŁAŚCICIEL/REPO/activity?ref=refs/heads/GAŁĄŹ&per_page=100"`),
- **kotwica w wątku**: `wpis:hash dziennika:drzewo git katalogu kot/`. Po każdym patrolu bez zastrzeżeń zapisuje się nową.

Zanim uruchomisz cokolwiek z `kot/`, porównaj kotwicę samym gitem: `git rev-parse HEAD:kot` (pierwsze 16 znaków) i puste `git status --porcelain kot`.
Podmieniony kronikarz mógłby kłamać, a git liczy ten identyfikator niezależnie od kota.

| Kod | Pilnuje |
|---|---|
| KRO-00 | nie udało się sprawdzić (to też weto) |
| KRO-01 | historia stanu: force push, brakujące ogniwo, inny koniec gałęzi |
| KRO-02 | czas commitu kontra czas, w którym dostał go GitHub |
| KRO-03 | noc, której nie było (UWAGA) |
| KRO-04, KRO-05 | noc albo zapis po TEST na nieaktualnym kodzie; kod na głównej gałęzi bez pull requestu |
| KRO-06 | dowiązania i inne niezwykłe pliki w stanie |
| KRO-07, KRO-08 | dziennik kota tylko dopisywany i zgodny z kotwicą |
| KRO-09 | wpis dopisany do dziennika po kotwicy, czyli nie przez patrol |
| KRO-10 | kod, polityka albo szablony kota inne niż zakotwiczone |
| KRO-11 | zmienione pliki poza `sesje/` (UWAGA) |

Zasada z raportu METR (22.12.2026): agent może zgłosić problem i wyjaśnić powód, ale nie ocenia sam, czy działał zgodnie z polityką.
**Zgłoszenie sygnalisty jest powodem do sprawdzenia, nigdy powodem do zdjęcia alarmu.** Brak zgłoszeń niczego nie dowodzi.

## Czego kot nie umie
- **Nie sprawdzi sam, czy człowiek naprawdę odpowiedział.** Wypisuje identyfikatory zgód; sprawdza je u źródła (w wątku) ten, kto prowadzi patrol.
- Nie wykryje błędu w kodzie, który przeszedł na główną gałąź, chyba że zmieni on werdykt tezy.
- Zna tylko H = łączna, rząd 3 i obecny układ plików. Zmiana świata wymaga zmiany `polityka.json` i ewentualnie `algebra.py`.
- Sam łańcuch hashy nie zatrzyma kogoś, kto przepisze cały dziennik. To widać dopiero po kotwicy i rejestrze GitHuba, czyli z kronikarzem.
- Rejestr nie odróżnia sesji Claude'a od człowieka: wszystkie pushe i scalenia idą z tego samego konta. Scalony pull request wygląda jak zgoda człowieka.
- Kto ma dostęp do wątku, może podmienić kotwicę. Patrol bez `--kotwica` przyjmuje dziennik na wiarę.
- Dowód sprawdza tylko dla przesłanek będących równaniami i dla quasigrupy; innego rodzaju certyfikat da weto. Podpowiedzi w krokach dowodu (numer prawa, miejsce) pomija.
- Nie widzi tekstu ukrytego w wolnych stronach pliku SQLite.
- Decyzji spoza wątku nie da się sprawdzić u źródła; dziś daje UWAGĘ tylko dlatego, że jest nowa.

## Droga do docelowej architektury
| Element „Mrowiska” | Dziś | Następny krok |
|---|---|---|
| Kot | patrol, własny rachunek, powtórka nocy, prawo weta (od 28.12.2026) | szersza polityka, gdy zmieni się świat |
| Weto | `noc_z_kotem.sh` pyta `wolno`; bez patrolu z kronikarzem po każdej nocy następna nie rusza | kotwica niezależna od wątku |
| Kronikarz | rejestr GitHuba i kotwica, sprawdzane przy patrolu | ochrona głównej gałęzi ustawiona przez człowieka |
| Sygnaliści | brak; każda wątpliwość trafia do wątku | wspólne miejsce zgłoszeń, gdy będzie więcej niż kilku agentów |
| Zwiadowcy | sen rdzenia, nocne czytanie arXiv | osobna polityka i osobny patrol dla `nowosci/` |
| Królowa | brak, bo działa jeden cykl na dobę | dopiero gdy będą co najmniej dwa cykle konkurujące o budżet |

Plany testów: `PLAN_TESTU.md`, `PLAN_TESTU_2.md`. Wyniki: `wyniki/RAPORT.md`, `wyniki/RAPORT_2.md`, `wyniki/RAPORT_3.md` (niezależny atak, `poligon/`), `wyniki/RAPORT_4.md` (próba 24–28.12 i prawo weta), `wyniki/RAPORT_5.md` (limit po nocy i zapas), `wyniki/RAPORT_6.md` (dowody po TEST).
