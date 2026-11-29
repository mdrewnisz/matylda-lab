# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 15 (5 zbiorczych TEST obejmujących 29 rekordów + 10 pojedynczych REJECT).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_23436fa1b080`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_d69ac46d2783`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_9347450b4700`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_8f5104cab8e3`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_83a988a9ab10`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_e8acda26f73f`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_de5d8998e119`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_61c2104ae35d`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_0a23932ff713`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_35f95f0538b9`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_5ed23f641eb8`

### xy=y (11)
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_f2ba1df31e90`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_c977d9d621b8`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_3ce06cd81b19`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_088df4ac9169`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_369a987b0a30`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_11b4049553a3`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_2a30d143a360`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_349e17ece575`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_592ecd06951e`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_eed0155d1e8e`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: PUSTO_SPELNIONA) `hyp_c55ca7278481`

### quasigrupa (4)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_cf00263b6ded`
- quasigrupa ⇒ komutatywna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_cc0c34733953`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_0d0d0b38cb3d`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_4b6389bf3035`

### lewo-skracalna (2)
- lewo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_5651e59f7357`
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_d793aee51155`

### prawo-skracalna (1)
- prawo-skracalna ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_1090ab2e186a`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7ccc2759832a` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_213bf4c65c91` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_e12818ec9bbb` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a0dd83d22f77` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_beab7a92dc71` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_f5a81eb8cf08` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_021ed9cdc032` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3aff945328d4` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_16f7a5a315b4` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_b9061303b765` |
