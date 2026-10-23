## T1. Overall (test, n=120, Tesseract)

| method | category | corner_err_mean | corner_err_median | success_<2% | aspect_err_% | CER | WER | wF1 | CER_no_sheet | time_s |
|---|---|---|---|---|---|---|---|---|---|---|
| none | none |  |  |  |  | 0.630 | 0.753 | 0.386 | 0.587 |  |
| oracle | oracle | 0.000 | 0.000 | 1.000 |  | 0.082 | 0.147 | 0.896 | 0.047 |  |
| baseline_contour | baseline | 16.246 | 2.391 | 0.458 |  | 0.430 | 0.497 | 0.610 | 0.378 | 0.071 |
| baseline_contour_aspect | ablation | 16.246 | 2.391 | 0.458 | 127.226 | 0.437 | 0.503 | 0.610 | 0.387 | 0.031 |
| screen_adapted | adapted | 0.097 | 0.059 | 0.992 | 0.118 | 0.100 | 0.164 | 0.889 | 0.044 | 2.089 |
| screen_adapted_noaspect | ablation | 0.097 | 0.059 | 0.992 |  | 0.094 | 0.157 | 0.892 | 0.044 | 1.738 |
| screen_adapted_norefine | ablation | 0.138 | 0.101 | 0.992 | 0.119 | 0.102 | 0.165 | 0.886 | 0.045 | 1.084 |
| screen_adapted_nolog | ablation | 0.369 | 0.046 | 0.950 | 1.601 | 0.108 | 0.176 | 0.878 | 0.055 | 1.943 |
| screen_adapted_nochroma | ablation | 0.154 | 0.059 | 0.975 | 0.161 | 0.100 | 0.164 | 0.889 | 0.045 | 1.367 |
| screen_adapted_nobezel | ablation | 2.695 | 2.651 | 0.267 | 2.892 | 0.307 | 0.352 | 0.707 | 0.226 | 1.639 |
| ai_cornernet | ai | 0.427 | 0.312 | 1.000 | 0.856 | 0.151 | 0.210 | 0.857 | 0.071 | 0.270 |
| hybrid | ai+adapted | 0.090 | 0.059 | 0.992 | 0.118 | 0.100 | 0.164 | 0.889 | 0.044 | 1.802 |

## T2. Per angle level (deg)

CER

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.615 | 0.527 | 0.597 | 0.783 |
| baseline_contour | 0.464 | 0.425 | 0.361 | 0.468 |
| screen_adapted | 0.063 | 0.075 | 0.137 | 0.125 |
| ai_cornernet | 0.193 | 0.080 | 0.161 | 0.171 |
| hybrid | 0.063 | 0.075 | 0.137 | 0.125 |
| oracle | 0.091 | 0.021 | 0.133 | 0.083 |

WER

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.724 | 0.673 | 0.730 | 0.884 |
| baseline_contour | 0.573 | 0.479 | 0.415 | 0.519 |
| screen_adapted | 0.144 | 0.145 | 0.174 | 0.193 |
| ai_cornernet | 0.274 | 0.146 | 0.192 | 0.227 |
| hybrid | 0.144 | 0.145 | 0.174 | 0.193 |
| oracle | 0.184 | 0.086 | 0.168 | 0.148 |

wF1

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.366 | 0.468 | 0.486 | 0.224 |
| baseline_contour | 0.588 | 0.591 | 0.701 | 0.559 |
| screen_adapted | 0.885 | 0.922 | 0.854 | 0.894 |
| ai_cornernet | 0.817 | 0.927 | 0.840 | 0.845 |
| hybrid | 0.885 | 0.922 | 0.854 | 0.893 |
| oracle | 0.880 | 0.929 | 0.868 | 0.906 |

detection success (corner error < 2% of diagonal)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| baseline_contour | 0.533 | 0.433 | 0.467 | 0.400 |
| screen_adapted | 1.000 | 1.000 | 1.000 | 0.967 |
| ai_cornernet | 1.000 | 1.000 | 1.000 | 1.000 |
| hybrid | 1.000 | 1.000 | 1.000 | 0.967 |

median corner error (% of diagonal)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| baseline_contour | 1.115 | 3.491 | 2.198 | 3.724 |
| screen_adapted | 0.056 | 0.054 | 0.060 | 0.060 |
| ai_cornernet | 0.278 | 0.307 | 0.282 | 0.400 |
| hybrid | 0.056 | 0.054 | 0.060 | 0.060 |

