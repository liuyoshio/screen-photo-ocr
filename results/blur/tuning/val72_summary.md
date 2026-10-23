# Held-out train check (val72): 72 photos, 36 dark (21 code_dark)

Mean Tesseract CER (gate applied post hoc where "+gate"):

| config | all | dark | light |
|---|---|---|---|
| ad_chosen | 0.312 | 0.284 | 0.341 |
| ad_chosen+gate | 0.306 | 0.256 | 0.356 |
| ad_chosen+gate+ocrsel | 0.272 | 0.227 | 0.316 |
| ad_grad5e-3 | 0.304 | 0.274 | 0.334 |
| ad_grad5e-3+gate | 0.305 | 0.244 | 0.367 |
| ad_kernel_panfinal | 0.338 | 0.272 | 0.404 |
| ad_kernel_panfinal+gate | 0.347 | 0.267 | 0.427 |
| ad_nosat_chosen | 0.288 | 0.288 | nan |
| ad_pix0 | 0.365 | 0.332 | 0.398 |
| ad_pix0+gate | 0.361 | 0.317 | 0.404 |
| ad_pix3e-2 | 0.373 | 0.386 | 0.360 |
| ad_pix3e-2+gate | 0.345 | 0.319 | 0.371 |
| ad_pix3e-3 | 0.324 | 0.304 | 0.345 |
| ad_pix3e-3+gate | 0.330 | 0.282 | 0.378 |
| ad_srgb | 0.288 | 0.231 | 0.344 |
| ad_srgb+gate | 0.304 | 0.223 | 0.384 |
| cep_rl | 0.356 | 0.372 | 0.340 |
| cep_wiener_bal0.3 | 0.389 | 0.414 | 0.363 |
| cep_wiener_bal1 | 0.449 | 0.487 | 0.411 |
| none | 0.406 | 0.438 | 0.373 |
| nopol_orig | 0.425 | 0.433 | 0.416 |
| nopol_orig+gate | 0.408 | 0.411 | 0.405 |
| nopol_rt | 0.418 | 0.438 | 0.398 |
| nopol_rt+gate | 0.420 | 0.434 | 0.405 |
| oracle_rl_it20 | 0.192 | 0.173 | 0.210 |
| oracle_rl_it40 | 0.183 | 0.147 | 0.219 |
| oracle_wiener_nsr0.03 | 0.232 | 0.268 | 0.196 |
| oracle_wiener_nsr0.1 | 0.243 | 0.278 | 0.208 |
| oracle_wiener_nsr0.3 | 0.322 | 0.374 | 0.269 |
| oraclel0_chosen | 0.204 | 0.213 | 0.195 |
| pan_pub | 0.369 | 0.332 | 0.405 |
| pan_tuned | 0.334 | 0.336 | 0.332 |
| pan_tuned+gate | 0.378 | 0.395 | 0.362 |
| unsharp_a0.3 | 0.394 | 0.413 | 0.376 |
| unsharp_a0.8 | 0.403 | 0.423 | 0.383 |

Paired comparisons (CER diff a - b, Wilcoxon p uncorrected, a better / a worse photos):

