# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 43. Decyzji człowieka: 36 (18 zbiorczych TEST obejmujących 25 rekordów + 18 pojedynczych REJECT).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE `hyp_18c113b73ab7`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE `hyp_49a71b229252`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_a19454803feb`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_50e1f2b615fa`

### x(xy)=y (3)
- x(xy)=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_47d4a0340017`
- x(xy)=y ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_5cc057dd80a6`
- x(xy)=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_50b9fef33fc6`

### (yx)x=y (2)
- (yx)x=y ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_e8123c0197ee`
- (yx)x=y ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE `hyp_bbc084da4126`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_faddc28701da`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_7ccebe4cd036`

### 0·0=1 (1)
- 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_876dbbe55f46`

### 0·3=1 (1)
- 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_3cff8fd5f057`

### 1·1=2 (1)
- 1·1=2 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_4b0719376eee`

### 2·1=0 (1)
- 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) — NIEOBALONA_W_ZAKRESIE `hyp_ef3519d7af4b`

### 2·2=0 (1)
- 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_769c99fd4899`

### 2·3=0 (1)
- 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_eee7e5919d2b`

### 3·0=1 (1)
- 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_8d17bb36b75a`

### 3·2=0 (1)
- 3·2=0 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_f67c13ba887c`

### 3·2=1 (1)
- 3·2=1 ⇒ elastyczna x(yx)=(xy)x — NIEOBALONA_W_ZAKRESIE `hyp_5bdae4aa4c92`

### 3·3=0 (1)
- 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_6de0457ddb34`

### 3·3=1 (1)
- 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y — NIEOBALONA_W_ZAKRESIE `hyp_f3b6e977b705`

### ma neutralny (1)
- ma neutralny ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE `hyp_4ea822933b77`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_cc01e485bb14`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE `hyp_eab4620a882d`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| prawo-skracalna ⇒ (yx)x=y | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_c67c31779f57` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_4053b615ed12` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_f491b6a60a8a` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | — | REJECT | REJECT/REDUNDANT | `hyp_231b6a7e164b` |
| quasigrupa ⇒ 1·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_adb8ebdcfad7` |
| quasigrupa ⇒ 0·2=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_c66b55526b2b` |
| quasigrupa ⇒ 0·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_3e3b472ea89b` |
| quasigrupa ⇒ 3·1=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_0db6f925b167` |
| quasigrupa ⇒ 2·1=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_809f117c4682` |
| quasigrupa ⇒ 1·2=3 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_816ada47d9c6` |
| quasigrupa ⇒ 3·2=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_e1438d702393` |
| quasigrupa ⇒ 1·3=2 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_02d6ddc0ab69` |
| quasigrupa ⇒ 0·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_080c1a773de3` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_0491664e1983` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_085c4f6fdba6` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_2ace26442787` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_75dad1fe83f2` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | OBALONA | — | REJECT | REJECT/FALSIFIED | `hyp_7af79a34e56a` |
