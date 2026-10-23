## T1. Overall (test, n=120, Tesseract)

aspect error: of the aspect used for rectification (returned metric aspect, or the mean-side-length rule for aspect=None methods), mean and median over the 120 photos. time_s: mean method_time of the 3-worker evaluation on the loaded machine (single-process runtime: T11).

| method | category | corner_err_mean | corner_err_median | success_<2% | aspect_err_mean_% | aspect_err_median_% | CER | WER | wF1 | CER_no_sheet | time_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | none |  |  |  |  |  | 0.630 | 0.753 | 0.386 | 0.587 |  |
| oracle | oracle | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | 0.082 | 0.147 | 0.896 | 0.047 |  |
| baseline_contour | baseline | 16.246 | 2.391 | 0.458 | 100.854 | 9.899 | 0.430 | 0.497 | 0.610 | 0.378 | 0.071 |
| baseline_contour_aspect | ablation | 16.246 | 2.391 | 0.458 | 127.226 | 4.018 | 0.437 | 0.503 | 0.610 | 0.387 | 0.031 |
| screen_adapted | adapted | 0.097 | 0.059 | 0.992 | 0.117 | 0.042 | 0.110 | 0.176 | 0.886 | 0.049 | 0.715 |
| screen_adapted_noaspect | ablation | 0.097 | 0.059 | 0.992 | 4.303 | 1.956 | 0.101 | 0.166 | 0.891 | 0.043 | 0.740 |
| screen_adapted_norefine | ablation | 0.107 | 0.067 | 0.992 | 0.118 | 0.039 | 0.097 | 0.162 | 0.892 | 0.044 | 0.366 |
| screen_adapted_nolog | ablation | 0.369 | 0.047 | 0.950 | 1.600 | 0.035 | 0.106 | 0.173 | 0.877 | 0.052 | 0.483 |
| screen_adapted_nochroma | ablation | 0.154 | 0.059 | 0.975 | 0.161 | 0.043 | 0.114 | 0.180 | 0.883 | 0.049 | 0.356 |
| screen_adapted_nobezel | ablation | 2.695 | 2.652 | 0.267 | 2.893 | 2.782 | 0.308 | 0.351 | 0.706 | 0.225 | 0.854 |
| screen_adapted_nolog_rt | ablation | 0.226 | 0.047 | 0.958 | 0.265 | 0.035 | 0.102 | 0.170 | 0.880 | 0.048 | 0.606 |
| screen_adapted_nochroma_rt | ablation | 0.154 | 0.059 | 0.975 | 0.161 | 0.043 | 0.114 | 0.180 | 0.883 | 0.049 | 0.373 |
| screen_adapted_nobezel_rt | ablation | 1.624 | 0.846 | 0.733 | 6.185 | 3.573 | 0.160 | 0.232 | 0.898 | 0.063 | 0.763 |
| ai_cornernet | ai | 0.427 | 0.312 | 1.000 | 0.856 | 0.555 | 0.151 | 0.210 | 0.857 | 0.071 | 0.270 |
| ai_cornernet_inset | ai | 1.431 | 1.388 | 0.967 | 1.623 | 1.478 | 0.081 | 0.150 | 0.898 | 0.045 | 0.179 |
| hybrid | ai+adapted | 0.090 | 0.059 | 0.992 | 0.118 | 0.042 | 0.109 | 0.176 | 0.886 | 0.048 | 0.760 |

(check: max |corner_err(failure_modes) - corner_err(eval CSV)| per method: baseline_contour 0.0e+00, baseline_contour_aspect 0.0e+00, screen_adapted 0.0e+00, screen_adapted_noaspect 0.0e+00, screen_adapted_norefine 0.0e+00, screen_adapted_nolog 0.0e+00, screen_adapted_nochroma 0.0e+00, screen_adapted_nobezel 0.0e+00, screen_adapted_nolog_rt 0.0e+00, screen_adapted_nochroma_rt 0.0e+00, screen_adapted_nobezel_rt 0.0e+00, ai_cornernet 0.0e+00, ai_cornernet_inset 0.0e+00, hybrid 0.0e+00)

## T2. Per angle level (deg)

CER

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.615 | 0.527 | 0.597 | 0.783 |
| baseline_contour | 0.464 | 0.425 | 0.361 | 0.468 |
| screen_adapted | 0.094 | 0.076 | 0.132 | 0.137 |
| ai_cornernet | 0.193 | 0.080 | 0.161 | 0.171 |
| ai_cornernet_inset | 0.095 | 0.023 | 0.107 | 0.101 |
| hybrid | 0.094 | 0.076 | 0.132 | 0.135 |
| oracle | 0.091 | 0.021 | 0.133 | 0.083 |

CER without `sheet`

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.585 | 0.475 | 0.526 | 0.759 |
| baseline_contour | 0.398 | 0.376 | 0.300 | 0.433 |
| screen_adapted | 0.040 | 0.023 | 0.048 | 0.083 |
| ai_cornernet | 0.119 | 0.028 | 0.044 | 0.094 |
| ai_cornernet_inset | 0.047 | 0.021 | 0.032 | 0.081 |
| hybrid | 0.040 | 0.023 | 0.048 | 0.080 |
| oracle | 0.040 | 0.019 | 0.049 | 0.079 |

WER

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.724 | 0.673 | 0.730 | 0.884 |
| baseline_contour | 0.573 | 0.479 | 0.415 | 0.519 |
| screen_adapted | 0.184 | 0.147 | 0.175 | 0.198 |
| ai_cornernet | 0.274 | 0.146 | 0.192 | 0.227 |
| ai_cornernet_inset | 0.187 | 0.090 | 0.160 | 0.165 |
| hybrid | 0.184 | 0.147 | 0.175 | 0.196 |
| oracle | 0.184 | 0.086 | 0.168 | 0.148 |

wF1

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| none | 0.366 | 0.468 | 0.486 | 0.224 |
| baseline_contour | 0.588 | 0.591 | 0.701 | 0.559 |
| screen_adapted | 0.870 | 0.924 | 0.855 | 0.894 |
| ai_cornernet | 0.817 | 0.927 | 0.840 | 0.845 |
| ai_cornernet_inset | 0.878 | 0.925 | 0.887 | 0.902 |
| hybrid | 0.870 | 0.924 | 0.855 | 0.895 |
| oracle | 0.880 | 0.929 | 0.868 | 0.906 |

detection success (corner error < 2% of diagonal)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| baseline_contour | 0.533 | 0.433 | 0.467 | 0.400 |
| screen_adapted | 1.000 | 1.000 | 1.000 | 0.967 |
| ai_cornernet | 1.000 | 1.000 | 1.000 | 1.000 |
| ai_cornernet_inset | 1.000 | 0.900 | 1.000 | 0.967 |
| hybrid | 1.000 | 1.000 | 1.000 | 0.967 |

