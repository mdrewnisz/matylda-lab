# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| ma neutralny ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3cb6ff8c92bb` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_18eb1b90184b` |
| x(xy)=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e16d9f011101` |
| x(xy)=y ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_21d58f4b8ee0` |
| (yx)x=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3bb998855f2b` |
| 3·2=0 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_619f23e7da46` |
| 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_b6d4247743cd` |
| 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2258dd7f6018` |
| 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_04c5eec8babb` |
| 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2aed86f04eab` |
| 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_afe9e1ab92ef` |
| 3·2=1 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c2f2bbf63697` |
| 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_75d44e8cab62` |
| 1·1=2 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d788cc77e6f5` |
| 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_ee09883ad598` |
| 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_bb2b4a4a757f` |
| x(xy)=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0f9fb8c97ed1` |
| prawo-skracalna ⇒ (yx)x=y | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_866c24b657b2` |
| (yx)x=y ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c2152e0d4ffa` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9f43b890c125` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_153f2aea1708` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_8f2b18dd1d69` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2a0f12ea36ab` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_99a2e78f3c6f` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0f27d262203c` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_c10857b35d09` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_3a077863105e` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_6d0dd0adcab1` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_b4514d688c73` |
| quasigrupa ⇒ 1·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_1fba80003243` |
| quasigrupa ⇒ 0·2=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cc1099caef39` |
| quasigrupa ⇒ 0·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_5c756ec09d1f` |
| quasigrupa ⇒ 3·1=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7f583b3ee2de` |
| quasigrupa ⇒ 2·1=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_de8eb92e1e64` |
| quasigrupa ⇒ 1·2=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7bf741b4e32c` |
| quasigrupa ⇒ 3·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ee3e3a611ed6` |
| quasigrupa ⇒ 1·3=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7598ed9e3daa` |
| quasigrupa ⇒ 0·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_40e8a1905155` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_54cad8907f99` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_435648bf03dc` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_f0c6d5adafb0` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_63066812b479` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_d9e66a9812cc` |