## T3. Dark vs light content (n = {'light': 71, 'dark': 49})

CER / WER / wF1

| method  | cer dark | cer light | wer dark | wer light | wf1 dark | wf1 light |
|---|---|---|---|---|---|---|
| none | 0.553 | 0.684 | 0.686 | 0.799 | 0.452 | 0.340 |
| baseline_contour | 0.672 | 0.263 | 0.685 | 0.367 | 0.326 | 0.806 |
| screen_adapted | 0.067 | 0.123 | 0.111 | 0.200 | 0.931 | 0.860 |
| ai_cornernet | 0.061 | 0.213 | 0.098 | 0.287 | 0.939 | 0.801 |
| hybrid | 0.067 | 0.123 | 0.111 | 0.200 | 0.931 | 0.860 |
| oracle | 0.073 | 0.088 | 0.111 | 0.171 | 0.936 | 0.867 |

detection success

| method | dark | light |
|---|---|---|
| baseline_contour | 0.102 | 0.704 |
| screen_adapted | 0.980 | 1.000 |
| ai_cornernet | 1.000 | 1.000 |
| hybrid | 0.980 | 1.000 |

detection success per theme

| method | code_dark | code_light | doc_light | sheet | slide | terminal | web_light |
|---|---|---|---|---|---|---|---|
| baseline_contour | 0.105 | 1.000 | 0.714 | 0.938 | 0.444 | 0.133 | 0.000 |
| screen_adapted | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 1.000 |
| ai_cornernet | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| hybrid | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 1.000 |

CER per theme

| method | code_dark | code_light | doc_light | sheet | slide | terminal | web_light |
|---|---|---|---|---|---|---|---|
| none | 0.413 | 0.786 | 0.565 | 0.909 | 0.481 | 0.756 | 0.667 |
| baseline_contour | 0.687 | 0.052 | 0.212 | 0.765 | 0.454 | 0.588 | 0.099 |
| screen_adapted | 0.029 | 0.056 | 0.009 | 0.462 | 0.014 | 0.175 | 0.009 |
| ai_cornernet | 0.032 | 0.267 | 0.007 | 0.674 | 0.015 | 0.153 | 0.014 |
| hybrid | 0.029 | 0.056 | 0.009 | 0.462 | 0.014 | 0.176 | 0.009 |
| oracle | 0.026 | 0.049 | 0.009 | 0.309 | 0.014 | 0.197 | 0.017 |

## T4. Paired comparisons (Wilcoxon signed-rank; better/tie/worse counted per sample, for wF1 "better" = higher)