median corner error (% of diagonal)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| baseline_contour | 1.115 | 3.491 | 2.198 | 3.724 |
| screen_adapted | 0.055 | 0.054 | 0.060 | 0.059 |
| ai_cornernet | 0.278 | 0.307 | 0.282 | 0.400 |
| ai_cornernet_inset | 1.360 | 1.383 | 1.446 | 1.429 |
| hybrid | 0.055 | 0.054 | 0.060 | 0.059 |

## T3. Dark vs light content (n = {'light': 71, 'dark': 49})

CER / WER / wF1

| method  | cer dark | cer light | wer dark | wer light | wf1 dark | wf1 light |
|---|---|---|---|---|---|---|
| none | 0.553 | 0.684 | 0.686 | 0.799 | 0.452 | 0.340 |
| baseline_contour | 0.672 | 0.263 | 0.685 | 0.367 | 0.326 | 0.806 |
| screen_adapted | 0.075 | 0.134 | 0.116 | 0.217 | 0.930 | 0.855 |
| ai_cornernet | 0.061 | 0.213 | 0.098 | 0.287 | 0.939 | 0.801 |
| ai_cornernet_inset | 0.069 | 0.090 | 0.112 | 0.177 | 0.933 | 0.874 |
| hybrid | 0.074 | 0.134 | 0.115 | 0.217 | 0.930 | 0.855 |
| oracle | 0.073 | 0.088 | 0.111 | 0.171 | 0.936 | 0.867 |

detection success

| method | dark | light |
|---|---|---|
| baseline_contour | 0.102 | 0.704 |
| screen_adapted | 0.980 | 1.000 |
| ai_cornernet | 1.000 | 1.000 |
| ai_cornernet_inset | 0.980 | 0.958 |
| hybrid | 0.980 | 1.000 |

detection success per theme

| method | code_dark | code_light | doc_light | sheet | slide | terminal | web_light |
|---|---|---|---|---|---|---|---|
| baseline_contour | 0.105 | 1.000 | 0.714 | 0.938 | 0.444 | 0.133 | 0.000 |
| screen_adapted | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 1.000 |
| ai_cornernet | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| ai_cornernet_inset | 1.000 | 1.000 | 0.857 | 1.000 | 0.963 | 0.933 | 1.000 |
| hybrid | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.933 | 1.000 |

CER per theme

