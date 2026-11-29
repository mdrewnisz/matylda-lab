# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2fe929cb8ca6` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_48bd89b3bcd9` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_de3169e739ae` |
| 1·1=0 ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c3e4a6bb75a7` |
| prawo-skracalna ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_b5f13f10a4d4` |
| lewo-skracalna ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3c395ce6820c` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_9f3c5d60dd6c` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_68d346a1112f` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_65ece108d6f3` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9afd2dde64ea` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2a73aa3f3c33` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ba85ae46d82e` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1bc5a7eac3d1` |
| xy=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_6e36e79e25a5` |
| xy=x ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1f942168985f` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_889304fc7309` |
| xy=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_990fd4f792b8` |
| xy=y ⇒ 2·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2496cd394270` |
| xy=x ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_03146234e51b` |
| xy=x ⇒ 1·2=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_caf79a7cc18b` |
| xy=y ⇒ 0·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_7474e372d709` |
| xy=y ⇒ 2·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2516adb4913c` |
| xy=y ⇒ 0·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_8e44cae35b61` |
| xy=y ⇒ 1·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e70e0e110110` |
| xy=y ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1019e658c410` |
| xy=y ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2908b991cea5` |
| xy=y ⇒ 1·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_934a0e856490` |
| xy=x ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_7bffd5561d8e` |
| xy=x ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e4859a225ab0` |
| xy=x ⇒ 0·1=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e270dffd5c3c` |
| xy=x ⇒ 1·0=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_447431934f2e` |
| xy=x ⇒ 0·2=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_79b0c1d03ca6` |
| xy=x ⇒ 2·1=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_8046f256974e` |
| xy=x ⇒ 2·0=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9d08c8bc18a9` |
| x(xy)=y ⇒ xy=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9409f4ff7daa` |
| xy=y ⇒ x(xy)=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_117a6a0c84b1` |
| (yx)x=y ⇒ xy=x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_aa59ef7ecb48` |
| xy=x ⇒ (yx)x=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_cb2df0c20ded` |
| x(xy)=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_f7f6b4975f86` |
| (yx)x=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_d4c208cf18a2` |
| unipotentna xx=yy ⇒ 1·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4f2e10dc2255` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c66edaf51ba9` |
| 1·1=0 ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4040331f8d3b` |
