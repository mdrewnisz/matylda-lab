# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0a0ccb7fb8ea` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_665448058ef3` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_022fdbd65499` |
| 1·1=0 ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b9000b88ddc2` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_0e3c14d447ed` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_fb89c50c71ff` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_e1147f580f6a` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_bfbe3f975e76` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b28585a11893` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_6a5d969e421d` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_eb828b95d026` |
| xy=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2ed81e1a1abb` |
| xy=x ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_4ae8464adc24` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d86384cf6ac0` |
| xy=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_96c913ef80b2` |
| xy=y ⇒ 2·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_a570f0514f58` |
| xy=x ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b74d230212a4` |
| xy=x ⇒ 1·2=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_37f1e072d1e9` |
| xy=y ⇒ 0·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_03270295920b` |
| xy=y ⇒ 2·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_4da551a0238f` |
| xy=y ⇒ 0·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_bc2ba9bb7354` |
| xy=y ⇒ 1·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_777a33b20d96` |
| xy=y ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_67ae399c86ff` |
| xy=y ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3063f2176b0d` |
| xy=y ⇒ 1·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_40534ce50d20` |
| xy=x ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1ab7aae8ae4c` |
| xy=x ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_7659ac9b6b75` |
| xy=x ⇒ 0·1=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c14b180586a4` |
| xy=x ⇒ 1·0=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3aa55850f252` |
| xy=x ⇒ 0·2=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_07cb5a9241fa` |
| xy=x ⇒ 2·1=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_02badd0ffd0e` |
| xy=x ⇒ 2·0=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_90e5a9e1aae0` |
| x(xy)=y ⇒ xy=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_6afdbb72dbe9` |
| xy=y ⇒ x(xy)=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ef8717f8975e` |
| (yx)x=y ⇒ xy=x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_faab27de5c91` |
| xy=x ⇒ (yx)x=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_7fb5aec78ef5` |
| x(xy)=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_813ba4cbb20a` |
| (yx)x=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_08e2534ab569` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_2542bc1c212b` |