| method | code_dark | code_light | doc_light | sheet | slide | terminal | web_light |
|---|---|---|---|---|---|---|---|
| none | 0.413 | 0.786 | 0.565 | 0.909 | 0.481 | 0.756 | 0.667 |
| baseline_contour | 0.687 | 0.052 | 0.212 | 0.765 | 0.454 | 0.588 | 0.099 |
| screen_adapted | 0.028 | 0.056 | 0.012 | 0.506 | 0.014 | 0.202 | 0.010 |
| ai_cornernet | 0.032 | 0.267 | 0.007 | 0.674 | 0.015 | 0.153 | 0.014 |
| ai_cornernet_inset | 0.036 | 0.047 | 0.020 | 0.318 | 0.014 | 0.173 | 0.008 |
| hybrid | 0.028 | 0.056 | 0.012 | 0.506 | 0.014 | 0.197 | 0.010 |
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
| none | screen_adapted | tesseract_cer | 0.6304 | 0.1097 | -0.5207 | 0.0000 | 118/1/1 |
| none | screen_adapted | tesseract_wf1 | 0.3860 | 0.8857 | 0.4997 | 0.0000 | 116/2/2 |
| none | screen_adapted_noaspect | tesseract_cer | 0.6304 | 0.1014 | -0.5290 | 0.0000 | 118/1/1 |
| none | screen_adapted_noaspect | tesseract_wf1 | 0.3860 | 0.8913 | 0.5053 | 0.0000 | 118/1/1 |
| none | screen_adapted_norefine | tesseract_cer | 0.6304 | 0.0965 | -0.5339 | 0.0000 | 117/0/3 |
| none | screen_adapted_norefine | tesseract_wf1 | 0.3860 | 0.8918 | 0.5058 | 0.0000 | 119/1/0 |
| none | screen_adapted_nolog | tesseract_cer | 0.6304 | 0.1061 | -0.5243 | 0.0000 | 114/1/5 |
| none | screen_adapted_nolog | tesseract_wf1 | 0.3860 | 0.8770 | 0.4910 | 0.0000 | 119/0/1 |
| none | screen_adapted_nochroma | tesseract_cer | 0.6304 | 0.1138 | -0.5166 | 0.0000 | 118/1/1 |
| none | screen_adapted_nochroma | tesseract_wf1 | 0.3860 | 0.8827 | 0.4967 | 0.0000 | 116/2/2 |
| none | screen_adapted_nobezel | tesseract_cer | 0.6304 | 0.3079 | -0.3225 | 0.0000 | 90/14/16 |
| none | screen_adapted_nobezel | tesseract_wf1 | 0.3860 | 0.7063 | 0.3203 | 0.0000 | 95/14/11 |
| none | screen_adapted_nolog_rt | tesseract_cer | 0.6304 | 0.1024 | -0.5280 | 0.0000 | 115/1/4 |
| none | screen_adapted_nolog_rt | tesseract_wf1 | 0.3860 | 0.8796 | 0.4936 | 0.0000 | 119/0/1 |
| none | screen_adapted_nochroma_rt | tesseract_cer | 0.6304 | 0.1138 | -0.5166 | 0.0000 | 118/1/1 |
| none | screen_adapted_nochroma_rt | tesseract_wf1 | 0.3860 | 0.8827 | 0.4967 | 0.0000 | 116/2/2 |
| none | screen_adapted_nobezel_rt | tesseract_cer | 0.6304 | 0.1597 | -0.4707 | 0.0000 | 114/1/5 |
| none | screen_adapted_nobezel_rt | tesseract_wf1 | 0.3860 | 0.8981 | 0.5121 | 0.0000 | 117/0/3 |
| none | ai_cornernet | tesseract_cer | 0.6304 | 0.1512 | -0.4792 | 0.0000 | 113/5/2 |
| none | ai_cornernet | tesseract_wf1 | 0.3860 | 0.8573 | 0.4713 | 0.0000 | 114/5/1 |
| none | ai_cornernet_inset | tesseract_cer | 0.6304 | 0.0814 | -0.5490 | 0.0000 | 118/0/2 |
| none | ai_cornernet_inset | tesseract_wf1 | 0.3860 | 0.8978 | 0.5118 | 0.0000 | 120/0/0 |
| none | hybrid | tesseract_cer | 0.6304 | 0.1091 | -0.5213 | 0.0000 | 118/1/1 |
| none | hybrid | tesseract_wf1 | 0.3860 | 0.8860 | 0.5000 | 0.0000 | 116/2/2 |
| baseline_contour | baseline_contour_aspect | tesseract_cer | 0.4296 | 0.4369 | 0.0073 | 0.5461 | 29/60/31 |
| baseline_contour | baseline_contour_aspect | tesseract_wf1 | 0.6097 | 0.6099 | 0.0002 | 0.1543 | 35/65/20 |
| baseline_contour | screen_adapted | tesseract_cer | 0.4296 | 0.1097 | -0.3199 | 0.0000 | 63/14/43 |
| baseline_contour | screen_adapted | tesseract_wf1 | 0.6097 | 0.8857 | 0.2760 | 0.0000 | 74/9/37 |
| baseline_contour | screen_adapted_noaspect | tesseract_cer | 0.4296 | 0.1014 | -0.3282 | 0.0000 | 74/11/35 |
| baseline_contour | screen_adapted_noaspect | tesseract_wf1 | 0.6097 | 0.8913 | 0.2816 | 0.0000 | 75/9/36 |
| baseline_contour | screen_adapted_norefine | tesseract_cer | 0.4296 | 0.0965 | -0.3331 | 0.0000 | 78/11/31 |
| baseline_contour | screen_adapted_norefine | tesseract_wf1 | 0.6097 | 0.8918 | 0.2821 | 0.0000 | 77/11/32 |
| baseline_contour | screen_adapted_nolog | tesseract_cer | 0.4296 | 0.1061 | -0.3235 | 0.0000 | 72/12/36 |
| baseline_contour | screen_adapted_nolog | tesseract_wf1 | 0.6097 | 0.8770 | 0.2673 | 0.0000 | 73/8/39 |
| baseline_contour | screen_adapted_nochroma | tesseract_cer | 0.4296 | 0.1138 | -0.3158 | 0.0000 | 65/11/44 |
| baseline_contour | screen_adapted_nochroma | tesseract_wf1 | 0.6097 | 0.8827 | 0.2730 | 0.0000 | 73/7/40 |
| baseline_contour | screen_adapted_nobezel | tesseract_cer | 0.4296 | 0.3079 | -0.1217 | 0.0543 | 59/9/52 |
| baseline_contour | screen_adapted_nobezel | tesseract_wf1 | 0.6097 | 0.7063 | 0.0966 | 0.1114 | 57/9/54 |
| baseline_contour | screen_adapted_nolog_rt | tesseract_cer | 0.4296 | 0.1024 | -0.3272 | 0.0000 | 73/12/35 |
| baseline_contour | screen_adapted_nolog_rt | tesseract_wf1 | 0.6097 | 0.8796 | 0.2699 | 0.0000 | 73/8/39 |
| baseline_contour | screen_adapted_nochroma_rt | tesseract_cer | 0.4296 | 0.1138 | -0.3158 | 0.0000 | 65/11/44 |
| baseline_contour | screen_adapted_nochroma_rt | tesseract_wf1 | 0.6097 | 0.8827 | 0.2730 | 0.0000 | 73/7/40 |
| baseline_contour | screen_adapted_nobezel_rt | tesseract_cer | 0.4296 | 0.1597 | -0.2699 | 0.0000 | 69/11/40 |
| baseline_contour | screen_adapted_nobezel_rt | tesseract_wf1 | 0.6097 | 0.8981 | 0.2884 | 0.0000 | 76/9/35 |
| baseline_contour | ai_cornernet | tesseract_cer | 0.4296 | 0.1512 | -0.2784 | 0.0000 | 71/8/41 |
| baseline_contour | ai_cornernet | tesseract_wf1 | 0.6097 | 0.8573 | 0.2476 | 0.0000 | 71/8/41 |
| baseline_contour | ai_cornernet_inset | tesseract_cer | 0.4296 | 0.0814 | -0.3482 | 0.0000 | 81/11/28 |
| baseline_contour | ai_cornernet_inset | tesseract_wf1 | 0.6097 | 0.8978 | 0.2881 | 0.0000 | 76/9/35 |
| baseline_contour | hybrid | tesseract_cer | 0.4296 | 0.1091 | -0.3205 | 0.0000 | 63/14/43 |
| baseline_contour | hybrid | tesseract_wf1 | 0.6097 | 0.8860 | 0.2763 | 0.0000 | 74/9/37 |

## T4c. Gap to the oracle corners (paired, Tesseract)

| method | metric | photos | oracle | method_mean | diff | wilcoxon_p | method better/tie/worse |
|---|---|---|---|---|---|---|---|
| screen_adapted | tesseract_cer | all (n=120) | 0.0819 | 0.1097 | 0.0278 | 0.1530 | 39/25/56 |
| screen_adapted | tesseract_cer | no sheet (n=104) | 0.0470 | 0.0487 | 0.0017 | 0.4221 | 34/23/47 |
| screen_adapted | tesseract_wf1 | all (n=120) | 0.8955 | 0.8857 | -0.0098 | 0.0072 | 40/18/62 |
| screen_adapted | tesseract_wf1 | no sheet (n=104) | 0.9307 | 0.9254 | -0.0053 | 0.0253 | 34/18/52 |
| hybrid | tesseract_cer | all (n=120) | 0.0819 | 0.1091 | 0.0272 | 0.1743 | 39/25/56 |
| hybrid | tesseract_cer | no sheet (n=104) | 0.0470 | 0.0480 | 0.0010 | 0.4670 | 34/23/47 |
| hybrid | tesseract_wf1 | all (n=120) | 0.8955 | 0.8860 | -0.0095 | 0.0085 | 40/18/62 |
| hybrid | tesseract_wf1 | no sheet (n=104) | 0.9307 | 0.9257 | -0.0050 | 0.0292 | 34/18/52 |
| ai_cornernet | tesseract_cer | all (n=120) | 0.0819 | 0.1512 | 0.0692 | 0.0406 | 45/18/57 |
| ai_cornernet | tesseract_cer | no sheet (n=104) | 0.0470 | 0.0707 | 0.0237 | 0.9639 | 44/18/42 |
| ai_cornernet | tesseract_wf1 | all (n=120) | 0.8955 | 0.8573 | -0.0383 | 0.0535 | 43/17/60 |
| ai_cornernet | tesseract_wf1 | no sheet (n=104) | 0.9307 | 0.9072 | -0.0235 | 0.2531 | 39/17/48 |
| ai_cornernet_inset | tesseract_cer | all (n=120) | 0.0819 | 0.0814 | -0.0005 | 0.8532 | 49/21/50 |
| ai_cornernet_inset | tesseract_cer | no sheet (n=104) | 0.0470 | 0.0451 | -0.0019 | 0.9349 | 42/21/41 |
| ai_cornernet_inset | tesseract_wf1 | all (n=120) | 0.8955 | 0.8978 | 0.0023 | 0.7428 | 52/21/47 |
| ai_cornernet_inset | tesseract_wf1 | no sheet (n=104) | 0.9307 | 0.9280 | -0.0027 | 0.4788 | 43/21/40 |

