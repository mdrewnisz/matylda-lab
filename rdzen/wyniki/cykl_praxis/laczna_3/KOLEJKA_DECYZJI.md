# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 17 (5 zbiorczych TEST obejmujących 27 rekordów + 12 pojedynczych REJECT). Dla 23 rekordów TEST co najmniej jeden zakres poza zakresem był pusty (A bez modeli w tym zakresie, więc ten zakres nic o tezie nie mówi).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
Uwaga: dla 11 z 11 tez A jest puste w co najmniej jednym zakresie poza zakresem; ten zakres nic o nich nie mówi (G5/G6 = tylko grupy).
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_9a2de1f9042e`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_a9f7c6b76222`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_6ea8ea78841f`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_fe5fc521c1f4`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_afe89158f6f7`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_22fafba74e21`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_8a73eb688724`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_c39ffca11e4d`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_95f3bf0f8cf2`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_da768ba52e6c`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_1fe7077b872e`

### xy=y (11)
Uwaga: dla 11 z 11 tez A jest puste w co najmniej jednym zakresie poza zakresem; ten zakres nic o nich nie mówi (G5/G6 = tylko grupy).
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_46525cf56469`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_fc3c560976b4`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_888c3ae66cc4`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_862be670c8e8`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_69dfa82b1367`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_2942d673262d`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_f602f91cecc9`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_2ed076899265`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_6e02daefa1a0`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_060bb0563758`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_d18616f74877`

### quasigrupa (3)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE) `hyp_6fdad7dacf3f`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE) `hyp_19e21e097f0b`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE) `hyp_3e6a122c59df`

### lewo-skracalna (1)
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE) `hyp_b8855567ca60`

### unipotentna xx=yy (1)
Uwaga: dla 1 z 1 tez A jest puste w co najmniej jednym zakresie poza zakresem; ten zakres nic o nich nie mówi (G5/G6 = tylko grupy).
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: 4L: NIEOBALONA_W_ZAKRESIE, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA) `hyp_675f5af76ae9`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_0eebe44d7a29` |
| quasigrupa ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a8015dfa7a33` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: NIEOBALONA_W_ZAKRESIE, G6: OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3a15a9df36ab` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | 4L: OBALONA, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/FALSIFIED | `hyp_492fab5e84a0` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | 4L: OBALONA, G5: NIEOBALONA_W_ZAKRESIE, G6: NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/FALSIFIED | `hyp_320cb94dd787` |
| lewo-skracalna ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: OBALONA | REJECT | REJECT/FALSIFIED | `hyp_57b9df0ea55e` |
| prawo-skracalna ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: NIEOBALONA_W_ZAKRESIE, G5: NIEOBALONA_W_ZAKRESIE, G6: OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c68c6f49cc8e` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_4683b8dfff8a` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_38db57f370b0` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_e357dca46d0c` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_bb4e7cd8c1ca` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | 4L: OBALONA, G5: PUSTO_SPELNIONA, G6: PUSTO_SPELNIONA | REJECT | REJECT/FALSIFIED | `hyp_1d1cb6789cdd` |
