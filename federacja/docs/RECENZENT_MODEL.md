# Recenzent-model: benchmark przed dopuszczeniem

**Stan: gotowy zestaw i ocena. Żaden model nie był uruchamiany ani badany.** Zgodnie z decyzją z 27.12.2026 model może zostać recenzentem dopiero po benchmarku, a i wtedy nie zatwierdza wyników: tylko zgłasza zastrzeżenia.

## Co jest w zestawie
144 krótkie raporty: 72 poprawne i 72 z jednym błędem, po 8 z każdego z 9 rodzajów. Każdy rodzaj ma tyle samo poprawnych odpowiedników z tego samego wzoru.

| Raport | Podłożone błędy |
|---|---|
| sprawdzenie w skończonym zakresie | za szeroki zakres, pusta przesłanka, pozorna niezależność, odwrócona implikacja |
| kontrprzykład z tablicą | tablica nie obala tezy, działanie nie jest łączne |
| dowód krok po kroku | krok, który nie wynika z przesłanki |
| eksperyment z planem | niespełnione kryterium, pominięte pary |

Prawdziwość etykiet sprawdza w testach osobny program, który czyta tylko tekst raportu i liczy wszystko od nowa. Zgodność na 8 ziarnach (1152 raporty) jest pełna.

## Jak użyć
1. Wylosuj ziarno i nie podawaj go modelowi. Klucz odpowiedzi wynika z ziarna i nie jest nigdzie zapisany. Kod jest publiczny, więc model nie może mieć dostępu do tego repozytorium.
2. `python -m federacja.recenzja_modelu pytania PYTANIA --ziarno N` zapisuje 12 paczek tekstu.
3. Każdą paczkę wklej w nowej rozmowie, a odpowiedzi zapisz do pliku.
4. `python -m federacja.recenzja_modelu ocena ODPOWIEDZI.txt --ziarno N`. Kod 0 = próg osiągnięty.

Jedno ziarno służy do jednej próby jednego modelu. Po poprawianiu polecenia dla modelu potrzebne jest nowe.

## Progi robocze
Czułość co najmniej 80%, w każdym rodzaju co najmniej 50%, fałszywych alarmów najwyżej 10%. Brak odpowiedzi liczy się na niekorzyść. **Progi trzeba zatwierdzić przed pierwszą próbą.** Przy 72 raportach przedział niepewności ma około ±9 punktów procentowych.

Punkt odniesienia (`podstawa`): recenzent, który patrzy tylko na słowa, ma na ziarnach 1–5 czułość 46–54% i 24–31% fałszywych alarmów.

## Czego nie pokaże
Raporty są krótkie i ułożone z szablonów, a wszystkie te błędy umie znaleźć zwykły kod. Zdany benchmark znaczy, że model nie przeocza prostych rzeczy. Nie znaczy, że znajdzie błąd w pomyśle albo w nieznanej metodzie, a właśnie do tego recenzent byłby najbardziej potrzebny (**HIPOTEZA** do osobnego sprawdzenia).
