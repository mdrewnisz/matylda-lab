# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 43. Decyzji człowieka: 36 (18 zbiorczych TEST obejmujących 25 rekordów + 18 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE `hyp_b323d51ab73a`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE `hyp_ead8dc93185c`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_91b9e5c11f09`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_cfce25e82531`

### x(xy)=y (3)
- x(xy)=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_7f8b92e2ea54`
- x(xy)=y ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_9a0ea497ab4f`
- x(xy)=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_22b59982fff2`

### (yx)x=y (2)
- (yx)x=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_39d9f8174e63`
- (yx)x=y ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_8de41d093dc8`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_c78afb0c16ce`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_218e2fdd3b32`

### 0·0=1 (1)
- 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_ae9bd1fbb983`

### 0·3=1 (1)
- 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_00ff1a886e22`

### 1·1=2 (1)
- 1·1=2 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_bf0beefd1586`

### 2·1=0 (1)
- 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_302f7bad1203`

### 2·2=0 (1)
- 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_7e06a07f957b`

### 2·3=0 (1)
- 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_3bae22c92253`

### 3·0=1 (1)
- 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_f47dcc801bca`

### 3·2=0 (1)
- 3·2=0 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_3aeaf0be0886`

### 3·2=1 (1)
- 3·2=1 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_9968e1c8bded`

### 3·3=0 (1)
- 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_3bf038b6099d`

### 3·3=1 (1)
- 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_fa778625fd38`

### ma neutralny (1)
- ma neutralny ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_7e28599a8536`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_de15c4b271ea`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_5639ae48c923`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| prawo-skracalna ⇒ (yx)x=y | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_b3a73576de0a` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_d070045d5f40` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_09e3577d105d` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_689f447d9e00` |
| quasigrupa ⇒ 1·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_813d3f73750d` |
| quasigrupa ⇒ 0·2=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_11434024cd50` |
| quasigrupa ⇒ 0·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_5d0a387e83bc` |
| quasigrupa ⇒ 3·1=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_03a18a04a63d` |
| quasigrupa ⇒ 2·1=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_96a29724e1ed` |
| quasigrupa ⇒ 1·2=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_de76a4868211` |
| quasigrupa ⇒ 3·2=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_ceea7861e471` |
| quasigrupa ⇒ 1·3=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_fe9c18810ada` |
| quasigrupa ⇒ 0·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_35a1c4d84c3c` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_66b157b0b348` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_bfe4ee072ea8` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_471c55ddb5e0` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_f91ad3de31b6` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_060fbdb747a5` |
