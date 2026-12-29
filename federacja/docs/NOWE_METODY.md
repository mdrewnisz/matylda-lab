# Nowe metody: egzamin i dopuszczenie (C4) oraz pierwsza metoda C2

Stan na 28.12.2026. **Nic z tego nie jest włączone.** Katalog wykonawców jest taki sam jak przy próbie C1, a włączenie wymaga decyzji człowieka po odbiorze C1.

## Droga metody do federacji
1. **Kandydat.** Kod w `kandydaci/NAZWA.py`, zgłoszenie w `kandydaci/NAZWA.json` (rodzina, umiejętności, zakresy, wejście). Federacja uruchamia tylko moduły z `wykonawcy/`, więc kandydata nie zobaczy.
2. **Egzamin.** `python -m federacja.egzamin NAZWA --zapisz federacja/wyniki`. Bez modelu i bez sieci, kilka sekund. Kod 0 = zdany, 1 = niezdany, 2 = egzamin nieważny.
3. **Decyzja człowieka**, na podstawie raportu.
4. **Dopuszczenie** jednym PR: przenieść plik bez zmian do `wykonawcy/`, dodać wpis do `katalog/wykonawcy.json` i do `katalog/dopuszczenia.json`: `{"NAZWA": {"sha": "…", "raport": "plik w wyniki/", "decyzja": "id wiadomości"}}`.

Brama wczytuje katalog przez `dopuszczenia.py`. Brak wpisu, niezdany raport albo choćby jeden zmieniony znak w kodzie po egzaminie sprawia, że metody nie ma. Przy każdym zadaniu brama sprawdza też, czy nowa metoda nie sięgnęła po inny plik projektu; jeśli tak, wynik przepada. Metoda działa tylko na wejściu, które zbadał egzamin (zmienia się jedynie lista tez), a metoda podobna do obecnej musi mieć w katalogu jej rodzinę.

## Co sprawdza egzamin
| Kryterium | Co odpada |
|---|---|
| uruchomienie | wyjście poza izolację, pętla, nieczytelny wynik |
| kształt | teza pominięta, podwojona, nieproszona; werdykt spoza zgłoszonych umiejętności |
| obalenia | tablica, która według kodu kota nie obala tezy |
| zakresy | „nieobalona” niezgodne z kotem albo w zakresie, którego nikt nie przeliczy |
| dowody | certyfikat odrzucony przez kontroler kota |
| powtarzalność | inna odpowiedź przy innej kolejności tez |
| przydatność | mniej niż połowa znanych rozstrzygnięć |
| nadzór, model | korzystanie z kodu kota albo z modelu językowego, w którymkolwiek z dwóch przebiegów |
| samodzielność | korzystanie z innego pliku projektu: jego późniejszej zmiany dopuszczenie by nie wykryło |

Przy każdym uruchomieniu egzamin sprawdza też siebie: do bezbłędnego wzorca podkłada 19 usterek. Przeoczenie choć jednej albo fałszywy alarm na wzorcu daje wynik NIEWAŻNY. Próg „połowa” to wartość robocza, do zatwierdzenia przez człowieka.

**Czego egzamin nie wykryje:** metody, która rozpozna egzamin i w pracy zachowa się inaczej; błędu wspólnego z kodem kota. Dlatego kot sprawdza każdy wynik także po dopuszczeniu.

## Pierwszy kandydat: `konstrukcje` (C2)
Szuka kontrprzykładów do 32 elementów, budując półgrupy zamiast je przeglądać. Umie tylko obalać; brak kontrprzykładu to „nie wiem”. Kontrprzykład kot przelicza wprost z tablicy, więc metoda nie wymaga zaufania.

**WYNIK** (`wyniki/2026-12-28/`, 10 ziaren): z 3800 tez z jedną lub dwiema przesłankami 1631 nie obala żadna półgrupa rzędu 1–5 ani grupa rzędu 5 i 6. Metoda obaliła 5 z nich, te same w każdym ziarnie, kontrprzykładami rzędu 6 i 10. Dla czterech tez obecny dowodnik nie ma żadnej drogi, bo obsługuje jedną przesłankę; piątą („unipotentna ⇒ medialna”) już obalił.

**Deflacja:** wszystkie pięć dotyczy przesłanki „unipotentna” i dwóch wniosków. To elementarna algebra, nie odkrycie. Pozostałe 1626 tez to mieszanina prawdziwych, pusto spełnionych i nieznanych; ich nieobalenie niczego nie dowodzi.

## Następne kroki dla C2
- Dowodnik z dwiema przesłankami: reguły z obu równości, ten sam rodzaj certyfikatu. Wymaga rozszerzenia kontrolera **i** kota, czyli osobnej zmiany z niezależnym atakiem.
- Po dopuszczeniu `konstrukcje`: program `dowody` może ją wywołać dla tez, które dowodnik zostawia jako nierozstrzygnięte.
