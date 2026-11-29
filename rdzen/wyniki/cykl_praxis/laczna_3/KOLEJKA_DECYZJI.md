# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 15 (6 zbiorczych TEST obejmujących 30 rekordów + 9 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_fba8647802b0`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_569adb4f13f6`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_489556ab0b9e`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_709430c4da5e`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_ac7d7af617d3`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d8e6a3f1aa2d`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_76269175dd88`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_f5b281516058`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_cd78d53f9c07`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_8889426bb87e`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_a3e301b87418`

### xy=y (11)
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_8b183ecfc13d`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_b608e7274f3d`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_9f86e578b490`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_0b76042b2a27`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_42375bf51476`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_f29c5b65bbe0`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d79a56b02748`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_bb7214629e30`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_4a680eec1b5f`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_1397081d0cdf`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_06b48671b66e`

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_550a00d258f3`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d5e0e5c1164f`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_1188e2bff04a`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_42c96df04a06`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_8cfc51f13f04`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_6ab5d591d7ce`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_4e3d89e27dfa`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_beacce289151`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a8a446c57c79` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_353297d9f8e8` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a86da4dde495` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_9b9a003b2470` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_d854fda231e7` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_d0bb5730efd2` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_aae68755211e` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_13eae586751d` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c464ec43702e` |
