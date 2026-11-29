# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 43. Decyzji człowieka: 36 (18 zbiorczych TEST obejmujących 25 rekordów + 18 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE `hyp_bffd5921edcb`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE `hyp_1842795e782e`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_bb0447a06ce8`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_c5227232a496`

### x(xy)=y (3)
- x(xy)=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_1c58e3acfe60`
- x(xy)=y ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_2b73fde97fd1`
- x(xy)=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_775b1b387b79`

### (yx)x=y (2)
- (yx)x=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_b6a1a4274ecd`
- (yx)x=y ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_e12b43565e7c`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_eed94ee64631`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_793f740ed754`

### 0·0=1 (1)
- 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_7812e22f5f2b`

### 0·3=1 (1)
- 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_3d5757508af7`

### 1·1=2 (1)
- 1·1=2 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_287782a09f26`

### 2·1=0 (1)
- 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_e7cc4336685c`

### 2·2=0 (1)
- 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_e4d4de091a39`

### 2·3=0 (1)
- 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_c7d4e5fd8f0b`

### 3·0=1 (1)
- 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_34bf33f479a7`

### 3·2=0 (1)
- 3·2=0 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_f267e78d7755`

### 3·2=1 (1)
- 3·2=1 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_c9f3985b70f5`

### 3·3=0 (1)
- 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_da293f1ab7fa`

### 3·3=1 (1)
- 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_31646d6ad6a6`

### ma neutralny (1)
- ma neutralny ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_93aefebff66a`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_50b07ce9f8be`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_39abee80cc46`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| prawo-skracalna ⇒ (yx)x=y | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_a1568896392f` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_3b8ce18adf82` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_a080726b8707` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_3abbc858e3ee` |
| quasigrupa ⇒ 1·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_db9068c6a67a` |
| quasigrupa ⇒ 0·2=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_93ba218c3cb0` |
| quasigrupa ⇒ 0·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_2ec5818d9b6d` |
| quasigrupa ⇒ 3·1=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e4af57649f01` |
| quasigrupa ⇒ 2·1=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_83ff7085bbcb` |
| quasigrupa ⇒ 1·2=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_13d3b38a82ae` |
| quasigrupa ⇒ 3·2=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e593fbff467a` |
| quasigrupa ⇒ 1·3=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_942b96e3846c` |
| quasigrupa ⇒ 0·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e735611c72e4` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_78136e5d4999` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_c9e790edad7f` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_f507590feeaa` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_6a0f7c28c0d8` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_69a0f58393b8` |
