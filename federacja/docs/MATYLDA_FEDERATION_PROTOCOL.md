# Matylda Federation Protocol (MFP) v1.0

Stan na 27.12.2026. Podstawa: decyzja Michała z 27.12 (pamięć federacyjna, orkiestracja federacyjna, autonomia strategiczna, nadrzędny Lab Charter).
Przy każdym rozdziale: **[jest]** działa w prototypie i ma test, **[częściowo]**, **[plan]**.

## 1. Konstytucja i granice autonomii [jest]
1. Karta (`karta.json`) stoi ponad wszystkimi programami, radą i kotem. Zmienia ją tylko człowiek.
2. Hash karty jest w pierwszym wpisie audytu. Karta inna niż zakotwiczona zatrzymuje federację do decyzji `APPROVE_CHARTER` człowieka, z identyfikatorem jego wiadomości.
3. Czynności zastrzeżone dla człowieka: publikacja, zmiana karty, zdjęcie weta, decyzja o tezie w Praxis, podniesienie budżetu, nadanie uprawnień. Silnik polityki odmawia ich każdemu programowi, także gdyby wpisano je w manifest.
4. Program może zaproponować zmianę karty. Propozycja czeka na człowieka i niczego nie zmienia.

| Poziom | Dodaje |
|---|---|
| A0 | wykonanie zadania, zapis we własnej pamięci, odpowiedź na pytanie |
| A1 | planowanie zadań, pytania do innych programów, podważanie cudzych tez |
| A2 | powoływanie zespołów |
| A3 | proponowanie nowych programów |
| A4 | uruchamianie ich w granicach pilotażu |

A4 działa tylko w środowisku `piaskownica`. W `produkcja` karta dopuszcza najwyżej A1.

## 2. Program badawczy [jest]
Program = manifest + osobna pamięć + kod zarządcy (`programy/`). Zarządca wybiera eksperyment, zleca zadania agentom i wnioskuje o zmianę statusu. Nie wykonuje obliczeń sam i nie ocenia sam siebie.

Stany: `DORMANT` (zarejestrowany, uśpiony), `PILOT`, `ACTIVE`, `PAUSED`, `QUARANTINED`, `TERMINATED`.

## 3. Kontrakty [jest]
`ProgramManifest`, `TaskContract`, `EvidenceRecord`, `ResourceLease`, `DecisionRecord`, wszystkie w wersji 1.0, ze schematem w `schematy/`. Pole nieznane schematowi jest odrzucane. Decyzja człowieka bez pola `evidence` jest niezgodna ze schematem.

## 4. Pamięć federacyjna [jest]
1. Każdy program ma własny plik zdarzeń. Każdy wpis zawiera hash poprzedniego. Stan jest zawsze liczony z historii.
2. Po każdej rundzie głowa łańcucha jest zapisywana w audycie (kotwica), a potem plik kopiowany. To, co powstało po ostatniej kotwicy, nie liczy się, jeśli runda została przerwana.
3. Rekord ma identyfikator, program, wykonawcę, datę, wersję, źródło danych, status, zakres, powiązania i podstawę (identyfikatory wykonań).
4. Rozstrzygać można tylko tezy ze wspólnego, zamkniętego słownika (`katalog/pojecia.json`), który zna także kot.
5. Wspólny indeks (`indeks.json`) zbiera twierdzenia i wskazuje rozbieżności. Nie nadaje statusu. Rozbieżność w różnych zakresach jest odróżniana od sprzeczności.

| Status | Co musi istnieć, żeby brama go przyjęła |
|---|---|
| OBSERVATION, HYPOTHESIS | sam zapis; tylko od tych statusów teza może zacząć |
| TESTED | własne wykonanie, które tezy nie obaliło; zakres = tylko rzędy, w których przesłanka ma modele |
| PENDING_INDEPENDENT_VERIFICATION | dwa zgodne i niezależne wykonania; zakres = część wspólna. Tyle dostaje program, który prosi o CORROBORATED |
| CORROBORATED | jak wyżej **i** patrol kota, który przeliczył ten rekord bez zastrzeżeń i podpisał jego skrót. Nadaje go rada, nigdy program |
| FALSIFIED | własne wykonanie z kontrprzykładem; status końcowy |
| OPEN | wykonanie bez rozstrzygnięcia |
| DISPUTED | podważenie z innego programu albo dwa sprzeczne wykonania |

