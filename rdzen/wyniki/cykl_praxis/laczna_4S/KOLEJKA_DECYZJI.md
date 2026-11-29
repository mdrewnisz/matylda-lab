# Kolejka decyzji człowieka: H = łączna, rząd 4S, ziarno 0

Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).
Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.

| teza | werdykt weryfikatora | recenzja | propozycja | id |
|---|---|---|---|---|
| ma neutralny ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_33433cca114c` |
| unipotentna xx=yy ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e94dc64dc663` |
| x(xy)=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_8c572989e7f8` |
| x(xy)=y ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_38af2f4ac5ae` |
| (yx)x=y ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_5b5d58a85e7a` |
| 3·2=0 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1778771f352e` |
| 2·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_0106debfa8ca` |
| 2·1=0 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_916ccbc03079` |
| 3·3=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d976e9809b3d` |
| 2·2=0 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_f7011b32c51a` |
| 0·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_bd07b1d22f97` |
| 3·2=1 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_9b2504752e6c` |
| 3·3=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d95f4b7c6f6e` |
| 1·1=2 ⇒ elastyczna x(yx)=(xy)x | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_096c447e2fb2` |
| 0·3=1 ⇒ prawa alternat. (yx)x=y(xx) | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_745f7318c922` |
| 3·0=1 ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d5cc81b57de4` |
| x(xy)=y ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_083b1ac3d628` |
| lewo-skracalna ⇒ x(xy)=y | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_30f841780991` |
| prawo-skracalna ⇒ (yx)x=y | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_fd076aaff2eb` |
| (yx)x=y ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_42dc30ed00ef` |
| lewo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_e447c1055c8f` |
| lewo-skracalna ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_4de0912fcef7` |
| prawo-skracalna ⇒ medialna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_1d295842d4a3` |
| quasigrupa ⇒ ma neutralny | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_8ab8ba44dd4b` |
| quasigrupa ⇒ komutatywna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_7b47e6e37e82` |
| quasigrupa ⇒ lewo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_fd182b4f6cd8` |
| quasigrupa ⇒ prawo-skracalna | NIEOBALONA_W_ZAKRESIE | TEST | TEST | `hyp_d998daf37d5f` |
| lewo-skracalna ⇒ ma idempotent | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_a91e98d0184b` |
| prawo-skracalna ⇒ lewa alternat. x(xy)=(xx)y | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_f8c712eaff7a` |
| quasigrupa ⇒ ma lewy neutralny | NIEOBALONA_W_ZAKRESIE | REJECT | REJECT/REDUNDANT | `hyp_018719f0a8bf` |
| quasigrupa ⇒ 3·0=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_cc179d15234b` |
| quasigrupa ⇒ 1·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_50e12b85da7e` |
| quasigrupa ⇒ 0·2=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_65282713cc72` |
| quasigrupa ⇒ 0·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ff3646848890` |
| quasigrupa ⇒ 3·1=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_2df134f2fc8f` |
| quasigrupa ⇒ 2·1=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_5fcc7eccb2ea` |
| quasigrupa ⇒ 1·2=3 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6ddc763e0d02` |
| quasigrupa ⇒ 3·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_29d8493bb6ae` |
| quasigrupa ⇒ 1·3=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_04365122a25e` |
| quasigrupa ⇒ 0·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_82cacd359545` |
| unipotentna xx=yy ⇒ 0·3=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_1a2b5e6a91fa` |
| unipotentna xx=yy ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_eb4c7da85238` |
| unipotentna xx=yy ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_d6cfc3dd6b0a` |
| unipotentna xx=yy ⇒ 3·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6f164f7eff4c` |
| 0·0=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_692e6a3af0c4` |
| 3·2=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_4223d19082eb` |
| 1·1=2 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c71537f9ce2c` |
| 1·1=2 ⇒ 2·2=2 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_c332eb34ccca` |
| 0·3=1 ⇒ 1·2=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_5bb9167f3d87` |
| 3·0=1 ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_ed5edcd9a0b2` |
| 0·3=1 ⇒ 1·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a7f4a9059c39` |
| 0·3=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_a4dd2c64717c` |
| 0·3=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_0f9e3a2fcdf9` |
| 0·3=1 ⇒ 0·2=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_6e797e37792e` |
| 3·0=1 ⇒ medialna | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_7eb4894e3292` |
| 3·0=1 ⇒ 2·0=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_08eb8e6885e2` |
| 3·0=1 ⇒ 1·1=1 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_e830752ceb06` |
| 3·0=1 ⇒ 0·1=0 | OBALONA | REJECT | REJECT/FALSIFIED | `hyp_74734a5360c5` |