| ref | method | metric | mean_ref | mean_method | diff | wilcoxon_p | better/tie/worse |
|---|---|---|---|---|---|---|---|
| none | oracle | tesseract_cer | 0.6304 | 0.0819 | -0.5485 | 0.0000 | 117/0/3 |
| none | oracle | tesseract_wf1 | 0.3860 | 0.8955 | 0.5095 | 0.0000 | 120/0/0 |
| none | baseline_contour | tesseract_cer | 0.6304 | 0.4296 | -0.2008 | 0.0002 | 80/1/39 |
| none | baseline_contour | tesseract_wf1 | 0.3860 | 0.6097 | 0.2237 | 0.0000 | 82/2/36 |
| none | baseline_contour_aspect | tesseract_cer | 0.6304 | 0.4369 | -0.1935 | 0.0003 | 80/1/39 |
| none | baseline_contour_aspect | tesseract_wf1 | 0.3860 | 0.6099 | 0.2239 | 0.0000 | 82/2/36 |
| none | screen_adapted | tesseract_cer | 0.6304 | 0.1001 | -0.5303 | 0.0000 | 119/0/1 |
| none | screen_adapted | tesseract_wf1 | 0.3860 | 0.8887 | 0.5027 | 0.0000 | 116/2/2 |
| none | screen_adapted_noaspect | tesseract_cer | 0.6304 | 0.0942 | -0.5362 | 0.0000 | 119/0/1 |
| none | screen_adapted_noaspect | tesseract_wf1 | 0.3860 | 0.8923 | 0.5063 | 0.0000 | 117/2/1 |
| none | screen_adapted_norefine | tesseract_cer | 0.6304 | 0.1022 | -0.5282 | 0.0000 | 114/3/3 |
| none | screen_adapted_norefine | tesseract_wf1 | 0.3860 | 0.8864 | 0.5003 | 0.0000 | 118/2/0 |
| none | screen_adapted_nolog | tesseract_cer | 0.6304 | 0.1078 | -0.5226 | 0.0000 | 115/1/4 |
| none | screen_adapted_nolog | tesseract_wf1 | 0.3860 | 0.8782 | 0.4922 | 0.0000 | 119/0/1 |
| none | screen_adapted_nochroma | tesseract_cer | 0.6304 | 0.1005 | -0.5299 | 0.0000 | 119/0/1 |
| none | screen_adapted_nochroma | tesseract_wf1 | 0.3860 | 0.8895 | 0.5035 | 0.0000 | 116/2/2 |
| none | screen_adapted_nobezel | tesseract_cer | 0.6304 | 0.3075 | -0.3229 | 0.0000 | 89/14/17 |
| none | screen_adapted_nobezel | tesseract_wf1 | 0.3860 | 0.7074 | 0.3214 | 0.0000 | 95/14/11 |
| none | ai_cornernet | tesseract_cer | 0.6304 | 0.1512 | -0.4792 | 0.0000 | 113/5/2 |
| none | ai_cornernet | tesseract_wf1 | 0.3860 | 0.8573 | 0.4713 | 0.0000 | 114/5/1 |
| none | hybrid | tesseract_cer | 0.6304 | 0.1001 | -0.5303 | 0.0000 | 119/0/1 |
| none | hybrid | tesseract_wf1 | 0.3860 | 0.8887 | 0.5027 | 0.0000 | 116/2/2 |
| baseline_contour | baseline_contour_aspect | tesseract_cer | 0.4296 | 0.4369 | 0.0073 | 0.5461 | 29/60/31 |
| baseline_contour | baseline_contour_aspect | tesseract_wf1 | 0.6097 | 0.6099 | 0.0002 | 0.1543 | 35/65/20 |
| baseline_contour | screen_adapted | tesseract_cer | 0.4296 | 0.1001 | -0.3295 | 0.0000 | 75/11/34 |
| baseline_contour | screen_adapted | tesseract_wf1 | 0.6097 | 0.8887 | 0.2790 | 0.0000 | 74/10/36 |
| baseline_contour | screen_adapted_noaspect | tesseract_cer | 0.4296 | 0.0942 | -0.3354 | 0.0000 | 71/8/41 |
| baseline_contour | screen_adapted_noaspect | tesseract_wf1 | 0.6097 | 0.8923 | 0.2826 | 0.0000 | 72/7/41 |
| baseline_contour | screen_adapted_norefine | tesseract_cer | 0.4296 | 0.1022 | -0.3274 | 0.0000 | 76/12/32 |
| baseline_contour | screen_adapted_norefine | tesseract_wf1 | 0.6097 | 0.8864 | 0.2766 | 0.0000 | 74/9/37 |
| baseline_contour | screen_adapted_nolog | tesseract_cer | 0.4296 | 0.1078 | -0.3218 | 0.0000 | 75/8/37 |
| baseline_contour | screen_adapted_nolog | tesseract_wf1 | 0.6097 | 0.8782 | 0.2685 | 0.0000 | 72/5/43 |
| baseline_contour | screen_adapted_nochroma | tesseract_cer | 0.4296 | 0.1005 | -0.3291 | 0.0000 | 74/11/35 |
| baseline_contour | screen_adapted_nochroma | tesseract_wf1 | 0.6097 | 0.8895 | 0.2798 | 0.0000 | 76/9/35 |
| baseline_contour | screen_adapted_nobezel | tesseract_cer | 0.4296 | 0.3075 | -0.1221 | 0.0467 | 61/12/47 |
| baseline_contour | screen_adapted_nobezel | tesseract_wf1 | 0.6097 | 0.7074 | 0.0977 | 0.1485 | 52/10/58 |
| baseline_contour | ai_cornernet | tesseract_cer | 0.4296 | 0.1512 | -0.2784 | 0.0000 | 71/8/41 |
| baseline_contour | ai_cornernet | tesseract_wf1 | 0.6097 | 0.8573 | 0.2476 | 0.0000 | 71/8/41 |
| baseline_contour | hybrid | tesseract_cer | 0.4296 | 0.1001 | -0.3295 | 0.0000 | 75/11/34 |
| baseline_contour | hybrid | tesseract_wf1 | 0.6097 | 0.8887 | 0.2790 | 0.0000 | 74/10/36 |