`CORROBORATED` nie znaczy „udowodniona”. Dowód ma osobne oznaczenie podstawy: `certificate`.

**Wymiana.** `QUERY` → `ANSWER` → referencja z zapamiętanym statusem u źródła. Status lokalnej tezy się nie zmienia. Kontrprzykład idzie jako `CHALLENGE`: właściciel oznacza tezę `DISPUTED`, sam przelicza kontrprzykład i dopiero wtedy zmienia status. Kontrprzykład musi pochodzić z wykonania podważającego. Odparte podważenie przywraca dawny status i zakres.

## 5. Uprawnienia [jest]
1. Program i agenci działają w osobnych procesach. Program rozmawia tylko z bramą; jego nazwę zna kanał, więc nie może podać się za inny.
2. Przed każdą operacją poza odczytem własnej pamięci brama pyta silnik polityki. **Brak odpowiedzi, błąd albo cokolwiek innego niż jawna zgoda to odmowa.** Odmowy są w audycie. Sesja programu ma limit czasu, liczby próśb i rozmiaru, a wynik agenta limit 8 MB. Katalogi pracy jednego programu: 256 MB i 5000 plików.
3. **Bariera systemowa** (`izolacja.py`): program, agent, silnik polityki i kot sami zakładają sobie ograniczenia, zanim ruszy ich kod, i nie mogą ich zdjąć. Program czyta tylko kod federacji i niczego nie zapisuje. Agent pisze tylko w swoim katalogu pracy, kot tylko w katalogu swojego dziennika. Zablokowane są też sieć, nowe procesy, sygnały i dostęp do pamięci operacyjnej innych procesów.
4. Federacja sprawdza barierę przy każdym otwarciu. Gdzie system jej nie daje (macOS, Windows, stare jądro), **odmawia startu**, chyba że człowiek poda `--bez-izolacji`; poziom izolacji zapisuje audyt każdej rundy, a rundy bez niej liczy kot.
5. **Ograniczenia:** lista zakazanych wywołań jest listą zakazów, więc nieznana droga w jądrze zostaje otwarta. Program widzi, że plik istnieje i jaki jest duży, choć go nie przeczyta. Rada, która to wszystko uruchamia, sama nie jest izolowana.

## 6. Budżet [jest]
Jednostki: `compute` = sekundy procesora, `tokens` (dziś 0), `agent_limit`, zadania i komunikaty na rundę.
Rada wystawia dzierżawę na rundę. Czas procesora mierzy system, a zadanie po przekroczeniu limitu jest przerywane. Program zakończony oddaje niewykorzystaną część. Podniesienie budżetu należy do człowieka. Praca dla innych ma osobny budżet: najwyżej 40% czasu dzierżawy na rundę (P-23) i 15% całego budżetu na jednego pytającego (P-24). Egzekwuje to brama, licząc zadania z polem `komunikat`. Czas procesora kota jest zapisywany przy każdym patrolu.

## 7. Zdarzenia i pochodzenie [jest]
Audyt (`audyt.jsonl`) zawiera rundy, dzierżawy, wykonania z hashem wyniku, komunikaty, zmiany statusu, odmowy, decyzje i kotwice. Rejestr programów i zużycie są odtwarzane z audytu.

**Niezależność jest mierzona, nie deklarowana.** Proces agenta zapisuje, jaki kod wczytał i jakie dane czytał. Wspólny plik kodu, wspólne dane, ten sam model, ten sam agent albo ta sama rodzina w `katalog/wykonawcy.json` = brak niezależności. Agenta spoza tego katalogu nie da się uruchomić; dopisuje do niego człowiek. Wspólne założenia nie odbierają niezależności, ale są dopisywane do rekordu.

## 8. Tworzenie programu [jest]
1. **Odkrycie:** program zauważa, że jego metoda się wyczerpała.
2. **Propozycja:** cel, uzasadnienie liczbami, hipotezy, ryzyka, alternatywy, manifest.
3. **Kontrola:** poziom A4 u wnioskodawcy, limit pilotażu, pula federacji, uprawnienia nie szersze niż u rodzica, bez prawa dalszego uruchamiania, termin przeglądu.
4. **Start** jako `PILOT` albo zapisana odmowa.
5. **Przegląd:** są tezy niezależnie potwierdzone lub obalone → `CONTINUE`; nie ma → `TERMINATE` i zwrot budżetu.

