# Praca równoległa (C3)

**Stan: gotowa, wyłączona.** Domyślnie agenci programu pracują po kolei. Włącza ją operator: `Federacja(..., rownolegle=4)`, tylko w piaskownicy.

## Jak działa
Program zleca paczkę do 12 niezależnych zadań (`zlec_wiele`). Równolegle biegną tylko procesy agentów, każdy we własnej izolacji i katalogu. Zgody polityki, zapisy w audycie i rozliczenia robi po kolei jeden wątek rady, w kolejności zleceń, a nie w kolejności końca. Dlatego numery wykonań i statusy wychodzą takie same jak przy pracy po kolei.

- **Uprawnienia bez zmian.** Obowiązują te same limity karty: zadania, obliczenia i liczba agentów. Program nie ma wpływu na to, ilu agentów pracuje naraz.
- **Budżet:** nowe zadanie rusza obok innych dopiero wtedy, gdy dzierżawa pokrywa także najgorsze zużycie trwających. W przeciwnym razie czeka.
- **Pytania innych programów** idą zawsze pojedynczo, bo ich limit liczy się z zapisanych wykonań.
- **Błąd jednego zadania** nie zabiera pozostałych. Przekroczenie katalogów pracy albo brak miejsca na dysku kończy całą paczkę.

## Wyniki
**WYNIK** (`wyniki/2026-12-28/rownolegle_c3.jsonl`, 7 ziaren, po 48 wykonań w każdym przebiegu): statusy, treść wyników i wpisy audytu były w każdej parze identyczne poza czasami i skrótami; 0 wet kota. Cztery procesy na czterech rdzeniach skracały rundy 2,6–3,1 raza przy tym samym zużyciu procesora.

Powtórzenie: `python -m federacja.proba_rownolegla 1 2`. Testy: `tests/test_rownolegle.py`.

## Ograniczenia
- Programy pracują nadal jeden po drugim; równolegli są tylko agenci wewnątrz jednego programu.
- Prawdziwe programy (`algebra`, `polgrupy`, `dowody`) jeszcze nie używają paczek.
- Zabicie rady w środku paczki traci do kilku niezapisanych wykonań zamiast jednego, razem z ich zużyciem. Stan pozostaje spójny (jest na to test).
- Gdy budżet się kończy, zestaw odmówionych zadań zależy od zmierzonego czasu, tak samo jak przy pracy po kolei.
- **Nie było niezależnego ataku** na ten kod, tylko atak autora (`ATAK_AUTORA_C2-C5.md`). Zmieniono przy nim także drogę pojedynczego zlecenia (wspólny kod), więc przed włączeniem do codziennej pracy potrzebna jest osobna runda ataku.