## T4b. Variants vs the full screen_adapted (paired, Tesseract)

| variant | metric | full | variant_mean | diff | wilcoxon_p | variant better/tie/worse |
|---|---|---|---|---|---|---|
| screen_adapted_noaspect | tesseract_cer | 0.1001 | 0.0942 | -0.0059 | 0.8884 | 35/48/37 |
| screen_adapted_noaspect | tesseract_wf1 | 0.8887 | 0.8923 | 0.0036 | 0.3964 | 37/49/34 |
| screen_adapted_norefine | tesseract_cer | 0.1001 | 0.1022 | 0.0021 | 0.8020 | 50/26/44 |
| screen_adapted_norefine | tesseract_wf1 | 0.8887 | 0.8864 | -0.0023 | 0.7383 | 54/25/41 |
| screen_adapted_nolog | tesseract_cer | 0.1001 | 0.1078 | 0.0077 | 0.1850 | 42/26/52 |
| screen_adapted_nolog | tesseract_wf1 | 0.8887 | 0.8782 | -0.0105 | 0.3750 | 43/25/52 |
| screen_adapted_nochroma | tesseract_cer | 0.1001 | 0.1005 | 0.0004 | 0.7265 | 12/94/14 |
| screen_adapted_nochroma | tesseract_wf1 | 0.8887 | 0.8895 | 0.0008 | 0.3608 | 16/93/11 |
| screen_adapted_nobezel | tesseract_cer | 0.1001 | 0.3075 | 0.2074 | 0.0000 | 23/28/69 |
| screen_adapted_nobezel | tesseract_wf1 | 0.8887 | 0.7074 | -0.1813 | 0.0000 | 21/28/71 |
| ai_cornernet | tesseract_cer | 0.1001 | 0.1512 | 0.0511 | 0.1212 | 46/17/57 |
| ai_cornernet | tesseract_wf1 | 0.8887 | 0.8573 | -0.0314 | 0.7506 | 58/16/46 |
| hybrid | tesseract_cer | 0.1001 | 0.1001 | 0.0001 |  | 0/119/1 |
| hybrid | tesseract_wf1 | 0.8887 | 0.8887 | -0.0000 |  | 0/119/1 |

## T5. Paired corner error (% of diagonal)

| a | b | median_a | median_b | mean_a | mean_b | wilcoxon_p | b_better/tie/worse |
|---|---|---|---|---|---|---|---|
| baseline_contour | screen_adapted | 2.3915 | 0.0588 | 16.2465 | 0.0973 | 0.0000 | 120/0/0 |
| screen_adapted | screen_adapted_norefine | 0.0588 | 0.1012 | 0.0973 | 0.1382 | 0.0000 | 1/0/119 |
| screen_adapted | screen_adapted_nolog | 0.0588 | 0.0462 | 0.0973 | 0.3688 | 0.0000 | 103/0/17 |
| screen_adapted | screen_adapted_nochroma | 0.0588 | 0.0591 | 0.0973 | 0.1544 | 0.1172 | 26/76/18 |
| screen_adapted | screen_adapted_nobezel | 0.0588 | 2.6511 | 0.0973 | 2.6950 | 0.0000 | 0/8/112 |
| screen_adapted | ai_cornernet | 0.0588 | 0.3125 | 0.0973 | 0.4272 | 0.0000 | 2/0/118 |
| screen_adapted | hybrid | 0.0588 | 0.0588 | 0.0973 | 0.0898 |  | 1/119/0 |
| ai_cornernet | hybrid | 0.3125 | 0.0588 | 0.4272 | 0.0898 | 0.0000 | 118/0/2 |

## T6. EasyOCR check (32-sample stratified subset, 8 per angle level)

| method | n | tess_CER | tess_wF1 | easy_CER | easy_WER | easy_wF1 | easy_CER_dark(n=14) | easy_CER_light(n=18) | easy_time_s |
|---|---|---|---|---|---|---|---|---|---|
| none | 32 | 0.647 | 0.357 | 0.475 | 0.750 | 0.588 | 0.478 | 0.473 | 69.149 |
| baseline_contour | 32 | 0.335 | 0.705 | 0.291 | 0.497 | 0.560 | 0.519 | 0.114 | 23.197 |
| screen_adapted | 32 | 0.102 | 0.895 | 0.092 | 0.388 | 0.669 | 0.097 | 0.089 | 29.087 |
| oracle | 32 | 0.075 | 0.901 | 0.093 | 0.392 | 0.664 | 0.099 | 0.089 | 24.941 |