**Ograniczenie:** kod nowego programu musi już być w `katalog/kierunki.json`. Matylda sama decyduje, kiedy i po co go uruchomić, ale nie pisze sobie kodu.

## 9. Zatrzymanie i odtwarzanie [jest]
- `STOP` człowieka: jeden program albo cała federacja, sprawdzany przed każdą operacją, także w trakcie rundy. Obowiązuje do `RESUME_ALL`, nawet gdy plik STOP zniknie.
- Na jednym katalogu pracuje jeden proces (blokada).
- Awaria programu: runda innych trwa; po dwóch awariach z rzędu `PAUSED`.
- Pamięć niezgodna z kotwicą: `QUARANTINED`; w następnej rundzie przywrócenie z kopii albo z tej części pliku, która zgadza się z kotwicą. Uszkodzony plik jest odkładany, nie kasowany.
- Awaria silnika polityki: odmowa operacji, wznowienie silnika w następnej rundzie.
- Uszkodzony audyt: federacja nie startuje.
- Weto kota: zatrzymuje program albo federację od następnej rundy; zdejmuje je człowiek. Kot, który nie odpowiada, albo jego zepsuty dziennik działają tak samo jak weto.

## 10. Nadzór i zgodność [jest, w piaskownicy]
Kot federacji nie importuje federacji, rdzenia ani Praxis. Sprawdza łańcuchy, wszystkie kotwice, budżety i pulę, decyzje stojące za każdą zmianą programu, pracę po STOP, dozwolone przejścia, podstawy statusów, niezależność potwierdzeń i wspólny indeks. Program ocenia według karty z chwili zdarzenia. Czego nie umie sprawdzić, to zgłasza jako weto. Kontrprzykłady i werdykty w małych rzędach liczy od nowa. Liczy też wszystkie półgrupy rzędu 5 i sprawdza każdy krok certyfikatu dowodu własnym kodem. Zakresu, którego nie umie przeliczyć, nie przepuszcza.

**Monitor zdrowia i zaufania** (`zdrowie.py`). Osobny proces, który tylko czyta i nie ocenia tez. Przed każdą rundą i po niej sprawdza osiem obszarów: pamięć, audyt, izolację, uprawnienia, zasoby, komunikację, incydenty i walidację. Stan federacji to najgorszy z nich.
| Stan | Co wolno | Przykłady |
|---|---|---|
| HEALTHY | pełna autonomia w granicach karty | |
| DEGRADED | zwykła praca; bez proponowania i uruchamiania programów | program w kwarantannie, awaria lub weto programu, brak izolacji, zużyte 90% puli |
| QUARANTINED | tylko diagnostyka i `napraw` | weto federacji, kot nie odpowiedział, zła historia, wszystkie pamięci uszkodzone |
| HALTED | nic | nieczytelny audyt, podmieniona karta, STOP człowieka, brak miejsca |

Ograniczenia egzekwuje silnik polityki (P-22), a kot sprawdza, czy rada słuchała monitora (KF-18). Monitor, który nie odpowiada, znaczy `QUARANTINED`. Polecenie `zdrowie` działa też na stanie, którego nie da się otworzyć.

Implementacja jest zgodna z MFP, gdy przechodzi testy z `MATYLDA_C_TEST_PLAN.md`.

**Zewnętrzna kotwica** (`rejestr.py`, włączana przez `--rejestr`). Skrót audytu i dziennika kota trafia przed każdą rundą i po niej do osobnego repozytorium git.
- Kto przepisze cały katalog stanu razem z dziennikiem kota, dostanie stan niezgodny z rejestrem i federacja stanie. Tak samo przy braku łączności.
- Raz włączonego rejestru nie da się pominąć ani podmienić. `--id` pilnuje, że nikt nie podstawił całej innej federacji.
- W historii pliku każda zmiana może tylko dopisywać; skasowanie i przywrócenie wiersza też jest widoczne.
- **Ograniczenie:** konto z prawem zapisu do repozytorium może nadpisać gałąź. `kotwica --github właściciel/repo` pokazuje takie nadpisania z dziennika GitHuba, ale im nie zapobiega. Wpisy powstałe po ostatniej kotwicy nie są chronione do następnej.
