# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| ma neutralny ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_5e438437839f` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_564ff108e182` |
| x(xy)=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_771e65087ded` |
| x(xy)=y ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_63ca924d2e51` |
| (yx)x=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_4e36299843ed` |
| 3·2=0 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_dc689a661148` |
| 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d10a5633f0e5` |
| 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_862ba933ba97` |
| 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_724117487881` |
| 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d6cc0f2adc60` |
| 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_04a291e60487` |
| 3·2=1 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_999eb2ce9b3a` |
| 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_86ea5f827220` |
| 1·1=2 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_88b178f4d5cd` |
| 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_73a4d9f4c492` |
| 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1798a61f3895` |
| x(xy)=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0431ba4ba80a` |
| lewo-skracalna ⇒ x(xy)=y | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_0e6b447bf045` |
| prawo-skracalna ⇒ (yx)x=y | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_dcbc1430e9ec` |
| (yx)x=y ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_aa0e9ec89d00` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_33f41fc441f1` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_2207bae8d303` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_bc979ec2490e` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_60e1559fd5e3` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_41562bdf4c62` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_3b0825f55485` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_cba135c24f24` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_75a4291bb78c` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_e3e74e8ef9fb` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_5bbceeba0d9a` |
| quasigrupa ⇒ 3·0=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ad167f4d6e67` |
| quasigrupa ⇒ 1·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_1bb984082897` |
| quasigrupa ⇒ 0·2=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_f3f7bba181af` |
| quasigrupa ⇒ 0·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cc1ed9210d2e` |
| quasigrupa ⇒ 3·1=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_76fe6c778e0a` |
| quasigrupa ⇒ 2·1=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_86b216b6bef4` |
| quasigrupa ⇒ 1·2=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cc10f205b323` |
| quasigrupa ⇒ 3·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7e5b9eef2e88` |
| quasigrupa ⇒ 1·3=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_f4e14f5ddf0d` |
| quasigrupa ⇒ 0·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_35525f51b5d4` |
| unipotentna xx=yy ⇒ 0·3=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_3255c81d7985` |
| unipotentna xx=yy ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_1d4796a03000` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_83d0f3d74a29` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_363295389c28` |
| 0·0=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cb1e2fea0343` |
| 3·2=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_8aeea259fa15` |
| 1·1=2 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4366f9bc6901` |
| 1·1=2 ⇒ 2·2=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_19eea623c1b4` |
| 0·3=1 ⇒ 1·2=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6cb625317644` |
| 3·0=1 ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_48387cd8ba51` |
| 0·3=1 ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_0f7b909c52be` |
| 0·3=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_880ce756c116` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_dffb301a7ef6` |
| 0·3=1 ⇒ 0·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ac9a7880662d` |
| 3·0=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_1fe7bc3e2509` |
| 3·0=1 ⇒ 2·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_9f11c56036aa` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4d8728a50465` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_411f1d1adafd` |
