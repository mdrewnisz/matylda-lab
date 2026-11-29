# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 43. Decyzji człowieka: 36 (18 zbiorczych TEST obejmujących 25 rekordów + 18 pojedynczych REJECT). Dla 0 rekordów TEST co najmniej jeden zakres poza zakresem był pusty (A bez modeli w tym zakresie, więc ten zakres nic o tezie nie mówi).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE `hyp_1556abff9e91`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE `hyp_97276504f39c`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_03a45b6948a8`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_d321ee7a11db`

### x(xy)=y (3)
- x(xy)=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_5fc6c74e1957`
- x(xy)=y ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_6deb2fd1731b`
- x(xy)=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_c45e2dcf10be`

### (yx)x=y (2)
- (yx)x=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_bb50a786cf13`
- (yx)x=y ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_96cf2c68d1fd`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_09eff6ce8628`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_35023a976a4c`

### 0·0=1 (1)
- 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_aa09d1e9840e`

### 0·3=1 (1)
- 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_6040cf48dbe7`

### 1·1=2 (1)
- 1·1=2 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_33869fc45ccf`

### 2·1=0 (1)
- 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_904e5b8e1e4d`

### 2·2=0 (1)
- 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_9445b7422198`

### 2·3=0 (1)
- 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_7edbf45ba386`

### 3·0=1 (1)
- 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_4bbb46685f3b`

### 3·2=0 (1)
- 3·2=0 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_e8684a229fb1`

### 3·2=1 (1)
- 3·2=1 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_3eb7c56396b7`

### 3·3=0 (1)
- 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_c855a2db5c64`

### 3·3=1 (1)
- 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_373735b433fe`

### ma neutralny (1)
- ma neutralny ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_e636fc24e30b`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_ed0c870c3893`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_33ba4d8a0b67`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| prawo-skracalna ⇒ (yx)x=y | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e5272aa037a7` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_8ad120e676df` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_e9e941b773f1` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_879da485f5bd` |
| quasigrupa ⇒ 1·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e7c60e231006` |
| quasigrupa ⇒ 0·2=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_898d40e36079` |
| quasigrupa ⇒ 0·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_4f12ff803e88` |
| quasigrupa ⇒ 3·1=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_fa440e99892e` |
| quasigrupa ⇒ 2·1=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_36dab8ddcfcc` |
| quasigrupa ⇒ 1·2=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_3a0627039398` |
| quasigrupa ⇒ 3·2=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_d86d3c4cde93` |
| quasigrupa ⇒ 1·3=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_b056b3d542a0` |
| quasigrupa ⇒ 0·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_b7d8527eecc7` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e932aafba655` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_f80b67808d72` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_42504c3ca11b` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_0c02fe68d18f` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_dafecae69bde` |
