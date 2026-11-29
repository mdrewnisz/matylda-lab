# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 15 (6 zbiorczych TEST obejmujących 30 rekordów + 9 pojedynczych REJECT). Dla 22 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
Uwaga: dla 11 z 11 tez A jest puste w drugim zakresie; test poza zakresem nic o nich nie mówi.
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_861de2ec78ce`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_b46d29eb04e1`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_b4024914f1fb`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_206160e71ad8`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_9ed11da11af7`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_62bc9b6297ec`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_a0ef0cbb08b0`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_06ccb57cbdc6`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_1ee13afb2d36`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_cd9d476a524d`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_0a7c68ada57a`

### xy=y (11)
Uwaga: dla 11 z 11 tez A jest puste w drugim zakresie; test poza zakresem nic o nich nie mówi.
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_40f4c3047cac`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_1d3d9960563b`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_016b22265d88`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_24b4716a8b21`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_391fe34c1c5c`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_45ce7986569f`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_46f15d020a31`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_35b5dba96c31`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_1b2c45f0a938`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_a60118048984`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_3148cf9bfadc`

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_276201c827fb`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_cce0aaf6bbff`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_edcd24371c43`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_86dfebc56a08`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_06fdb43eaa46`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_53f8af3d199d`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_a559583c775f`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_533572d5c431`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_fb0ca42bb41a` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a81c3e45efb0` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6557b16ee5f5` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_57c9337393e2` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c10d45d275f7` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_bea413a95080` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_015fa13991d8` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_768883d2a2fa` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_98125c5fbafb` |