| question | a | b | all | dark | light |
|---|---|---|---|---|---|
| final weights: chosen vs lam_pix 3e-3 | ad_chosen+gate | ad_pix3e-3+gate | -0.024 (p=0.000591, 37/11) | -0.026 (p=0.0272, 19/7) | -0.022 (p=0.00593, 18/4) |
| final weights: chosen vs lam_pix 3e-2 | ad_chosen+gate | ad_pix3e-2+gate | -0.040 (p=1.16e-05, 40/10) | -0.064 (p=0.00011, 25/2) | -0.015 (p=0.247, 15/8) |
| final weights: chosen vs lam_pix 0 | ad_chosen+gate | ad_pix0+gate | -0.055 (p=7.72e-07, 41/9) | -0.061 (p=0.000744, 21/6) | -0.048 (p=0.000107, 20/3) |
| final weights: chosen vs lam_grad 5e-3 | ad_chosen+gate | ad_grad5e-3+gate | +0.000 (p=0.527, 25/25) | +0.011 (p=0.0585, 9/18) | -0.011 (p=0.0858, 16/7) |
| linear light vs sRGB final | ad_chosen+gate | ad_srgb+gate | +0.002 (p=0.915, 22/26) | +0.032 (p=0.0121, 7/20) | -0.028 (p=0.00215, 15/6) |
| L0 final vs published final (same adapted kernels) | ad_chosen+gate | ad_kernel_panfinal+gate | -0.041 (p=0.119, 31/18) | -0.011 (p=0.732, 12/15) | -0.071 (p=0.000694, 19/3) |
| mild-blur gate on vs off | ad_chosen+gate | ad_chosen | -0.006 (p=0.609, 12/9) | -0.028 (p=0.00781, 8/0) | +0.015 (p=0.0681, 4/9) |
| ocrsel vs adapted | ad_chosen+gate+ocrsel | ad_chosen+gate | -0.034 (p=0.029, 11/5) | -0.028 (p=0.219, 4/2) | -0.040 (p=0.105, 7/3) |
| adapted vs none | ad_chosen+gate | none | -0.100 (p=0.00228, 36/14) | -0.183 (p=0.000744, 22/5) | -0.017 (p=0.52, 14/9) |
| ocrsel vs none | ad_chosen+gate+ocrsel | none | -0.134 (p=1.47e-07, 31/3) | -0.211 (p=1.91e-06, 20/1) | -0.057 (p=0.0327, 11/2) |
| published tuned vs published | pan_tuned+gate | pan_pub | +0.009 (p=0.998, 36/34) | +0.062 (p=0.07, 14/21) | -0.044 (p=0.131, 22/13) |
| adapted vs published tuned | ad_chosen+gate | pan_tuned+gate | -0.073 (p=0.00644, 37/19) | -0.139 (p=0.00548, 23/10) | -0.006 (p=0.377, 14/9) |
| adapted vs published | ad_chosen+gate | pan_pub | -0.063 (p=0.028, 42/28) | -0.077 (p=0.112, 19/17) | -0.049 (p=0.0696, 23/11) |
| no-polarity: lam_pix 0 vs 1e-2 | nopol_rt+gate | nopol_orig+gate | +0.011 (p=0.066, 15/32) | +0.023 (p=0.208, 10/16) | -0.000 (p=0.103, 5/16) |
| adapted vs no-polarity (orig) | ad_chosen+gate | nopol_orig+gate | -0.102 (p=1.63e-05, 42/15) | -0.156 (p=0.000369, 26/8) | -0.049 (p=0.00826, 16/7) |
| clipped-pixel handling on vs off (ungated, dark only) | ad_chosen | ad_nosat_chosen | - | -0.004 (p=0.232, 24/12) | - |
| oracle Wiener NSR 0.1 vs 0.03 | oracle_wiener_nsr0.1 | oracle_wiener_nsr0.03 | +0.011 (p=0.0136, 23/45) | +0.010 (p=0.309, 13/21) | +0.012 (p=0.00957, 10/24) |
| oracle Wiener NSR 0.1 vs 0.3 | oracle_wiener_nsr0.1 | oracle_wiener_nsr0.3 | -0.079 (p=2.82e-07, 57/13) | -0.096 (p=0.000216, 30/6) | -0.061 (p=8.89e-05, 27/7) |
| oracle RL 40 vs 20 iterations | oracle_rl_it40 | oracle_rl_it20 | -0.009 (p=0.0038, 47/23) | -0.026 (p=0.00136, 28/8) | +0.009 (p=0.417, 19/15) |
| cepstral Wiener balance 1.0 vs 0.3 | cep_wiener_bal1 | cep_wiener_bal0.3 | +0.060 (p=7.09e-06, 14/54) | +0.074 (p=0.000541, 6/28) | +0.047 (p=0.00157, 8/26) |
| unsharp amount 0.3 vs none | unsharp_a0.3 | none | -0.012 (p=0.224, 37/25) | -0.026 (p=0.0579, 23/12) | +0.002 (p=0.732, 14/13) |
| unsharp amount 0.3 vs 0.8 | unsharp_a0.3 | unsharp_a0.8 | -0.009 (p=0.723, 31/35) | -0.011 (p=0.736, 18/16) | -0.007 (p=0.36, 13/19) |
| cepstral RL vs oracle Wiener | cep_rl | oracle_wiener_nsr0.1 | +0.113 (p=0.122, 35/36) | +0.094 (p=0.647, 20/16) | +0.132 (p=0.081, 15/20) |

Kernel accuracy (NCC with the true PSF):

| kernel | dark mean (min) | code_dark mean (min) | light mean (min) |
|---|---|---|---|
| pan | 0.849 (0.605) | 0.849 (0.672) | 0.808 (0.425) |
| nopol | 0.817 (0.377) | 0.816 (0.438) | 0.806 (0.425) |
| ad | 0.932 (0.513) | 0.928 (0.513) | 0.817 (0.425) |
| ad_nosat | 0.921 (0.648) | 0.915 (0.648) | - |
| ad_screen_sym | - | - | 0.656 (0.327) |
| ad_screen_symn | - | - | 0.767 (0.483) |

Dark photos where the clipped-pixel handling lowers the kernel NCC by > 0.2: 2 (blur_0246 code_dark 0.51->0.88, blur_0273 code_dark 0.57->0.90); raises it by > 0.05: 9.
Gate fires (adapted kernel radius < 2.5 px): 22 / 72.