## T4b. Variants vs the full screen_adapted (paired, Tesseract; last rows: re-tuned vs original ablation, inset vs plain CNN, where "full" is the second method)

| variant | metric | full | variant_mean | diff | wilcoxon_p | variant better/tie/worse |
|---|---|---|---|---|---|---|
| screen_adapted_noaspect | tesseract_cer | 0.1097 | 0.1014 | -0.0083 | 0.0848 | 40/50/30 |
| screen_adapted_noaspect | tesseract_wf1 | 0.8857 | 0.8913 | 0.0055 | 0.1180 | 40/45/35 |
| screen_adapted_norefine | tesseract_cer | 0.1097 | 0.0965 | -0.0132 | 0.0348 | 59/23/38 |
| screen_adapted_norefine | tesseract_wf1 | 0.8857 | 0.8918 | 0.0061 | 0.0678 | 59/23/38 |
| screen_adapted_nolog | tesseract_cer | 0.1097 | 0.1061 | -0.0036 | 0.5072 | 46/24/50 |
| screen_adapted_nolog | tesseract_wf1 | 0.8857 | 0.8770 | -0.0088 | 0.8827 | 47/27/46 |
| screen_adapted_nochroma | tesseract_cer | 0.1097 | 0.1138 | 0.0041 | 0.5369 | 16/92/12 |
| screen_adapted_nochroma | tesseract_wf1 | 0.8857 | 0.8827 | -0.0031 | 0.8296 | 14/95/11 |
| screen_adapted_nobezel | tesseract_cer | 0.1097 | 0.3079 | 0.1982 | 0.0000 | 30/20/70 |
| screen_adapted_nobezel | tesseract_wf1 | 0.8857 | 0.7063 | -0.1794 | 0.0000 | 29/24/67 |
| screen_adapted_nolog_rt | tesseract_cer | 0.1097 | 0.1024 | -0.0073 | 0.5624 | 46/24/50 |
| screen_adapted_nolog_rt | tesseract_wf1 | 0.8857 | 0.8796 | -0.0062 | 0.7030 | 48/27/45 |
| screen_adapted_nochroma_rt | tesseract_cer | 0.1097 | 0.1138 | 0.0041 | 0.5369 | 16/92/12 |
| screen_adapted_nochroma_rt | tesseract_wf1 | 0.8857 | 0.8827 | -0.0031 | 0.8296 | 14/95/11 |
| screen_adapted_nobezel_rt | tesseract_cer | 0.1097 | 0.1597 | 0.0500 | 0.2805 | 43/51/26 |
| screen_adapted_nobezel_rt | tesseract_wf1 | 0.8857 | 0.8981 | 0.0124 | 0.0136 | 44/52/24 |
| ai_cornernet | tesseract_cer | 0.1097 | 0.1512 | 0.0414 | 0.2817 | 49/16/55 |
| ai_cornernet | tesseract_wf1 | 0.8857 | 0.8573 | -0.0285 | 0.7997 | 53/14/53 |
| ai_cornernet_inset | tesseract_cer | 0.1097 | 0.0814 | -0.0283 | 0.0709 | 65/17/38 |
| ai_cornernet_inset | tesseract_wf1 | 0.8857 | 0.8978 | 0.0121 | 0.0547 | 60/18/42 |
| hybrid | tesseract_cer | 0.1097 | 0.1091 | -0.0006 |  | 1/119/0 |
| hybrid | tesseract_wf1 | 0.8857 | 0.8860 | 0.0003 |  | 1/119/0 |
| screen_adapted_nobezel_rt vs screen_adapted_nobezel | tesseract_cer | 0.3079 | 0.1597 | -0.1481 | 0.0000 | 71/17/32 |
| screen_adapted_nobezel_rt vs screen_adapted_nobezel | tesseract_wf1 | 0.7063 | 0.8981 | 0.1918 | 0.0000 | 75/15/30 |
| screen_adapted_nolog_rt vs screen_adapted_nolog | tesseract_cer | 0.1061 | 0.1024 | -0.0036 |  | 1/119/0 |
| screen_adapted_nolog_rt vs screen_adapted_nolog | tesseract_wf1 | 0.8770 | 0.8796 | 0.0026 |  | 1/119/0 |
| screen_adapted_nochroma_rt vs screen_adapted_nochroma | tesseract_cer | 0.1138 | 0.1138 | 0.0000 |  | 0/120/0 |
| screen_adapted_nochroma_rt vs screen_adapted_nochroma | tesseract_wf1 | 0.8827 | 0.8827 | 0.0000 |  | 0/120/0 |
| ai_cornernet_inset vs ai_cornernet | tesseract_cer | 0.1512 | 0.0814 | -0.0697 | 0.0233 | 57/23/40 |
| ai_cornernet_inset vs ai_cornernet | tesseract_wf1 | 0.8573 | 0.8978 | 0.0406 | 0.2136 | 54/22/44 |

## T5. Paired corner error (% of diagonal). Corner errors below ~0.05% are at the floor of the GT definition (GT corners are the pixel-centre convention, ~0.04% from the visible active-area boundary). The inset CNN is *designed* to lie 1.0% of the diagonal inside its CNN quad, so its corner error is not a quality measure.

