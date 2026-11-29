# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 43. Decyzji człowieka: 36 (18 zbiorczych TEST obejmujących 25 rekordów + 18 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE `hyp_b2645d43bc55`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE `hyp_009e3d6e5bf0`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_1aa88a5d5b15`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_65351a19c360`

### x(xy)=y (3)
- x(xy)=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_af359466f40f`
- x(xy)=y ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_bb58458afb57`
- x(xy)=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_4d264ced1970`

### (yx)x=y (2)
- (yx)x=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_7c8f6e1953bd`
- (yx)x=y ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_6202dd4406fe`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_0e986bded46f`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_16ec72ac4c18`

### 0·0=1 (1)
- 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_f50db3e2688a`

### 0·3=1 (1)
- 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_a51240832ac1`

### 1·1=2 (1)
- 1·1=2 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_0c6f2f842580`

### 2·1=0 (1)
- 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_2316305f51cf`

### 2·2=0 (1)
- 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_6b10f0f0a646`

### 2·3=0 (1)
- 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_6e4a4406b2cb`

### 3·0=1 (1)
- 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_8302d566db4b`

### 3·2=0 (1)
- 3·2=0 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_8508f0b8939a`

### 3·2=1 (1)
- 3·2=1 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_2e8664993579`

### 3·3=0 (1)
- 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_d0e6fcb2ec76`

### 3·3=1 (1)
- 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_7d70ea978fd1`

### ma neutralny (1)
- ma neutralny ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_cb50cd9436a1`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_9a04e257aa94`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_f2b7444a5222`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| prawo-skracalna ⇒ (yx)x=y | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_bcf458fa9aa0` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_f3060511b3b3` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_6fab5a6b7c5f` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_0d8906ed2956` |
| quasigrupa ⇒ 1·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_7e9316318800` |
| quasigrupa ⇒ 0·2=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_def21c90c92b` |
| quasigrupa ⇒ 0·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_005c7688758c` |
| quasigrupa ⇒ 3·1=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_7f84802e0178` |
| quasigrupa ⇒ 2·1=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_d5c5c7ab067d` |
| quasigrupa ⇒ 1·2=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_a5d251369766` |
| quasigrupa ⇒ 3·2=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e3889f97e6a6` |
| quasigrupa ⇒ 1·3=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_473f1c88a7b6` |
| quasigrupa ⇒ 0·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_28708e09a237` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_603e0ca01e25` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_4d7c6ab68e31` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_80cd3a058046` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_251b540f36f9` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_fc4287d70495` |
