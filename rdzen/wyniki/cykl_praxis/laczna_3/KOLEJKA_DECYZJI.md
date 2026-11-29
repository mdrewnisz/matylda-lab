# Kolejka decyzji człowieka: H = łączna, rząd 3, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| unipotentna xx=yy ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2a61b9e08e68` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_49a16cc0dc33` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_356179f00269` |
| 1·1=0 ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ce433e3eef4c` |
| prawo-skracalna ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_e4441c28e310` |
| lewo-skracalna ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6a4477566c0c` |
| lewo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_396411ced420` |
| prawo-skracalna ⇒ ma neutralny | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_132dc171663c` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_5450cb92c7a6` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c91c6a7a8333` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3dc78511df55` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9afad205c9f3` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_f1f9ec0a77e3` |
| xy=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_109a78ff67ca` |
| xy=x ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2a820505ec62` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_06ffb643d4cd` |
| xy=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_355437d046c7` |
| xy=y ⇒ 2·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_95647460bbb9` |
| xy=x ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3118bdeacbcf` |
| xy=x ⇒ 1·2=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e90a4bc0ce41` |
| xy=y ⇒ 0·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_747b3f1a9086` |
| xy=y ⇒ 2·1=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ae541b5bd56d` |
| xy=y ⇒ 0·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1005dd546a98` |
| xy=y ⇒ 1·2=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ef04c59f75a6` |
| xy=y ⇒ lewa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b78aab879da6` |
| xy=y ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3ec7f338ab23` |
| xy=y ⇒ 1·0=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c418858a6561` |
| xy=x ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_78e1aabb1592` |
| xy=x ⇒ prawa samodystr. | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9aed4a6b59ab` |
| xy=x ⇒ 0·1=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c8e10c5e67cf` |
| xy=x ⇒ 1·0=1 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ff8dd661ed66` |
| xy=x ⇒ 0·2=0 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0c775a139946` |
| xy=x ⇒ 2·1=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_a4ac146e5d8d` |
| xy=x ⇒ 2·0=2 | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_51ca3a9a49cc` |
| x(xy)=y ⇒ xy=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b05e2dbaa862` |
| xy=y ⇒ x(xy)=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_633a905fccda` |
| (yx)x=y ⇒ xy=x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_57dc0c0a2b92` |
| xy=x ⇒ (yx)x=y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_58c768525b9e` |
| x(xy)=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_c912b7b990b1` |
| (yx)x=y ⇒ idempotentna | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_6ded9eb0ad28` |
| unipotentna xx=yy ⇒ 1·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_9cc9ace27af9` |
| unipotentna xx=yy ⇒ 2·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_af23c74128dc` |
| 1·1=0 ⇒ komutatywna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_9b2afcd460a5` |