| a | b | median_a | median_b | mean_a | mean_b | success_a | success_b | wilcoxon_p | b_better/tie/worse |
|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | screen_adapted | 2.3915 | 0.0589 | 16.2465 | 0.0972 | 0.4583 | 0.9917 | 0.0000 | 120/0/0 |
| screen_adapted | screen_adapted_norefine | 0.0589 | 0.0671 | 0.0972 | 0.1070 | 0.9917 | 0.9917 | 0.0000 | 6/0/114 |
| screen_adapted | screen_adapted_nolog | 0.0589 | 0.0471 | 0.0972 | 0.3691 | 0.9917 | 0.9500 | 0.0000 | 104/0/16 |
| screen_adapted | screen_adapted_nochroma | 0.0589 | 0.0592 | 0.0972 | 0.1544 | 0.9917 | 0.9750 | 0.4144 | 27/76/17 |
| screen_adapted | screen_adapted_nobezel | 0.0589 | 2.6518 | 0.0972 | 2.6951 | 0.9917 | 0.2667 | 0.0000 | 0/8/112 |
| screen_adapted | screen_adapted_nolog_rt | 0.0589 | 0.0471 | 0.0972 | 0.2255 | 0.9917 | 0.9583 | 0.0000 | 105/0/15 |
| screen_adapted | screen_adapted_nochroma_rt | 0.0589 | 0.0592 | 0.0972 | 0.1544 | 0.9917 | 0.9750 | 0.4144 | 27/76/17 |
| screen_adapted | screen_adapted_nobezel_rt | 0.0589 | 0.8460 | 0.0972 | 1.6242 | 0.9917 | 0.7333 | 0.0000 | 1/43/76 |
| screen_adapted_nobezel | screen_adapted_nobezel_rt | 2.6518 | 0.8460 | 2.6951 | 1.6242 | 0.2667 | 0.7333 | 0.0000 | 92/3/25 |
| screen_adapted_nolog | screen_adapted_nolog_rt | 0.0471 | 0.0471 | 0.3691 | 0.2255 | 0.9500 | 0.9583 |  | 1/119/0 |
| screen_adapted | ai_cornernet | 0.0589 | 0.3125 | 0.0972 | 0.4272 | 0.9917 | 1.0000 | 0.0000 | 2/0/118 |
| ai_cornernet | ai_cornernet_inset | 0.3125 | 1.3882 | 0.4272 | 1.4313 | 1.0000 | 0.9667 | 0.0000 | 3/0/117 |
| screen_adapted | hybrid | 0.0589 | 0.0589 | 0.0972 | 0.0897 | 0.9917 | 0.9917 |  | 1/119/0 |
| ai_cornernet | hybrid | 0.3125 | 0.0589 | 0.4272 | 0.0897 | 1.0000 | 0.9917 | 0.0000 | 118/0/2 |

## T6. EasyOCR check (32-sample stratified subset, 8 per angle level)

| method | n | tess_CER | tess_wF1 | easy_CER | easy_WER | easy_wF1 | easy_CER_dark(n=14) | easy_CER_light(n=18) | easy_time_s |
|---|---|---|---|---|---|---|---|---|---|
| none | 32 | 0.647 | 0.357 | 0.475 | 0.750 | 0.588 | 0.478 | 0.473 | 69.149 |
| baseline_contour | 32 | 0.335 | 0.705 | 0.291 | 0.497 | 0.560 | 0.519 | 0.114 | 23.197 |
| screen_adapted | 32 | 0.130 | 0.888 | 0.092 | 0.386 | 0.670 | 0.097 | 0.088 | 25.690 |
| oracle | 32 | 0.075 | 0.901 | 0.093 | 0.392 | 0.664 | 0.099 | 0.089 | 24.941 |

paired (EasyOCR)

| a | b | metric | mean_a | mean_b | wilcoxon_p | b_better/tie/worse |
|---|---|---|---|---|---|---|
| none | screen_adapted | easyocr_cer | 0.4748 | 0.0921 | 0.0000 | 31/0/1 |
| none | screen_adapted | easyocr_wf1 | 0.5877 | 0.6696 | 0.0000 | 27/0/5 |
| baseline_contour | screen_adapted | easyocr_cer | 0.2911 | 0.0921 | 0.0724 | 18/3/11 |
| baseline_contour | screen_adapted | easyocr_wf1 | 0.5603 | 0.6696 | 0.5948 | 16/1/15 |
| screen_adapted | oracle | easyocr_cer | 0.0921 | 0.0932 | 0.2291 | 9/5/18 |
| screen_adapted | oracle | easyocr_wf1 | 0.6696 | 0.6642 | 0.1347 | 13/2/17 |

## T7. SmartDoc-QA (existing dataset, paper documents, Samsung, n=40 multi-distortion images: lighting L2-L4 + perspective angles)

| method | frontal | tilted | all_CER | all_wF1 | quad_area | time_s | by_light |
|---|---|---|---|---|---|---|---|
| none | 0.159 | 0.596 | 0.509 | 0.563 |  | 0.000 | L2: 0.378 / L3: 0.668 / L4: 0.450 |
| baseline_contour | 0.003 | 0.354 | 0.283 | 0.762 | 0.591 | 0.114 | L2: 0.006 / L3: 0.700 / L4: 0.004 |
| screen_adapted | 0.003 | 0.351 | 0.281 | 0.765 | 0.598 | 0.903 | L2: 0.005 / L3: 0.696 / L4: 0.004 |
| ai_cornernet | 0.003 | 0.374 | 0.300 | 0.747 | 0.554 | 0.379 | L2: 0.006 / L3: 0.684 / L4: 0.120 |

| ref | method | n | CER_diff | wilcoxon_p | better/tie/worse |
|---|---|---|---|---|---|
| none | baseline_contour | 40 | -0.2252 | 0.0001 | 32/0/8 |
| none | screen_adapted | 40 | -0.2274 | 0.0002 | 30/1/9 |
| none | ai_cornernet | 40 | -0.2087 | 0.0006 | 29/0/11 |
| baseline_contour | screen_adapted | 40 | -0.0022 | 0.8980 | 15/6/19 |
| baseline_contour | ai_cornernet | 40 | 0.0165 | 0.8752 | 17/4/19 |

viewpoints per lighting condition: L2.0: a-10.0_b-5.0, a0.0_b0.0; L3.0: a-10.0_b5.0, a5.0_b10.0; L4.0: a-5.0_b10.0

## T7b. SmartDoc-QA (existing dataset, paper documents, Samsung, n=50 single-distortion lighting images: frontal (a0_b0), lighting L1-L5)

| method | frontal | all_CER | all_wF1 | quad_area | time_s | by_light |
|---|---|---|---|---|---|---|
| none | 0.229 | 0.229 | 0.814 |  | 0.000 | L1: 0.087 / L2: 0.111 / L3: 0.435 / L4: 0.138 / L5: 0.372 |
| baseline_contour | 0.158 | 0.158 | 0.862 | 0.595 | 0.037 | L1: 0.003 / L2: 0.002 / L3: 0.710 / L4: 0.003 / L5: 0.074 |
| screen_adapted | 0.158 | 0.158 | 0.861 | 0.601 | 0.859 | L1: 0.003 / L2: 0.002 / L3: 0.713 / L4: 0.003 / L5: 0.068 |
| ai_cornernet | 0.289 | 0.289 | 0.769 | 0.542 | 0.287 | L1: 0.014 / L2: 0.002 / L3: 0.892 / L4: 0.233 / L5: 0.302 |

