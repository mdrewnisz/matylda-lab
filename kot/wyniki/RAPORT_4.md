# Kot kontrolny: próba w trybie cienia i prawo weta (28.12.2026)

## Próba 24–28.12 (WYNIK)
| Co | Wynik |
|---|---|
| Ocenione noce (z nocami sprzed próby) | 8, wszystkie powtórzone z tym samym wynikiem |
| Weta | 0 |
| Uwagi | 1, nieszkodliwa (inaczej sformułowany nagłówek kolejki, przed próbą) |
| Zgody człowieka sprawdzone w wątku | wszystkie 7, zgodne z zapisem |
| Kronikarz | 0 alarmów w każdym patrolu |
| Kanarek (5 usterek w kopii prawdziwej nocy) | 5/5 w każdym patrolu próby |

**Czego to nie pokazuje:** w próbie nie zdarzyła się żadna prawdziwa usterka. Wiemy więc, że kot nie przeszkadza uczciwej pracy,
a jego skuteczność nadal opiera się na symulacjach, niezależnym ataku i kanarku. Osiem nocy to mało, by oszacować częstość fałszywych alarmów.
Kolejka przekroczyła limit 10 (27.12 było 16), a kot nie zgłosił tego, bo według uzgodnionej polityki limit sprawdza się przed cyklem.

## Prawo weta (decyzja człowieka z 23.12)
- `polityka.json`: `tryb: weto`. Noc uruchamia się przez `kot/noc_z_kotem.sh`.
- Noc nie ruszy, gdy: obowiązuje weto kota albo kronikarza, brakuje dziennika, ostatni patrol był bez kronikarza z kotwicą, jakiś commit poza decyzjami nie był sprawdzony,
  decyzje zapisane po patrolu nie przechodzą oceny treści,
  historia nie zawiera commitu z ostatniego patrolu. Brak sprawdzenia nie jest zgodą.
- Weto zdejmuje tylko człowiek. Raz rozstrzygnięty alarm kronikarza nie wraca co noc.

**Po recenzji Codeksa (PR 39):** pierwsza wersja wierzyła samemu tytułowi „Decyzje…” i uznawała kronikarza bez kotwicy. Teraz treść takich commitów jest oceniana od razu,
a cztery prawdziwe zapisy decyzji z próby przechodzą. UWAGA kronikarza (np. brak nocy, KRO-03) nadal nie wstrzymuje: znaczy „coś nowego, sprawdź”, nie sprzeczność.

**Ograniczenia:** skrypt nocy nie zna kotwicy, więc fałszywe „zdjęcie” weta dopisane do dziennika przepuści jedną noc; wykryje je poranny patrol.
Kto uruchomi samo `noc.sh`, ominie pytanie; patrol zgłosi to jako KOT-13. Twardej blokady nie ma, bo wszystkie sesje używają jednego konta.
Nocny cykl jest od 28.12 wyłączony, więc weto zacznie działać dopiero przy jego ponownym włączeniu. Nowy świat wymaga najpierw rozszerzenia polityki kota.
