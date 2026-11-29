# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

Rekordów czekających: 39. Decyzji człowieka: 17 (5 zbiorczych TEST obejmujących 27 rekordów + 12 pojedynczych REJECT). Dla 0 rekordów TEST test poza zakresem był pusty (A puste w próbce).

## Decyzje zbiorcze TEST (po przesłance A)

Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).

### xy=x (11)
- xy=x ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_37313e17fff2`
- xy=x ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_6910bc78869e`
- xy=x ⇒ 1·2=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_b61cad722b68`
- xy=x ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_b034d6b0fc65`
- xy=x ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_31e31410fb6b`
- xy=x ⇒ 0·1=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_01afd2a25053`
- xy=x ⇒ 1·0=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_7b47a4e93525`
- xy=x ⇒ 0·2=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_090fb115a71a`
- xy=x ⇒ 2·1=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_f61e36adf63c`
- xy=x ⇒ 2·0=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_0f6c54c5a718`
- xy=x ⇒ (yx)x=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e3893462e1c3`

### xy=y (11)
- xy=y ⇒ idempotentna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_659de1b8abc0`
- xy=y ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_ad030990753f`
- xy=y ⇒ 2·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_55aea0f1b07c`
- xy=y ⇒ 0·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_5477b109503a`
- xy=y ⇒ 2·1=1 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_c11dc23fabb8`
- xy=y ⇒ 0·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e787866dd246`
- xy=y ⇒ 1·2=2 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_b50ce761a8ba`
- xy=y ⇒ lewa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_52a45b2aeadb`
- xy=y ⇒ prawa samodystr. — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_5532e4242274`
- xy=y ⇒ 1·0=0 — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_c77f1ec141c1`
- xy=y ⇒ x(xy)=y — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_3563d42890b9`

### quasigrupa (3)
- quasigrupa ⇒ ma neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_f818521e0192`
- quasigrupa ⇒ lewo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e381bab5807a`
- quasigrupa ⇒ prawo-skracalna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_181dbe2bf881`

### lewo-skracalna (1)
- lewo-skracalna ⇒ ma lewy neutralny — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_3b9bf809ad42`

### unipotentna xx=yy (1)
- unipotentna xx=yy ⇒ medialna — NIEOBALONA_W_ZAKRESIE (poza zakresem: NIEOBALONA_W_ZAKRESIE) `hyp_e2f35bc8c933`

## Decyzje pojedyncze

| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |
|---|---|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_2014b397bbe7` |
| quasigrupa ⇒ komutatywna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3f68cbc56b49` |
| 1·1=0 ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_76cd5aac2ebc` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_65f97ed957cc` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3fa9a9d63eee` |
| lewo-skracalna ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_b1a968232981` |
| prawo-skracalna ⇒ medialna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cc934a445430` |
| x(xy)=y ⇒ xy=y | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_98b3660e6608` |
| (yx)x=y ⇒ xy=x | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3e0084e396b6` |
| x(xy)=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_bbb7559182aa` |
| (yx)x=y ⇒ idempotentna | OBALONA | NIEOBALONA_W_ZAKRESIE | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_b47edce4e0e6` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | OBALONA | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_09e6ea103b87` |