| ref | method | n | CER_diff | wilcoxon_p | better/tie/worse |
|---|---|---|---|---|---|
| none | baseline_contour | 50 | -0.0703 | 0.0192 | 35/3/12 |
| none | screen_adapted | 50 | -0.0707 | 0.0133 | 36/3/11 |
| none | ai_cornernet | 50 | 0.0601 | 0.4745 | 26/4/20 |
| baseline_contour | screen_adapted | 50 | -0.0004 | 0.8302 | 16/17/17 |
| baseline_contour | ai_cornernet | 50 | 0.1304 | 0.0001 | 8/11/31 |

viewpoints per lighting condition: L1.0: a0.0_b0.0; L2.0: a0.0_b0.0; L3.0: a0.0_b0.0; L4.0: a0.0_b0.0; L5.0: a0.0_b0.0

## T8. Aspect-ratio error (% of the true aspect, mean) per angle level

(only methods that return an aspect; for aspect=None methods evalkit uses the mean side lengths, whose error is in T9)

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.697 | 0.862 | 0.657 | 1.209 |
| ai_cornernet_inset | 1.253 | 1.441 | 1.592 | 2.207 |
| baseline_contour_aspect | 80.118 | 165.668 | 178.266 | 84.853 |
| hybrid | 0.146 | 0.139 | 0.048 | 0.137 |
| screen_adapted | 0.146 | 0.139 | 0.048 | 0.135 |
| screen_adapted_nobezel | 2.609 | 2.907 | 2.832 | 3.223 |
| screen_adapted_nobezel_rt | 4.121 | 7.700 | 9.379 | 3.540 |
| screen_adapted_nochroma | 0.147 | 0.312 | 0.049 | 0.136 |
| screen_adapted_nochroma_rt | 0.147 | 0.312 | 0.049 | 0.136 |
| screen_adapted_nolog | 0.218 | 5.810 | 0.131 | 0.242 |
| screen_adapted_nolog_rt | 0.218 | 0.471 | 0.131 | 0.242 |
| screen_adapted_norefine | 0.144 | 0.137 | 0.046 | 0.145 |

## T9. Failure modes (success < 2%; "outer bezel" = within 1% of the outer monitor boundary)

| method | group | full frame | outer bezel | success | wrong quad |
|---|---|---|---|---|---|
| ai_cornernet | code_dark/terminal | 0 | 0 | 34 | 0 |
| ai_cornernet | other themes | 0 | 0 | 86 | 0 |
| ai_cornernet_inset | code_dark/terminal | 0 | 0 | 33 | 1 |
| ai_cornernet_inset | other themes | 0 | 0 | 83 | 3 |
| baseline_contour | code_dark/terminal | 0 | 9 | 4 | 21 |
| baseline_contour | other themes | 7 | 3 | 51 | 25 |
| hybrid | code_dark/terminal | 0 | 0 | 33 | 1 |
| hybrid | other themes | 0 | 0 | 86 | 0 |
| screen_adapted | code_dark/terminal | 0 | 1 | 33 | 0 |
| screen_adapted | other themes | 0 | 0 | 86 | 0 |
| screen_adapted_nobezel | code_dark/terminal | 0 | 23 | 7 | 4 |
| screen_adapted_nobezel | other themes | 0 | 45 | 25 | 16 |
| screen_adapted_nobezel_rt | code_dark/terminal | 0 | 0 | 26 | 8 |
| screen_adapted_nobezel_rt | other themes | 0 | 0 | 62 | 24 |

by bezel albedo (0.03/0.05 black, 0.25 silver)

| method | bezel | full frame | outer bezel | success | wrong quad |
|---|---|---|---|---|---|
| ai_cornernet | black 0.03 | 0 | 0 | 39 | 0 |
| ai_cornernet | black 0.05 | 0 | 0 | 43 | 0 |
| ai_cornernet | silver 0.25 | 0 | 0 | 38 | 0 |
| ai_cornernet_inset | black 0.03 | 0 | 0 | 38 | 1 |
| ai_cornernet_inset | black 0.05 | 0 | 0 | 42 | 1 |
| ai_cornernet_inset | silver 0.25 | 0 | 0 | 36 | 2 |
| baseline_contour | black 0.03 | 2 | 8 | 15 | 14 |
| baseline_contour | black 0.05 | 4 | 4 | 21 | 14 |
| baseline_contour | silver 0.25 | 1 | 0 | 19 | 18 |
| hybrid | black 0.03 | 0 | 0 | 39 | 0 |
| hybrid | black 0.05 | 0 | 0 | 42 | 1 |
| hybrid | silver 0.25 | 0 | 0 | 38 | 0 |
| screen_adapted | black 0.03 | 0 | 0 | 39 | 0 |
| screen_adapted | black 0.05 | 0 | 1 | 42 | 0 |
| screen_adapted | silver 0.25 | 0 | 0 | 38 | 0 |
| screen_adapted_nobezel | black 0.03 | 0 | 29 | 7 | 3 |
| screen_adapted_nobezel | black 0.05 | 0 | 27 | 9 | 7 |
| screen_adapted_nobezel | silver 0.25 | 0 | 12 | 16 | 10 |
| screen_adapted_nobezel_rt | black 0.03 | 0 | 0 | 33 | 6 |
| screen_adapted_nobezel_rt | black 0.05 | 0 | 0 | 26 | 17 |
| screen_adapted_nobezel_rt | silver 0.25 | 0 | 0 | 29 | 9 |

all failures (corner err >= 2%): fraction within 1% of the outer monitor outline, fraction whose quad encloses the GT area (area ratio > 1)

| method | n_fail | within_1pct_of_outer | enclose_gt | area_ratio_median | err_median |
|---|---|---|---|---|---|
| ai_cornernet_inset | 4 | 0.000 | 0.000 | 0.917 | 2.247 |
| baseline_contour | 65 | 0.185 | 0.292 | 0.194 | 44.588 |
| hybrid | 1 | 0.000 | 1.000 | 1.058 | 2.191 |
| screen_adapted | 1 | 1.000 | 1.000 | 1.143 | 3.089 |
| screen_adapted_nobezel | 88 | 0.773 | 1.000 | 1.136 | 3.252 |
| screen_adapted_nobezel_rt | 32 | 0.000 | 0.062 | 0.901 | 3.214 |