paired (EasyOCR)

| a | b | metric | mean_a | mean_b | wilcoxon_p | b_better/tie/worse |
|---|---|---|---|---|---|---|
| none | screen_adapted | easyocr_cer | 0.4748 | 0.0923 | 0.0000 | 31/0/1 |
| none | screen_adapted | easyocr_wf1 | 0.5877 | 0.6689 | 0.0000 | 29/0/3 |
| baseline_contour | screen_adapted | easyocr_cer | 0.2911 | 0.0923 | 0.1142 | 17/2/13 |
| baseline_contour | screen_adapted | easyocr_wf1 | 0.5603 | 0.6689 | 0.5043 | 17/1/14 |
| screen_adapted | oracle | easyocr_cer | 0.0923 | 0.0932 | 0.3145 | 12/3/17 |
| screen_adapted | oracle | easyocr_wf1 | 0.6689 | 0.6642 | 0.2474 | 14/1/17 |

## T7. SmartDoc-QA (existing dataset, paper documents, Samsung, n=40 multi-distortion images: lighting + perspective angles)

| method | frontal | tilted | all_CER | all_wF1 | quad_area | time_s | by_light |
|---|---|---|---|---|---|---|---|
| none | 0.159 | 0.596 | 0.509 | 0.563 |  | 0.000 | L2: 0.378 / L3: 0.668 / L4: 0.450 |
| baseline_contour | 0.003 | 0.354 | 0.283 | 0.762 | 0.591 | 0.114 | L2: 0.006 / L3: 0.700 / L4: 0.004 |
| screen_adapted | 0.003 | 0.347 | 0.278 | 0.768 | 0.598 | 2.657 | L2: 0.005 / L3: 0.689 / L4: 0.003 |
| ai_cornernet | 0.003 | 0.374 | 0.300 | 0.747 | 0.554 | 0.379 | L2: 0.006 / L3: 0.684 / L4: 0.120 |

| ref | method | n | CER_diff | wilcoxon_p | better/tie/worse |
|---|---|---|---|---|---|
| none | baseline_contour | 40 | -0.2252 | 0.0001 | 32/0/8 |
| none | screen_adapted | 40 | -0.2304 | 0.0002 | 29/0/11 |
| none | ai_cornernet | 40 | -0.2087 | 0.0006 | 29/0/11 |
| baseline_contour | screen_adapted | 40 | -0.0052 | 0.2990 | 19/9/12 |
| baseline_contour | ai_cornernet | 40 | 0.0165 | 0.8752 | 17/4/19 |

## T8. Aspect-ratio error (% of the true aspect, mean) per angle level

(only methods that return an aspect; for aspect=None methods evalkit uses the mean side lengths, whose error is in T9)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.697 | 0.862 | 0.657 | 1.209 |
| baseline_contour_aspect | 80.118 | 165.668 | 178.266 | 84.853 |
| hybrid | 0.146 | 0.138 | 0.049 | 0.138 |
| screen_adapted | 0.146 | 0.138 | 0.049 | 0.138 |
| screen_adapted_nobezel | 2.609 | 2.906 | 2.829 | 3.225 |
| screen_adapted_nochroma | 0.147 | 0.310 | 0.050 | 0.136 |
| screen_adapted_nolog | 0.218 | 5.810 | 0.131 | 0.243 |
| screen_adapted_norefine | 0.144 | 0.137 | 0.047 | 0.149 |

## T9. Failure modes (success < 2%; "outer bezel" = within 1% of the outer monitor boundary)

| method | group | full frame | outer bezel | success | wrong quad |
|---|---|---|---|---|---|
| ai_cornernet | code_dark/terminal | 0 | 0 | 34 | 0 |
| ai_cornernet | other themes | 0 | 0 | 86 | 0 |
| baseline_contour | code_dark/terminal | 0 | 9 | 4 | 21 |
| baseline_contour | other themes | 7 | 3 | 51 | 25 |
| hybrid | code_dark/terminal | 0 | 0 | 33 | 1 |
| hybrid | other themes | 0 | 0 | 86 | 0 |
| screen_adapted | code_dark/terminal | 0 | 1 | 33 | 0 |
| screen_adapted | other themes | 0 | 0 | 86 | 0 |

