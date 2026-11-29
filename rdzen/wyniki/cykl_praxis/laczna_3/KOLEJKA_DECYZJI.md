# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 15 (6 zbiorczych TEST obejmujących 30 rekordów + 9 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e020fd28404f`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_8c1801065980`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_245365ae8daa`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_dd13cc43046e`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_1f270d9d5a7d`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_a0e8e3f0eb91`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_3bb0fb462579`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_ff9d51f48532`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_840e52716f6d`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_0852a01151bd`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_7b143632da56`

### xy=y (11)
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_114a59ae5ba9`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e7382fa3bcca`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_673a0daff3a9`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_c3c1dcb6f26a`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_877e2542c839`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_3fbf597f2806`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_709ba4f23e7b`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_6f05b116336e`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_080635efed39`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_ae6d5ca74af7`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d5446f497745`

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_fd89ca54b59b`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_70b0cc76c4fa`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_251fbf25324a`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_03089628a0ee`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_64e853e3f9a3`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e02ab47cd0ca`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_420fe950cd24`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d39a4c9a9675`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a338acd206f3` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_45b4d15f74ed` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4fd7b3705345` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_d7fa168be705` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_389db846edcb` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3b96a9c3462e` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_da2208babe59` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_28b317b6c022` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ef19d419a4a8` |