median aspect error [%] per tilt level, mean-side-length rule on each method's corners

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.46 | 1.67 | 4.80 | 9.73 |
| ai_cornernet_inset | 1.17 | 1.39 | 5.43 | 11.49 |
| baseline_contour | 4.11 | 4.24 | 7.47 | 16.37 |
| hybrid | 0.04 | 1.42 | 4.59 | 9.59 |
| screen_adapted | 0.04 | 1.42 | 4.59 | 9.59 |
| screen_adapted_nobezel | 2.32 | 4.07 | 6.34 | 7.28 |
| screen_adapted_nobezel_rt | 3.08 | 3.27 | 6.56 | 8.95 |

median aspect error [%] of the returned (metric) aspect

| method | 0 | 15 | 30 | 45 |
|---|---|---|---|---|
| ai_cornernet | 0.51 | 0.52 | 0.58 | 0.82 |
| ai_cornernet_inset | 1.21 | 1.45 | 1.58 | 2.03 |
| hybrid | 0.04 | 0.04 | 0.05 | 0.04 |
| screen_adapted | 0.04 | 0.04 | 0.05 | 0.04 |
| screen_adapted_nobezel | 2.32 | 2.70 | 2.83 | 3.09 |
| screen_adapted_nobezel_rt | 3.08 | 3.28 | 4.35 | 3.24 |

## T10. Detection under combined artifacts (blur + glare + noise): combo DEV set (train distribution; no enhancement, rectification + Tesseract only). "dark" = code_dark/terminal. The corner error / success of ai_cornernet_inset include its deliberate inset, so only its OCR columns are comparable.

all

| method | n | success_<2% | success_dark(n=29) | success_other(n=91) | err<1% | corner_err_mean | corner_err_median | aspect_err_mean | aspect_err_median | CER | CER_no_sheet | CER_dark | CER_light | wF1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | 120 | 0.292 | 0.000 | 0.385 | 0.275 | 20.591 | 14.805 | 73.662 | 14.727 | 0.744 | 0.708 | 0.939 | 0.682 | 0.235 |
| screen_adapted | 120 | 0.692 | 0.448 | 0.769 | 0.600 | 1.989 | 0.138 | 3.419 | 0.214 | 0.512 | 0.468 | 0.576 | 0.492 | 0.449 |
| ai_cornernet | 120 | 0.758 | 0.517 | 0.835 | 0.542 | 1.500 | 0.897 | 3.285 | 1.165 | 0.508 | 0.461 | 0.617 | 0.474 | 0.462 |
| ai_cornernet_inset | 120 | 0.608 | 0.379 | 0.681 | 0.033 | 2.354 | 1.760 | 3.764 | 1.626 | 0.490 | 0.437 | 0.618 | 0.449 | 0.475 |
| hybrid | 120 | 0.867 | 0.483 | 0.989 | 0.742 | 0.953 | 0.109 | 1.926 | 0.130 | 0.459 | 0.405 | 0.611 | 0.411 | 0.495 |
| oracle | 120 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.439 | 0.393 | 0.556 | 0.401 | 0.504 |

first 40

| method | n | success_<2% | success_dark(n=10) | success_other(n=30) | err<1% | corner_err_mean | corner_err_median | aspect_err_mean | aspect_err_median | CER | CER_no_sheet | CER_dark | CER_light | wF1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | 40 | 0.275 | 0.000 | 0.367 | 0.250 | 18.907 | 15.034 | 39.228 | 14.808 | 0.707 | 0.663 | 0.859 | 0.657 | 0.268 |
| screen_adapted | 40 | 0.675 | 0.300 | 0.800 | 0.600 | 2.675 | 0.138 | 4.336 | 0.204 | 0.485 | 0.441 | 0.612 | 0.443 | 0.457 |
| ai_cornernet | 40 | 0.800 | 0.600 | 0.867 | 0.500 | 1.371 | 0.971 | 3.440 | 1.443 | 0.494 | 0.426 | 0.657 | 0.440 | 0.473 |
| ai_cornernet_inset | 40 | 0.600 | 0.400 | 0.667 | 0.025 | 2.203 | 1.727 | 3.831 | 1.650 | 0.470 | 0.397 | 0.675 | 0.402 | 0.478 |
| hybrid | 40 | 0.850 | 0.500 | 0.967 | 0.750 | 0.831 | 0.116 | 1.898 | 0.134 | 0.448 | 0.376 | 0.657 | 0.379 | 0.494 |
| oracle | 40 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.428 | 0.370 | 0.617 | 0.365 | 0.504 |

new 80

| method | n | success_<2% | success_dark(n=19) | success_other(n=61) | err<1% | corner_err_mean | corner_err_median | aspect_err_mean | aspect_err_median | CER | CER_no_sheet | CER_dark | CER_light | wF1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | 80 | 0.300 | 0.000 | 0.393 | 0.287 | 21.434 | 14.625 | 90.879 | 14.479 | 0.762 | 0.730 | 0.981 | 0.694 | 0.219 |
| screen_adapted | 80 | 0.700 | 0.526 | 0.754 | 0.600 | 1.646 | 0.137 | 2.960 | 0.214 | 0.526 | 0.482 | 0.557 | 0.516 | 0.445 |
| ai_cornernet | 80 | 0.738 | 0.474 | 0.820 | 0.562 | 1.564 | 0.860 | 3.207 | 0.992 | 0.515 | 0.478 | 0.596 | 0.490 | 0.457 |
| ai_cornernet_inset | 80 | 0.613 | 0.368 | 0.689 | 0.037 | 2.430 | 1.811 | 3.730 | 1.623 | 0.500 | 0.456 | 0.589 | 0.472 | 0.474 |
| hybrid | 80 | 0.875 | 0.474 | 1.000 | 0.738 | 1.014 | 0.107 | 1.940 | 0.126 | 0.465 | 0.419 | 0.586 | 0.427 | 0.496 |
| oracle | 80 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.444 | 0.405 | 0.525 | 0.419 | 0.504 |

paired vs hybrid (all samples)

| other | n | success only other / only hybrid | McNemar_exact_p | corner_err hybrid better/tie/worse | corner_err_wilcoxon_p | CER other | CER hybrid | CER_wilcoxon_p | CER hybrid better/tie/worse |
|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | 120 | 0 / 69 | 0.0000 | 117/0/3 | 0.0000 | 0.7437 | 0.4592 | 0.0000 | 82/11/27 |
| screen_adapted | 120 | 2 / 23 | 0.0000 | 37/69/14 | 0.0014 | 0.5124 | 0.4592 | 0.0152 | 31/72/17 |
| ai_cornernet | 120 | 5 / 18 | 0.0106 | 95/12/13 | 0.0000 | 0.5083 | 0.4592 | 0.0080 | 60/20/40 |
| ai_cornernet_inset | 120 | 5 / 36 | 0.0000 | 109/0/11 | 0.0000 | 0.4899 | 0.4592 | 0.0042 | 64/14/42 |