by bezel albedo (0.03/0.05 black, 0.25 silver)

| method | bezel | full frame | outer bezel | success | wrong quad |
|---|---|---|---|---|---|
| ai_cornernet | black 0.03 | 0 | 0 | 39 | 0 |
| ai_cornernet | black 0.05 | 0 | 0 | 43 | 0 |
| ai_cornernet | silver 0.25 | 0 | 0 | 38 | 0 |
| baseline_contour | black 0.03 | 2 | 8 | 15 | 14 |
| baseline_contour | black 0.05 | 4 | 4 | 21 | 14 |
| baseline_contour | silver 0.25 | 1 | 0 | 19 | 18 |
| hybrid | black 0.03 | 0 | 0 | 39 | 0 |
| hybrid | black 0.05 | 0 | 0 | 42 | 1 |
| hybrid | silver 0.25 | 0 | 0 | 38 | 0 |
| screen_adapted | black 0.03 | 0 | 0 | 39 | 0 |
| screen_adapted | black 0.05 | 0 | 1 | 42 | 0 |
| screen_adapted | silver 0.25 | 0 | 0 | 38 | 0 |

median aspect error [%] per tilt level, mean-side-length rule on each method's corners

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.46 | 1.67 | 4.80 | 9.73 |
| baseline_contour | 4.11 | 4.24 | 7.47 | 16.37 |
| hybrid | 0.04 | 1.42 | 4.58 | 9.60 |
| screen_adapted | 0.04 | 1.42 | 4.58 | 9.60 |

median aspect error [%] of the returned (metric) aspect

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.51 | 0.52 | 0.58 | 0.82 |
| hybrid | 0.04 | 0.04 | 0.04 | 0.03 |
| screen_adapted | 0.04 | 0.04 | 0.04 | 0.03 |

## T10. Detection under combined artifacts (blur + glare + noise): combo DEV set, train distribution, corner error only

| method | n | corner_err_mean | corner_err_median | success_<2% | success_code_dark/terminal | success_other | aspect_err_% | time_s |
|---|---|---|---|---|---|---|---|---|
| baseline_contour | 40 | 18.907 | 15.034 | 0.275 | 0.000 | 0.367 | 39.228 | 0.103 |
| screen_adapted | 40 | 2.674 | 0.136 | 0.675 | 0.300 | 0.800 | 4.329 | 2.177 |
| ai_cornernet | 40 | 1.371 | 0.971 | 0.800 | 0.600 | 0.867 | 3.440 | 0.383 |
| hybrid | 40 | 0.820 | 0.113 | 0.850 | 0.500 | 0.967 | 1.867 | 2.761 |

## T12. Tesseract CER vs corner error, dark vs light content (pooled over 8 detector runs: baseline_contour, screen_adapted, screen_adapted_norefine, screen_adapted_nolog, screen_adapted_nochroma, screen_adapted_nobezel, ai_cornernet, hybrid)

| corner_err_bin_%  | CER dark | CER light | frac_CER>=0.99 dark | frac_CER>=0.99 light | n dark | n light |
|---|---|---|---|---|---|---|
| (0.0, 0.2] | 0.071 | 0.112 | 0.000 | 0.005 | 227 | 407 |
| (0.2, 0.5] | 0.042 | 0.240 | 0.000 | 0.102 | 22 | 49 |
| (0.5, 1.0] | 0.074 | 0.509 | 0.000 | 0.067 | 34 | 15 |
| (1.0, 2.0] | 0.046 | 0.541 | 0.000 | 0.179 | 13 | 28 |
| (2.0, 5.0] | 0.067 | 0.402 | 0.000 | 0.186 | 64 | 59 |
| (5.0, 100.0] | 0.998 | 0.773 | 0.906 | 0.400 | 32 | 10 |

## T11. Detector runtime per 2400x1800 photo [s] (single process, 12 test photos, run_persp.py timing; machine shared with other jobs, load average 128)

| method | median | mean | max |
|---|---|---|---|
| baseline_contour | 0.019 | 0.028 | 0.063 |
| screen_adapted | 0.865 | 0.853 | 1.154 |
| screen_adapted_norefine | 0.546 | 0.564 | 0.766 |
| ai_cornernet | 0.119 | 0.120 | 0.165 |
| hybrid | 0.958 | 0.970 | 1.351 |