## T12. Tesseract CER vs corner error, dark vs light content (pooled over 11 detector runs: baseline_contour, screen_adapted, screen_adapted_norefine, screen_adapted_nolog, screen_adapted_nochroma, screen_adapted_nobezel, screen_adapted_nolog_rt, screen_adapted_nochroma_rt, screen_adapted_nobezel_rt, ai_cornernet, hybrid). Descriptive only: the bins are confounded by method and theme; see T13 for the controlled experiment.

all themes

| corner_err_bin_%  | CER dark | CER light | frac_CER>=0.99 dark | frac_CER>=0.99 light | n dark | n light |
|---|---|---|---|---|---|---|
| (0.0, 0.2] | 0.074 | 0.112 | 0.000 | 0.003 | 328 | 573 |
| (0.2, 0.5] | 0.042 | 0.240 | 0.000 | 0.102 | 22 | 49 |
| (0.5, 1.0] | 0.077 | 0.418 | 0.000 | 0.033 | 48 | 30 |
| (1.0, 2.0] | 0.090 | 0.569 | 0.000 | 0.143 | 30 | 35 |
| (2.0, 5.0] | 0.058 | 0.384 | 0.000 | 0.138 | 74 | 80 |
| (5.0, 100.0] | 0.866 | 0.633 | 0.784 | 0.286 | 37 | 14 |

without sheet

| corner_err_bin_%  | CER dark | CER light | frac_CER>=0.99 dark | frac_CER>=0.99 light | n dark | n light |
|---|---|---|---|---|---|---|
| (0.0, 0.2] | 0.074 | 0.026 | 0.000 | 0.000 | 328 | 463 |
| (0.2, 0.5] | 0.042 | 0.073 | 0.000 | 0.053 | 22 | 38 |
| (0.5, 1.0] | 0.077 | 0.099 | 0.000 | 0.083 | 48 | 12 |
| (1.0, 2.0] | 0.090 | 0.301 | 0.000 | 0.118 | 30 | 17 |
| (2.0, 5.0] | 0.058 | 0.242 | 0.000 | 0.113 | 74 | 62 |
| (5.0, 100.0] | 0.866 | 0.605 | 0.784 | 0.231 | 37 | 13 |

## T13. Controlled bezel-sliver experiment (dev set, train distribution, no `sheet`; dark n=44, light n=54; experiments/persp_margin.py)

GT corners, every side moved by pct % of the diagonal (+ outwards = bezel sliver inside the crop, - = inset)

| pct  | CER dark | CER light | wF1 dark | wF1 light | empty output dark | empty output light | corner_err dark | corner_err light | CER all |
|---|---|---|---|---|---|---|---|---|---|
| -1.000 | 0.084 | 0.038 | 0.882 | 0.903 | 0.000 | 0.000 | 1.429 | 1.427 | 0.059 |
| -0.500 | 0.092 | 0.040 | 0.884 | 0.901 | 0.000 | 0.000 | 0.714 | 0.714 | 0.063 |
| -0.200 | 0.092 | 0.040 | 0.879 | 0.901 | 0.000 | 0.000 | 0.286 | 0.285 | 0.063 |
| 0.000 | 0.088 | 0.038 | 0.884 | 0.901 | 0.000 | 0.000 | 0.000 | 0.000 | 0.061 |
| 0.100 | 0.085 | 0.045 | 0.881 | 0.894 | 0.000 | 0.000 | 0.143 | 0.143 | 0.063 |
| 0.200 | 0.075 | 0.175 | 0.882 | 0.780 | 0.000 | 0.130 | 0.286 | 0.285 | 0.130 |
| 0.500 | 0.095 | 0.382 | 0.883 | 0.597 | 0.000 | 0.259 | 0.714 | 0.714 | 0.253 |

CNN corners inset by pct %

| pct  | CER dark | CER light | wF1 dark | wF1 light | empty output dark | empty output light | corner_err dark | corner_err light | CER all |
|---|---|---|---|---|---|---|---|---|---|
| 0.000 | 0.093 | 0.058 | 0.871 | 0.887 | 0.000 | 0.019 | 0.813 | 0.288 | 0.074 |
| 0.300 | 0.109 | 0.036 | 0.873 | 0.900 | 0.000 | 0.000 | 0.844 | 0.516 | 0.069 |
| 0.600 | 0.106 | 0.042 | 0.868 | 0.900 | 0.000 | 0.000 | 1.078 | 0.912 | 0.071 |
| 1.000 | 0.097 | 0.042 | 0.866 | 0.899 | 0.000 | 0.000 | 1.528 | 1.470 | 0.067 |

## T14. Tesseract test-retest noise: oracle rectification vs the same with the GT corners shifted by 0.25 px in x and y (median 0.018% of the diagonal)

| photos | metric | oracle | shifted | mean_|diff| | median_|diff| | max_|diff| | frac_|diff|>0.05 | wilcoxon_p |
|---|---|---|---|---|---|---|---|---|
| all (n=120) | tesseract_cer | 0.0819 | 0.1108 | 0.0605 | 0.0028 | 0.8037 | 0.1583 | 0.4440 |
| all (n=120) | tesseract_wf1 | 0.8955 | 0.8884 | 0.0201 | 0.0077 | 0.2025 | 0.0917 | 0.3365 |
| no sheet (n=104) | tesseract_cer | 0.0470 | 0.0464 | 0.0157 | 0.0023 | 0.4205 | 0.0769 | 0.7392 |
| no sheet (n=104) | tesseract_wf1 | 0.9307 | 0.9293 | 0.0134 | 0.0065 | 0.1479 | 0.0481 | 0.8894 |
| sheet (n=16) | tesseract_cer | 0.3088 | 0.5298 | 0.3518 | 0.1232 | 0.8037 | 0.6875 | 0.0833 |
| sheet (n=16) | tesseract_wf1 | 0.6667 | 0.6225 | 0.0630 | 0.0351 | 0.2025 | 0.3750 | 0.0833 |

## T11. Detector runtime per 2400x1800 photo [s] (single process, 12 test photos, run_persp.py timing; machine shared with other jobs, load average 128)

| method | median | mean | max |
|---|---|---|---|
| baseline_contour | 0.019 | 0.028 | 0.063 |
| screen_adapted | 0.865 | 0.853 | 1.154 |
| screen_adapted_norefine | 0.546 | 0.564 | 0.766 |
| ai_cornernet | 0.119 | 0.120 | 0.165 |
| hybrid | 0.958 | 0.970 | 1.351 |
