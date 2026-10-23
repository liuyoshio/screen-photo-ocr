All p-values are two-sided Wilcoxon signed-rank tests on per-photo differences; "q" is the Benjamini-Hochberg q-value over ALL paired tests in this file (one family, m tests: see the end). Page polarity ("dark", "light") is the ground truth from the clean reference capture (median grey < 110), not the theme name: 17 of the 30 slide pages are dark.

## Overall (Tesseract, 180 test photos; dark pages n=60, light non-sheet n=89)

| method | category | CER | WER | wF1 | CER_no_sheet | CER_light_no_sheet | CER_dark | PSNR | SSIM | PSNR_affine | pool_time_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | baseline | 0.231 | 0.290 | 0.795 | 0.190 | 0.141 | 0.262 | 25.783 | 0.867 | 28.076 | 0.737 |
| clahe | conventional | 0.253 | 0.335 | 0.783 | 0.195 | 0.184 | 0.212 | 21.794 | 0.601 | 26.259 | 1.089 |
| bg_divide | conventional | 0.370 | 0.487 | 0.649 | 0.305 | 0.021 | 0.726 | 6.740 | 0.555 | 25.469 | 0.662 |
| homomorphic | conventional | 0.137 | 0.201 | 0.891 | 0.082 | 0.041 | 0.144 | 16.929 | 0.572 | 28.074 | 0.790 |
| sauvola | conventional | 0.426 | 0.527 | 0.523 | 0.424 | 0.107 | 0.894 | 5.807 | 0.619 | 23.899 | 1.398 |
| screen_adapted | adapted | 0.083 | 0.149 | 0.922 | 0.044 | 0.023 | 0.076 | 31.363 | 0.960 | 33.991 | 3.600 |
| screen_adapted_full | adapted | 0.062 | 0.130 | 0.922 | 0.034 | 0.017 | 0.060 | 10.094 | 0.539 | 33.296 | 2.398 |
| screen_adapted_kd04 | adapted | 0.077 | 0.139 | 0.927 | 0.038 | 0.023 | 0.059 | 31.584 | 0.960 | 34.540 | 1.176 |
| screen_adapted_full_kd04 | adapted | 0.065 | 0.131 | 0.921 | 0.037 | 0.017 | 0.068 | 10.194 | 0.544 | 33.484 | 1.384 |
| ai_deglare | ai | 0.128 | 0.185 | 0.865 | 0.095 | 0.018 | 0.208 | 31.673 | 0.891 | 33.079 | 0.590 |
| ai_deglare_v1 | ai | 0.135 | 0.200 | 0.847 | 0.092 | 0.033 | 0.181 | 31.904 | 0.912 | 33.541 | 1.463 |
| oracle_ref | oracle | 0.056 | 0.104 | 0.920 | 0.030 | 0.012 | 0.058 | 99.000 | 1.000 |  | 0.498 |

## CER per artifact type

| method | window | lamp | ceiling | haze | backlight |
|---|---|---|---|---|---|
| none | 0.213 | 0.288 | 0.221 | 0.157 | 0.277 |
| clahe | 0.275 | 0.315 | 0.251 | 0.246 | 0.175 |
| bg_divide | 0.406 | 0.450 | 0.303 | 0.391 | 0.300 |
| homomorphic | 0.245 | 0.142 | 0.089 | 0.083 | 0.127 |
| sauvola | 0.397 | 0.535 | 0.470 | 0.417 | 0.314 |
| screen_adapted | 0.094 | 0.113 | 0.077 | 0.036 | 0.094 |
| screen_adapted_full | 0.070 | 0.050 | 0.051 | 0.035 | 0.105 |
| screen_adapted_kd04 | 0.090 | 0.120 | 0.057 | 0.032 | 0.088 |
| screen_adapted_full_kd04 | 0.072 | 0.062 | 0.043 | 0.020 | 0.125 |
| ai_deglare | 0.115 | 0.188 | 0.118 | 0.116 | 0.102 |
| ai_deglare_v1 | 0.148 | 0.185 | 0.091 | 0.129 | 0.124 |
| oracle_ref | 0.022 | 0.097 | 0.042 | 0.018 | 0.100 |

## wF1 per artifact type

| method | window | lamp | ceiling | haze | backlight |
|---|---|---|---|---|---|
| none | 0.816 | 0.725 | 0.776 | 0.823 | 0.833 |
| clahe | 0.787 | 0.756 | 0.768 | 0.778 | 0.826 |
| bg_divide | 0.708 | 0.592 | 0.626 | 0.605 | 0.714 |
| homomorphic | 0.872 | 0.895 | 0.891 | 0.895 | 0.904 |
| sauvola | 0.588 | 0.447 | 0.456 | 0.523 | 0.603 |
| screen_adapted | 0.934 | 0.929 | 0.910 | 0.926 | 0.910 |
| screen_adapted_full | 0.933 | 0.919 | 0.918 | 0.927 | 0.914 |
| screen_adapted_kd04 | 0.939 | 0.929 | 0.922 | 0.933 | 0.912 |
| screen_adapted_full_kd04 | 0.935 | 0.913 | 0.917 | 0.933 | 0.906 |
| ai_deglare | 0.893 | 0.837 | 0.863 | 0.856 | 0.876 |
| ai_deglare_v1 | 0.864 | 0.815 | 0.882 | 0.821 | 0.853 |
| oracle_ref | 0.948 | 0.896 | 0.937 | 0.943 | 0.877 |

## PSNR per artifact type

| method | window | lamp | ceiling | haze | backlight |
|---|---|---|---|---|---|
| none | 26.25 | 23.62 | 25.23 | 26.82 | 26.98 |
| clahe | 21.57 | 21.51 | 21.12 | 21.96 | 22.80 |
| bg_divide | 7.00 | 6.58 | 6.44 | 6.66 | 7.02 |
| homomorphic | 16.99 | 17.88 | 16.40 | 15.86 | 17.51 |
| sauvola | 6.04 | 5.54 | 5.52 | 5.80 | 6.13 |
| screen_adapted | 31.95 | 30.52 | 30.47 | 32.21 | 31.66 |
| screen_adapted_full | 9.69 | 10.68 | 10.25 | 9.92 | 9.93 |
| screen_adapted_kd04 | 31.95 | 30.71 | 31.07 | 32.23 | 31.98 |
| screen_adapted_full_kd04 | 9.77 | 10.79 | 10.42 | 9.97 | 10.02 |
| ai_deglare | 32.46 | 30.20 | 31.01 | 30.58 | 34.12 |
| ai_deglare_v1 | 32.56 | 30.00 | 31.79 | 30.57 | 34.59 |
| oracle_ref | 99.00 | 99.00 | 99.00 | 99.00 | 99.00 |

## CER per strength

| method | 0.15 | 0.35 | 0.6 |
|---|---|---|---|
| none | 0.159 | 0.224 | 0.311 |
| clahe | 0.236 | 0.170 | 0.351 |
| bg_divide | 0.333 | 0.398 | 0.379 |
| homomorphic | 0.099 | 0.105 | 0.208 |
| sauvola | 0.354 | 0.423 | 0.503 |
| screen_adapted | 0.085 | 0.088 | 0.075 |
| screen_adapted_full | 0.064 | 0.051 | 0.071 |
| screen_adapted_kd04 | 0.081 | 0.079 | 0.071 |
| screen_adapted_full_kd04 | 0.072 | 0.053 | 0.069 |
| ai_deglare | 0.100 | 0.141 | 0.143 |
| ai_deglare_v1 | 0.130 | 0.154 | 0.122 |
| oracle_ref | 0.059 | 0.054 | 0.055 |

## PSNR per strength

| method | 0.15 | 0.35 | 0.6 |
|---|---|---|---|
| none | 30.34 | 23.82 | 23.20 |
| clahe | 23.73 | 20.63 | 21.03 |
| bg_divide | 7.12 | 6.38 | 6.71 |
| homomorphic | 16.26 | 17.46 | 17.07 |
| sauvola | 6.23 | 5.45 | 5.73 |
| screen_adapted | 33.32 | 29.93 | 30.83 |
| screen_adapted_full | 9.36 | 11.07 | 9.86 |
| screen_adapted_kd04 | 33.49 | 30.18 | 31.08 |
| screen_adapted_full_kd04 | 9.41 | 11.22 | 9.95 |
| ai_deglare | 34.79 | 30.22 | 30.01 |
| ai_deglare_v1 | 34.88 | 30.69 | 30.14 |
| oracle_ref | 99.00 | 99.00 | 99.00 |

## CER per type x strength (main methods)

| method | back@0.15 | back@0.35 | back@0.6 | ceil@0.15 | ceil@0.35 | ceil@0.6 | haze@0.15 | haze@0.35 | haze@0.6 | lamp@0.15 | lamp@0.35 | lamp@0.6 | wind@0.15 | wind@0.35 | wind@0.6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 0.288 | 0.240 | 0.303 | 0.073 | 0.221 | 0.368 | 0.066 | 0.210 | 0.195 | 0.245 | 0.221 | 0.399 | 0.123 | 0.227 | 0.290 |
| clahe | 0.132 | 0.107 | 0.286 | 0.189 | 0.299 | 0.264 | 0.184 | 0.179 | 0.377 | 0.417 | 0.111 | 0.419 | 0.258 | 0.157 | 0.410 |
| bg_divide | 0.234 | 0.323 | 0.344 | 0.294 | 0.313 | 0.302 | 0.386 | 0.444 | 0.343 | 0.393 | 0.475 | 0.483 | 0.359 | 0.434 | 0.424 |
| homomorphic | 0.181 | 0.037 | 0.164 | 0.046 | 0.067 | 0.155 | 0.021 | 0.177 | 0.050 | 0.089 | 0.117 | 0.221 | 0.158 | 0.128 | 0.449 |
| sauvola | 0.361 | 0.221 | 0.359 | 0.270 | 0.544 | 0.596 | 0.398 | 0.455 | 0.398 | 0.426 | 0.603 | 0.576 | 0.313 | 0.292 | 0.585 |
| screen_adapted | 0.117 | 0.079 | 0.085 | 0.048 | 0.100 | 0.084 | 0.020 | 0.071 | 0.017 | 0.153 | 0.101 | 0.087 | 0.088 | 0.091 | 0.104 |
| screen_adapted_full | 0.150 | 0.080 | 0.084 | 0.048 | 0.047 | 0.059 | 0.021 | 0.067 | 0.015 | 0.081 | 0.041 | 0.027 | 0.021 | 0.020 | 0.169 |
| ai_deglare | 0.131 | 0.072 | 0.103 | 0.062 | 0.221 | 0.073 | 0.039 | 0.151 | 0.159 | 0.205 | 0.158 | 0.202 | 0.064 | 0.103 | 0.178 |
| oracle_ref | 0.124 | 0.078 | 0.097 | 0.033 | 0.074 | 0.019 | 0.022 | 0.019 | 0.014 | 0.099 | 0.078 | 0.114 | 0.016 | 0.018 | 0.033 |

## CER per page theme (slides split by polarity)

| method | code_dark | code_light | doc_light | sheet | slide_dark | slide_light | terminal | web_light |
|---|---|---|---|---|---|---|---|---|
| none | 0.322 | 0.338 | 0.136 | 0.431 | 0.162 | 0.041 | 0.271 | 0.036 |
| clahe | 0.252 | 0.444 | 0.241 | 0.529 | 0.162 | 0.021 | 0.201 | 0.010 |
| bg_divide | 0.830 | 0.043 | 0.011 | 0.683 | 0.660 | 0.029 | 0.633 | 0.009 |
| homomorphic | 0.167 | 0.111 | 0.023 | 0.401 | 0.044 | 0.030 | 0.209 | 0.006 |
| sauvola | 0.955 | 0.342 | 0.033 | 0.437 | 0.896 | 0.031 | 0.799 | 0.018 |
| screen_adapted | 0.070 | 0.045 | 0.010 | 0.268 | 0.012 | 0.031 | 0.151 | 0.012 |
| screen_adapted_full | 0.037 | 0.033 | 0.007 | 0.196 | 0.012 | 0.030 | 0.143 | 0.006 |
| screen_adapted_kd04 | 0.034 | 0.045 | 0.010 | 0.268 | 0.012 | 0.031 | 0.145 | 0.012 |
| screen_adapted_full_kd04 | 0.040 | 0.033 | 0.007 | 0.196 | 0.015 | 0.030 | 0.162 | 0.006 |
| ai_deglare | 0.191 | 0.035 | 0.007 | 0.289 | 0.082 | 0.030 | 0.362 | 0.008 |
| ai_deglare_v1 | 0.172 | 0.029 | 0.012 | 0.342 | 0.032 | 0.030 | 0.343 | 0.053 |
| oracle_ref | 0.036 | 0.026 | 0.003 | 0.178 | 0.012 | 0.017 | 0.139 | 0.005 |

## wF1 per page theme (slides split by polarity)

| method | code_dark | code_light | doc_light | sheet | slide_dark | slide_light | terminal | web_light |
|---|---|---|---|---|---|---|---|---|
| none | 0.705 | 0.630 | 0.862 | 0.714 | 0.844 | 0.943 | 0.775 | 0.950 |
| clahe | 0.750 | 0.539 | 0.760 | 0.687 | 0.846 | 0.950 | 0.849 | 0.972 |
| bg_divide | 0.037 | 0.873 | 0.980 | 0.839 | 0.057 | 0.958 | 0.262 | 0.978 |
| homomorphic | 0.817 | 0.805 | 0.970 | 0.829 | 0.928 | 0.954 | 0.891 | 0.977 |
| sauvola | 0.013 | 0.552 | 0.921 | 0.563 | 0.065 | 0.941 | 0.098 | 0.919 |
| screen_adapted | 0.871 | 0.867 | 0.982 | 0.872 | 0.969 | 0.953 | 0.914 | 0.978 |
| screen_adapted_full | 0.871 | 0.882 | 0.983 | 0.874 | 0.969 | 0.952 | 0.893 | 0.978 |
| screen_adapted_kd04 | 0.904 | 0.867 | 0.982 | 0.872 | 0.970 | 0.953 | 0.919 | 0.978 |
| screen_adapted_full_kd04 | 0.889 | 0.882 | 0.983 | 0.874 | 0.966 | 0.952 | 0.850 | 0.978 |
| ai_deglare | 0.783 | 0.875 | 0.981 | 0.760 | 0.897 | 0.957 | 0.720 | 0.973 |
| ai_deglare_v1 | 0.760 | 0.882 | 0.980 | 0.679 | 0.921 | 0.955 | 0.716 | 0.952 |
| oracle_ref | 0.916 | 0.897 | 0.985 | 0.798 | 0.970 | 0.962 | 0.908 | 0.980 |

## CER per artifact type, light, no sheet pages only (n=89)

| method | window | lamp | ceiling | haze | backlight | all | wF1 all | PSNR_affine all |
|---|---|---|---|---|---|---|---|---|
| none | 0.081 | 0.206 | 0.220 | 0.077 | 0.113 | 0.141 | 0.844 | 31.894 |
| clahe | 0.123 | 0.302 | 0.284 | 0.145 | 0.062 | 0.184 | 0.802 | 29.433 |
| bg_divide | 0.018 | 0.020 | 0.033 | 0.023 | 0.009 | 0.021 | 0.949 | 31.216 |
| homomorphic | 0.068 | 0.025 | 0.071 | 0.016 | 0.021 | 0.041 | 0.928 | 30.554 |
| sauvola | 0.058 | 0.110 | 0.216 | 0.109 | 0.021 | 0.107 | 0.828 | 28.267 |
| screen_adapted | 0.009 | 0.019 | 0.051 | 0.018 | 0.011 | 0.023 | 0.947 | 36.453 |
| screen_adapted_full | 0.009 | 0.008 | 0.030 | 0.018 | 0.013 | 0.017 | 0.951 | 35.799 |
| screen_adapted_kd04 | 0.009 | 0.019 | 0.051 | 0.018 | 0.011 | 0.023 | 0.947 | 36.453 |
| screen_adapted_full_kd04 | 0.009 | 0.008 | 0.030 | 0.018 | 0.013 | 0.017 | 0.951 | 35.799 |
| ai_deglare | 0.012 | 0.008 | 0.035 | 0.020 | 0.010 | 0.018 | 0.947 | 36.604 |
| ai_deglare_v1 | 0.048 | 0.017 | 0.056 | 0.018 | 0.020 | 0.033 | 0.942 | 36.521 |
| oracle_ref | 0.009 | 0.007 | 0.015 | 0.016 | 0.009 | 0.012 | 0.957 |  |

## CER per artifact type, light incl. sheet pages only (n=120)

| method | window | lamp | ceiling | haze | backlight | all | wF1 all | PSNR_affine all |
|---|---|---|---|---|---|---|---|---|
| none | 0.162 | 0.284 | 0.211 | 0.066 | 0.344 | 0.216 | 0.810 | 31.592 |
| clahe | 0.267 | 0.400 | 0.306 | 0.212 | 0.199 | 0.273 | 0.772 | 29.081 |
| bg_divide | 0.261 | 0.260 | 0.068 | 0.158 | 0.201 | 0.192 | 0.920 | 29.416 |
| homomorphic | 0.258 | 0.167 | 0.068 | 0.015 | 0.143 | 0.134 | 0.902 | 29.831 |
| sauvola | 0.211 | 0.288 | 0.208 | 0.131 | 0.137 | 0.193 | 0.759 | 27.061 |
| screen_adapted | 0.102 | 0.159 | 0.049 | 0.016 | 0.102 | 0.086 | 0.927 | 35.276 |
| screen_adapted_full | 0.071 | 0.052 | 0.029 | 0.017 | 0.131 | 0.063 | 0.931 | 34.847 |
| screen_adapted_kd04 | 0.102 | 0.159 | 0.049 | 0.016 | 0.102 | 0.086 | 0.927 | 35.276 |
| screen_adapted_full_kd04 | 0.071 | 0.052 | 0.029 | 0.017 | 0.131 | 0.063 | 0.931 | 34.847 |
| ai_deglare | 0.070 | 0.212 | 0.033 | 0.018 | 0.108 | 0.088 | 0.899 | 36.647 |
| ai_deglare_v1 | 0.138 | 0.215 | 0.054 | 0.017 | 0.134 | 0.113 | 0.874 | 36.504 |
| oracle_ref | 0.010 | 0.122 | 0.015 | 0.015 | 0.109 | 0.055 | 0.916 |  |

## CER per artifact type, dark pages only (n=60)

| method | window | lamp | ceiling | haze | backlight | all | wF1 all | PSNR_affine all |
|---|---|---|---|---|---|---|---|---|
| none | 0.346 | 0.295 | 0.236 | 0.318 | 0.078 | 0.262 | 0.764 | 21.046 |
| clahe | 0.296 | 0.182 | 0.164 | 0.307 | 0.102 | 0.212 | 0.805 | 20.615 |
| bg_divide | 0.781 | 0.749 | 0.673 | 0.804 | 0.600 | 0.726 | 0.107 | 17.574 |
| homomorphic | 0.213 | 0.103 | 0.123 | 0.203 | 0.080 | 0.144 | 0.869 | 24.559 |
| sauvola | 0.879 | 0.922 | 0.881 | 0.924 | 0.843 | 0.894 | 0.052 | 17.576 |
| screen_adapted | 0.075 | 0.042 | 0.122 | 0.071 | 0.068 | 0.076 | 0.911 | 31.419 |
| screen_adapted_full | 0.065 | 0.045 | 0.086 | 0.067 | 0.027 | 0.060 | 0.905 | 30.192 |
| screen_adapted_kd04 | 0.060 | 0.058 | 0.070 | 0.059 | 0.045 | 0.059 | 0.927 | 33.068 |
| screen_adapted_full_kd04 | 0.074 | 0.078 | 0.066 | 0.026 | 0.106 | 0.068 | 0.900 | 30.757 |
| ai_deglare | 0.234 | 0.152 | 0.252 | 0.290 | 0.083 | 0.208 | 0.797 | 25.943 |
| ai_deglare_v1 | 0.171 | 0.138 | 0.150 | 0.327 | 0.096 | 0.181 | 0.793 | 27.616 |
| oracle_ref | 0.054 | 0.057 | 0.085 | 0.025 | 0.072 | 0.058 | 0.929 |  |

## Paired statistics, all 180 photos (best unadapted baseline = homomorphic)

| comparison (b vs a) | metric | n | mean a | mean b | mean diff b-a | Wilcoxon p | BH q | b better | tie | b worse |
|---|---|---|---|---|---|---|---|---|---|---|
| clahe vs none | cer | 180 | 0.2313 | 0.2525 | +0.0212 | 0.47 | 0.59 | 91 | 8 | 81 |
| clahe vs none | wf1 | 180 | 0.7947 | 0.7832 | -0.0115 | 0.86 | 0.9 | 91 | 6 | 83 |
| clahe vs none | psnr | 180 | 25.7830 | 21.7944 | -3.9887 | 4.2e-24 | 7.5e-23 | 33 | 0 | 147 |
| bg_divide vs none | cer | 180 | 0.2313 | 0.3700 | +0.1387 | 0.00027 | 0.00081 | 74 | 13 | 93 |
| bg_divide vs none | wf1 | 180 | 0.7947 | 0.6491 | -0.1456 | 0.021 | 0.043 | 84 | 15 | 81 |
| bg_divide vs none | psnr | 180 | 25.7830 | 6.7400 | -19.0430 | 2.7e-31 | 1.5e-29 | 0 | 0 | 180 |
| homomorphic vs none | cer | 180 | 0.2313 | 0.1374 | -0.0939 | 1.1e-10 | 6.9e-10 | 121 | 14 | 45 |
| homomorphic vs none | wf1 | 180 | 0.7947 | 0.8913 | +0.0966 | 3e-15 | 2.8e-14 | 125 | 14 | 41 |
| homomorphic vs none | psnr | 180 | 25.7830 | 16.9290 | -8.8541 | 2e-20 | 2.7e-19 | 38 | 0 | 142 |
| sauvola vs none | cer | 180 | 0.2313 | 0.4264 | +0.1951 | 1.1e-08 | 5.8e-08 | 52 | 6 | 122 |
| sauvola vs none | wf1 | 180 | 0.7947 | 0.5235 | -0.2712 | 1.9e-18 | 2.1e-17 | 32 | 4 | 144 |
| sauvola vs none | psnr | 180 | 25.7830 | 5.8067 | -19.9764 | 2.7e-31 | 1.5e-29 | 0 | 0 | 180 |
| screen_adapted vs none | cer | 180 | 0.2313 | 0.0829 | -0.1484 | 4.9e-13 | 4.2e-12 | 120 | 18 | 42 |
| screen_adapted vs none | wf1 | 180 | 0.7947 | 0.9220 | +0.1273 | 1.7e-16 | 1.6e-15 | 129 | 18 | 33 |
| screen_adapted vs none | psnr | 180 | 25.7830 | 31.3627 | +5.5796 | 1.1e-20 | 1.5e-19 | 145 | 0 | 35 |
| screen_adapted_full vs none | cer | 180 | 0.2313 | 0.0620 | -0.1693 | 3e-18 | 3.1e-17 | 132 | 12 | 36 |
| screen_adapted_full vs none | wf1 | 180 | 0.7947 | 0.9222 | +0.1275 | 1e-16 | 1.1e-15 | 136 | 7 | 37 |
| screen_adapted_full vs none | psnr | 180 | 25.7830 | 10.0940 | -15.6890 | 3e-27 | 6.4e-26 | 23 | 0 | 157 |
| screen_adapted_kd04 vs none | cer | 180 | 0.2313 | 0.0773 | -0.1540 | 1.6e-14 | 1.4e-13 | 124 | 20 | 36 |
| screen_adapted_kd04 vs none | wf1 | 180 | 0.7947 | 0.9272 | +0.1325 | 1.4e-18 | 1.6e-17 | 135 | 17 | 28 |
| screen_adapted_kd04 vs none | psnr | 180 | 25.7830 | 31.5841 | +5.8010 | 4.7e-21 | 6.6e-20 | 145 | 0 | 35 |
| screen_adapted_full_kd04 vs none | cer | 180 | 0.2313 | 0.0646 | -0.1667 | 1.1e-16 | 1.1e-15 | 129 | 15 | 36 |
| screen_adapted_full_kd04 vs none | wf1 | 180 | 0.7947 | 0.9206 | +0.1258 | 3.7e-15 | 3.4e-14 | 132 | 9 | 39 |
| screen_adapted_full_kd04 vs none | psnr | 180 | 25.7830 | 10.1942 | -15.5888 | 9.1e-27 | 1.8e-25 | 26 | 0 | 154 |
| ai_deglare vs none | cer | 180 | 0.2313 | 0.1280 | -0.1033 | 9.6e-09 | 5.1e-08 | 110 | 21 | 49 |
| ai_deglare vs none | wf1 | 180 | 0.7947 | 0.8651 | +0.0704 | 2.4e-09 | 1.4e-08 | 118 | 16 | 46 |
| ai_deglare vs none | psnr | 180 | 25.7830 | 31.6733 | +5.8902 | 9.1e-31 | 3e-29 | 176 | 0 | 4 |
| ai_deglare_v1 vs none | cer | 180 | 0.2313 | 0.1354 | -0.0959 | 6.8e-07 | 2.9e-06 | 110 | 18 | 52 |
| ai_deglare_v1 vs none | wf1 | 180 | 0.7947 | 0.8468 | +0.0521 | 9.6e-07 | 4e-06 | 113 | 17 | 50 |
| ai_deglare_v1 vs none | psnr | 180 | 25.7830 | 31.9040 | +6.1210 | 1.7e-30 | 4.4e-29 | 174 | 0 | 6 |
| oracle_ref vs none | cer | 180 | 0.2313 | 0.0559 | -0.1755 | 6.8e-19 | 8.1e-18 | 134 | 14 | 32 |
| oracle_ref vs none | wf1 | 180 | 0.7947 | 0.9203 | +0.1256 | 1.2e-19 | 1.4e-18 | 133 | 17 | 30 |
| screen_adapted vs homomorphic | cer | 180 | 0.1374 | 0.0829 | -0.0544 | 0.0039 | 0.0097 | 99 | 18 | 63 |
| screen_adapted vs homomorphic | wf1 | 180 | 0.8913 | 0.9220 | +0.0307 | 0.00062 | 0.0017 | 98 | 22 | 60 |
| screen_adapted vs homomorphic | psnr | 180 | 16.9290 | 31.3627 | +14.4337 | 3.6e-31 | 1.5e-29 | 177 | 0 | 3 |
| screen_adapted_full vs homomorphic | cer | 180 | 0.1374 | 0.0620 | -0.0753 | 1.1e-05 | 3.8e-05 | 103 | 19 | 58 |
| screen_adapted_full vs homomorphic | wf1 | 180 | 0.8913 | 0.9222 | +0.0309 | 0.0034 | 0.0086 | 98 | 17 | 65 |
| screen_adapted_full vs homomorphic | psnr | 180 | 16.9290 | 10.0940 | -6.8349 | 3e-31 | 1.5e-29 | 2 | 0 | 178 |
| screen_adapted_kd04 vs homomorphic | cer | 180 | 0.1374 | 0.0773 | -0.0601 | 0.00015 | 0.00049 | 103 | 21 | 56 |
| screen_adapted_kd04 vs homomorphic | wf1 | 180 | 0.8913 | 0.9272 | +0.0359 | 4.1e-05 | 0.00014 | 99 | 24 | 57 |
| screen_adapted_kd04 vs homomorphic | psnr | 180 | 16.9290 | 31.5841 | +14.6551 | 3.5e-31 | 1.5e-29 | 176 | 0 | 4 |
| screen_adapted_full_kd04 vs homomorphic | cer | 180 | 0.1374 | 0.0646 | -0.0728 | 6e-05 | 0.0002 | 102 | 19 | 59 |
| screen_adapted_full_kd04 vs homomorphic | wf1 | 180 | 0.8913 | 0.9206 | +0.0293 | 0.0041 | 0.01 | 98 | 17 | 65 |
| screen_adapted_full_kd04 vs homomorphic | psnr | 180 | 16.9290 | 10.1942 | -6.7348 | 3.4e-31 | 1.5e-29 | 2 | 0 | 178 |
| ai_deglare vs homomorphic | cer | 180 | 0.1374 | 0.1280 | -0.0094 | 0.51 | 0.63 | 76 | 21 | 83 |
| ai_deglare vs homomorphic | wf1 | 180 | 0.8913 | 0.8651 | -0.0262 | 0.03 | 0.058 | 70 | 19 | 91 |
| ai_deglare vs homomorphic | psnr | 180 | 16.9290 | 31.6733 | +14.7443 | 9.7e-31 | 3e-29 | 174 | 0 | 6 |
| ai_deglare_v1 vs homomorphic | cer | 180 | 0.1374 | 0.1354 | -0.0019 | 0.56 | 0.67 | 75 | 26 | 79 |
| ai_deglare_v1 vs homomorphic | wf1 | 180 | 0.8913 | 0.8468 | -0.0445 | 0.027 | 0.054 | 70 | 27 | 83 |
| ai_deglare_v1 vs homomorphic | psnr | 180 | 16.9290 | 31.9040 | +14.9750 | 7.7e-31 | 3e-29 | 176 | 0 | 4 |
| ai_deglare vs screen_adapted | cer | 180 | 0.0829 | 0.1280 | +0.0451 | 0.008 | 0.018 | 68 | 19 | 93 |
| ai_deglare vs screen_adapted | wf1 | 180 | 0.9220 | 0.8651 | -0.0569 | 0.00012 | 0.0004 | 62 | 22 | 96 |
| ai_deglare vs screen_adapted | psnr | 180 | 31.3627 | 31.6733 | +0.3106 | 0.52 | 0.64 | 85 | 0 | 95 |
| ai_deglare_v1 vs screen_adapted | cer | 180 | 0.0829 | 0.1354 | +0.0525 | 0.00015 | 0.00049 | 58 | 19 | 103 |
| ai_deglare_v1 vs screen_adapted | wf1 | 180 | 0.9220 | 0.8468 | -0.0752 | 2.3e-08 | 1.2e-07 | 54 | 20 | 106 |
| ai_deglare_v1 vs screen_adapted | psnr | 180 | 31.3627 | 31.9040 | +0.5413 | 0.31 | 0.43 | 90 | 0 | 90 |
| ai_deglare vs ai_deglare_v1 | cer | 180 | 0.1354 | 0.1280 | -0.0074 | 0.95 | 0.96 | 76 | 28 | 76 |
| ai_deglare vs ai_deglare_v1 | wf1 | 180 | 0.8468 | 0.8651 | +0.0183 | 0.089 | 0.15 | 84 | 29 | 67 |
| ai_deglare vs ai_deglare_v1 | psnr | 180 | 31.9040 | 31.6733 | -0.2307 | 0.48 | 0.6 | 95 | 0 | 85 |
| screen_adapted_full vs screen_adapted | cer | 180 | 0.0829 | 0.0620 | -0.0209 | 0.034 | 0.065 | 87 | 25 | 68 |
| screen_adapted_full vs screen_adapted | wf1 | 180 | 0.9220 | 0.9222 | +0.0002 | 0.46 | 0.58 | 74 | 26 | 80 |
| screen_adapted_full vs screen_adapted | psnr | 180 | 31.3627 | 10.0940 | -21.2686 | 2.8e-31 | 1.5e-29 | 1 | 0 | 179 |
| screen_adapted_kd04 vs screen_adapted | cer | 180 | 0.0829 | 0.0773 | -0.0056 | 0.061 | 0.11 | 30 | 136 | 14 |
| screen_adapted_kd04 vs screen_adapted | wf1 | 180 | 0.9220 | 0.9272 | +0.0052 | 0.041 | 0.077 | 28 | 137 | 15 |
| screen_adapted_kd04 vs screen_adapted | psnr | 180 | 31.3627 | 31.5841 | +0.2214 | 0.00047 | 0.0014 | 43 | 120 | 17 |
| screen_adapted_full_kd04 vs screen_adapted_full | cer | 180 | 0.0620 | 0.0646 | +0.0025 | 0.82 | 0.89 | 24 | 131 | 25 |
| screen_adapted_full_kd04 vs screen_adapted_full | wf1 | 180 | 0.9222 | 0.9206 | -0.0017 | 0.43 | 0.56 | 20 | 133 | 27 |
| screen_adapted_full_kd04 vs screen_adapted_full | psnr | 180 | 10.0940 | 10.1942 | +0.1002 | 1.6e-11 | 1.2e-10 | 60 | 120 | 0 |
| screen_adapted vs clahe | cer | 180 | 0.2525 | 0.0829 | -0.1696 | 6.1e-14 | 5.3e-13 | 128 | 14 | 38 |
| screen_adapted vs clahe | wf1 | 180 | 0.7832 | 0.9220 | +0.1388 | 6.2e-20 | 7.7e-19 | 141 | 11 | 28 |
| screen_adapted vs clahe | psnr | 180 | 21.7944 | 31.3627 | +9.5683 | 3e-31 | 1.5e-29 | 178 | 0 | 2 |
| screen_adapted vs bg_divide | cer | 180 | 0.3700 | 0.0829 | -0.2871 | 3.9e-14 | 3.4e-13 | 118 | 17 | 45 |
| screen_adapted vs bg_divide | wf1 | 180 | 0.6491 | 0.9220 | +0.2729 | 3.9e-12 | 3.1e-11 | 112 | 16 | 52 |
| screen_adapted vs bg_divide | psnr | 180 | 6.7400 | 31.3627 | +24.6226 | 2.7e-31 | 1.5e-29 | 180 | 0 | 0 |
| screen_adapted vs sauvola | cer | 180 | 0.4264 | 0.0829 | -0.3435 | 8.5e-23 | 1.5e-21 | 152 | 4 | 24 |
| screen_adapted vs sauvola | wf1 | 180 | 0.5235 | 0.9220 | +0.3985 | 1.2e-29 | 2.6e-28 | 171 | 3 | 6 |
| screen_adapted vs sauvola | psnr | 180 | 5.8067 | 31.3627 | +25.5560 | 2.7e-31 | 1.5e-29 | 180 | 0 | 0 |
| screen_adapted_full vs clahe | cer | 180 | 0.2525 | 0.0620 | -0.1905 | 1.7e-18 | 1.9e-17 | 140 | 10 | 30 |
| screen_adapted_full vs clahe | wf1 | 180 | 0.7832 | 0.9222 | +0.1390 | 2.7e-18 | 3e-17 | 136 | 12 | 32 |
| screen_adapted_full vs clahe | psnr | 180 | 21.7944 | 10.0940 | -11.7003 | 1.6e-26 | 3.1e-25 | 26 | 0 | 154 |
| screen_adapted_full vs bg_divide | cer | 180 | 0.3700 | 0.0620 | -0.3080 | 7.7e-17 | 8e-16 | 121 | 24 | 35 |
| screen_adapted_full vs bg_divide | wf1 | 180 | 0.6491 | 0.9222 | +0.2731 | 6.9e-13 | 5.7e-12 | 112 | 19 | 49 |
| screen_adapted_full vs bg_divide | psnr | 180 | 6.7400 | 10.0940 | +3.3540 | 1.3e-06 | 5.5e-06 | 107 | 0 | 73 |
| screen_adapted_full vs sauvola | cer | 180 | 0.4264 | 0.0620 | -0.3643 | 1.1e-24 | 2e-23 | 158 | 2 | 20 |
| screen_adapted_full vs sauvola | wf1 | 180 | 0.5235 | 0.9222 | +0.3987 | 4.7e-30 | 1.1e-28 | 175 | 2 | 3 |
| screen_adapted_full vs sauvola | psnr | 180 | 5.8067 | 10.0940 | +4.2874 | 2.7e-31 | 1.5e-29 | 180 | 0 | 0 |

## Paired statistics per ground-truth page polarity

| comparison (b vs a) | pages | n | CER a -> b | CER p | CER q | b/t/w (CER) | wF1 a -> b | wF1 p | wF1 q | b/t/w (wF1) |
|---|---|---|---|---|---|---|---|---|---|---|
| bg_divide vs none | light, no sheet | 89 | 0.141 -> 0.021 | 1e-08 | 5.4e-08 | 62/13/14 | 0.844 -> 0.949 | 3e-08 | 1.5e-07 | 60/15/14 |
| bg_divide vs none | light incl. sheet | 120 | 0.216 -> 0.192 | 0.023 | 0.046 | 70/13/37 | 0.810 -> 0.920 | 3.6e-10 | 2.1e-09 | 83/15/22 |
| bg_divide vs none | dark | 60 | 0.262 -> 0.726 | 3.6e-11 | 2.4e-10 | 4/0/56 | 0.764 -> 0.107 | 1.8e-11 | 1.2e-10 | 1/0/59 |
| homomorphic vs none | light, no sheet | 89 | 0.141 -> 0.041 | 2.7e-09 | 1.5e-08 | 61/11/17 | 0.844 -> 0.928 | 4.9e-08 | 2.4e-07 | 58/10/21 |
| homomorphic vs none | light incl. sheet | 120 | 0.216 -> 0.134 | 1.8e-06 | 7.4e-06 | 77/12/31 | 0.810 -> 0.902 | 2e-10 | 1.2e-09 | 82/11/27 |
| homomorphic vs none | dark | 60 | 0.262 -> 0.144 | 3.3e-06 | 1.3e-05 | 44/2/14 | 0.764 -> 0.869 | 7.3e-07 | 3.1e-06 | 43/3/14 |
| screen_adapted vs none | light, no sheet | 89 | 0.141 -> 0.023 | 7.4e-07 | 3.1e-06 | 55/13/21 | 0.844 -> 0.947 | 1e-06 | 4.2e-06 | 58/13/18 |
| screen_adapted vs none | light incl. sheet | 120 | 0.216 -> 0.086 | 1.3e-07 | 6.2e-07 | 77/14/29 | 0.810 -> 0.927 | 6.3e-11 | 4.1e-10 | 86/13/21 |
| screen_adapted vs none | dark | 60 | 0.262 -> 0.076 | 4.3e-07 | 1.9e-06 | 43/4/13 | 0.764 -> 0.911 | 2.8e-07 | 1.3e-06 | 43/5/12 |
| screen_adapted_full vs none | light, no sheet | 89 | 0.141 -> 0.017 | 2.7e-08 | 1.4e-07 | 60/9/20 | 0.844 -> 0.951 | 5.8e-08 | 2.7e-07 | 64/6/19 |
| screen_adapted_full vs none | light incl. sheet | 120 | 0.216 -> 0.063 | 2.1e-10 | 1.3e-09 | 83/10/27 | 0.810 -> 0.931 | 1.6e-11 | 1.2e-10 | 90/6/24 |
| screen_adapted_full vs none | dark | 60 | 0.262 -> 0.060 | 5.9e-09 | 3.2e-08 | 49/2/9 | 0.764 -> 0.905 | 4.8e-07 | 2.1e-06 | 46/1/13 |
| ai_deglare vs none | light, no sheet | 89 | 0.141 -> 0.018 | 1.8e-07 | 8.3e-07 | 52/15/22 | 0.844 -> 0.947 | 6e-07 | 2.6e-06 | 56/13/20 |
| ai_deglare vs none | light incl. sheet | 120 | 0.216 -> 0.088 | 4.2e-07 | 1.9e-06 | 71/17/32 | 0.810 -> 0.899 | 4.4e-08 | 2.2e-07 | 79/13/28 |
| ai_deglare vs none | dark | 60 | 0.262 -> 0.208 | 0.0046 | 0.011 | 39/4/17 | 0.764 -> 0.797 | 0.007 | 0.016 | 39/3/18 |
| ai_deglare_v1 vs none | light, no sheet | 89 | 0.141 -> 0.033 | 2.2e-05 | 7.5e-05 | 52/15/22 | 0.844 -> 0.942 | 6.9e-07 | 3e-06 | 55/14/20 |
| ai_deglare_v1 vs none | light incl. sheet | 120 | 0.216 -> 0.113 | 4.1e-05 | 0.00014 | 72/15/33 | 0.810 -> 0.874 | 3.4e-06 | 1.3e-05 | 75/14/31 |
| ai_deglare_v1 vs none | dark | 60 | 0.262 -> 0.181 | 0.0019 | 0.005 | 38/3/19 | 0.764 -> 0.793 | 0.027 | 0.053 | 38/3/19 |
| screen_adapted vs bg_divide | light, no sheet | 89 | 0.021 -> 0.023 | 0.8 | 0.88 | 38/17/34 | 0.949 -> 0.947 | 0.78 | 0.86 | 33/16/40 |
| screen_adapted vs bg_divide | light incl. sheet | 120 | 0.192 -> 0.086 | 0.037 | 0.071 | 58/17/45 | 0.920 -> 0.927 | 0.52 | 0.63 | 52/16/52 |
| screen_adapted vs bg_divide | dark | 60 | 0.726 -> 0.076 | 1.6e-11 | 1.2e-10 | 60/0/0 | 0.107 -> 0.911 | 1.6e-11 | 1.2e-10 | 60/0/0 |
| screen_adapted_full vs bg_divide | light, no sheet | 89 | 0.021 -> 0.017 | 0.11 | 0.18 | 37/24/28 | 0.949 -> 0.951 | 0.65 | 0.76 | 34/19/36 |
| screen_adapted_full vs bg_divide | light incl. sheet | 120 | 0.192 -> 0.063 | 0.00016 | 0.00052 | 61/24/35 | 0.920 -> 0.931 | 0.26 | 0.37 | 52/19/49 |
| screen_adapted_full vs bg_divide | dark | 60 | 0.726 -> 0.060 | 1.6e-11 | 1.2e-10 | 60/0/0 | 0.107 -> 0.905 | 1.6e-11 | 1.2e-10 | 60/0/0 |
| screen_adapted vs homomorphic | light, no sheet | 89 | 0.041 -> 0.023 | 0.44 | 0.57 | 44/14/31 | 0.928 -> 0.947 | 0.29 | 0.41 | 40/17/32 |
| screen_adapted vs homomorphic | light incl. sheet | 120 | 0.134 -> 0.086 | 0.23 | 0.34 | 62/15/43 | 0.902 -> 0.927 | 0.064 | 0.11 | 59/17/44 |
| screen_adapted vs homomorphic | dark | 60 | 0.144 -> 0.076 | 0.0023 | 0.0061 | 37/3/20 | 0.869 -> 0.911 | 0.0034 | 0.0085 | 39/5/16 |
| screen_adapted_full vs homomorphic | light, no sheet | 89 | 0.041 -> 0.017 | 0.16 | 0.25 | 43/14/32 | 0.928 -> 0.951 | 0.078 | 0.13 | 43/15/31 |
| screen_adapted_full vs homomorphic | light incl. sheet | 120 | 0.134 -> 0.063 | 0.019 | 0.04 | 62/15/43 | 0.902 -> 0.931 | 0.02 | 0.042 | 62/15/43 |
| screen_adapted_full vs homomorphic | dark | 60 | 0.144 -> 0.060 | 4.2e-05 | 0.00014 | 41/4/15 | 0.869 -> 0.905 | 0.078 | 0.13 | 36/2/22 |
| screen_adapted vs ai_deglare | light, no sheet | 89 | 0.018 -> 0.023 | 0.79 | 0.87 | 40/16/33 | 0.947 -> 0.947 | 0.44 | 0.56 | 40/16/33 |
| screen_adapted vs ai_deglare | light incl. sheet | 120 | 0.088 -> 0.086 | 0.71 | 0.8 | 53/17/50 | 0.899 -> 0.927 | 0.12 | 0.19 | 56/18/46 |
| screen_adapted vs ai_deglare | dark | 60 | 0.208 -> 0.076 | 1e-05 | 3.7e-05 | 40/2/18 | 0.797 -> 0.911 | 7.4e-05 | 0.00025 | 40/4/16 |
| screen_adapted vs ai_deglare_v1 | light, no sheet | 89 | 0.033 -> 0.023 | 0.26 | 0.37 | 43/17/29 | 0.942 -> 0.947 | 0.17 | 0.25 | 41/15/33 |
| screen_adapted vs ai_deglare_v1 | light incl. sheet | 120 | 0.113 -> 0.086 | 0.057 | 0.1 | 63/17/40 | 0.874 -> 0.927 | 0.0025 | 0.0065 | 63/16/41 |
| screen_adapted vs ai_deglare_v1 | dark | 60 | 0.181 -> 0.076 | 0.00026 | 0.0008 | 40/2/18 | 0.793 -> 0.911 | 2.2e-06 | 8.7e-06 | 43/4/13 |
| screen_adapted_full vs screen_adapted | light, no sheet | 89 | 0.023 -> 0.017 | 0.42 | 0.54 | 38/17/34 | 0.947 -> 0.951 | 0.48 | 0.6 | 38/17/34 |
| screen_adapted_full vs screen_adapted | light incl. sheet | 120 | 0.086 -> 0.063 | 0.036 | 0.071 | 59/18/43 | 0.927 -> 0.931 | 0.62 | 0.73 | 53/18/49 |
| screen_adapted_full vs screen_adapted | dark | 60 | 0.076 -> 0.060 | 0.41 | 0.53 | 28/7/25 | 0.911 -> 0.905 | 0.073 | 0.13 | 21/8/31 |
| ai_deglare vs ai_deglare_v1 | light, no sheet | 89 | 0.033 -> 0.018 | 0.084 | 0.14 | 38/21/30 | 0.942 -> 0.947 | 0.69 | 0.78 | 34/22/33 |
| ai_deglare vs ai_deglare_v1 | light incl. sheet | 120 | 0.113 -> 0.088 | 0.0042 | 0.01 | 58/22/40 | 0.874 -> 0.899 | 0.005 | 0.012 | 57/25/38 |
| ai_deglare vs ai_deglare_v1 | dark | 60 | 0.181 -> 0.208 | 0.012 | 0.025 | 18/6/36 | 0.793 -> 0.797 | 0.68 | 0.77 | 27/4/29 |
| ai_deglare vs bg_divide | light, no sheet | 89 | 0.021 -> 0.018 | 0.46 | 0.58 | 30/26/33 | 0.949 -> 0.947 | 0.29 | 0.41 | 28/27/34 |
| ai_deglare vs bg_divide | light incl. sheet | 120 | 0.192 -> 0.088 | 0.0012 | 0.0034 | 54/26/40 | 0.920 -> 0.899 | 0.091 | 0.15 | 40/27/53 |
| ai_deglare vs bg_divide | dark | 60 | 0.726 -> 0.208 | 1.6e-09 | 9.3e-09 | 55/0/5 | 0.107 -> 0.797 | 8e-11 | 5.1e-10 | 55/0/5 |

## Post-hoc kd04 variants per dark theme (light pages are unchanged by construction)

| comparison | theme | n | CER a -> b | CER p | CER q | wF1 a -> b | wF1 p | wF1 q | b/t/w (wF1) |
|---|---|---|---|---|---|---|---|---|---|
| screen_adapted_kd04 vs screen_adapted | code_dark | 26 | 0.070 -> 0.034 | 0.0016 | 0.0043 | 0.871 -> 0.904 | 0.001 | 0.0028 | 20/1/5 |
| screen_adapted_kd04 vs screen_adapted | terminal | 17 | 0.151 -> 0.145 | 0.89 | 0.93 | 0.914 -> 0.919 | 0.41 | 0.54 | 5/4/8 |
| screen_adapted_kd04 vs screen_adapted | slide_dark | 17 | 0.012 -> 0.012 | 0.94 | 0.96 | 0.969 -> 0.970 | 0.81 | 0.88 | 3/12/2 |
| screen_adapted_full_kd04 vs screen_adapted_full | code_dark | 26 | 0.037 -> 0.040 | 0.38 | 0.5 | 0.871 -> 0.889 | 0.25 | 0.37 | 13/2/11 |
| screen_adapted_full_kd04 vs screen_adapted_full | terminal | 17 | 0.143 -> 0.162 | 0.78 | 0.86 | 0.893 -> 0.850 | 0.022 | 0.044 | 4/2/11 |
| screen_adapted_full_kd04 vs screen_adapted_full | slide_dark | 17 | 0.012 -> 0.015 | 0.64 | 0.74 | 0.969 -> 0.966 | 0.84 | 0.89 | 3/9/5 |

## Exposure-invariant fidelity: PSNR after a per-image least-squares gain/offset fit to the reference (gray; `run_glare.py fidelity`; plain PSNR reproduced to within 0.0e+00 dB)

| method | PSNR (plain) | PSNR_affine | affine window | affine lamp | affine ceiling | affine haze | affine backlight | affine light | affine dark |
|---|---|---|---|---|---|---|---|---|---|
| none | 25.78 | 28.08 | 28.16 | 25.81 | 27.52 | 30.25 | 28.64 | 31.59 | 21.05 |
| clahe | 21.79 | 26.26 | 25.95 | 25.37 | 25.86 | 27.39 | 26.73 | 29.08 | 20.61 |
| bg_divide | 6.74 | 25.47 | 25.36 | 24.25 | 25.65 | 27.87 | 24.21 | 29.42 | 17.57 |
| homomorphic | 16.93 | 28.07 | 27.65 | 27.05 | 27.79 | 29.56 | 28.32 | 29.83 | 24.56 |
| sauvola | 5.81 | 23.90 | 23.83 | 23.15 | 24.15 | 25.54 | 22.83 | 27.06 | 17.58 |
| screen_adapted | 31.36 | 33.99 | 33.96 | 34.19 | 32.62 | 35.90 | 33.28 | 35.28 | 31.42 |
| screen_adapted_full | 10.09 | 33.30 | 33.26 | 33.14 | 32.44 | 35.15 | 32.48 | 34.85 | 30.19 |
| screen_adapted_kd04 | 31.58 | 34.54 | 34.00 | 34.79 | 33.78 | 36.31 | 33.82 | 35.28 | 33.07 |
| screen_adapted_full_kd04 | 10.19 | 33.48 | 33.16 | 33.38 | 32.96 | 35.22 | 32.71 | 34.85 | 30.76 |
| ai_deglare | 31.67 | 33.08 | 33.32 | 31.91 | 32.21 | 32.55 | 35.41 | 36.65 | 25.94 |
| ai_deglare_v1 | 31.90 | 33.54 | 33.58 | 32.11 | 33.23 | 32.93 | 35.86 | 36.50 | 27.62 |

| comparison (b vs a) | n | affine PSNR a -> b | p | q | b/t/w |
|---|---|---|---|---|---|
| clahe vs none | 180 | 28.08 -> 26.26 | 9.2e-15 | 8.4e-14 | 59/0/121 |
| bg_divide vs none | 180 | 28.08 -> 25.47 | 2e-08 | 1e-07 | 52/0/128 |
| homomorphic vs none | 180 | 28.08 -> 28.07 | 0.24 | 0.35 | 107/0/73 |
| sauvola vs none | 180 | 28.08 -> 23.90 | 3.1e-21 | 4.4e-20 | 26/0/154 |
| screen_adapted vs none | 180 | 28.08 -> 33.99 | 1.1e-21 | 1.7e-20 | 145/0/35 |
| screen_adapted_full vs none | 180 | 28.08 -> 33.30 | 7.3e-22 | 1.1e-20 | 150/0/30 |
| screen_adapted_kd04 vs none | 180 | 28.08 -> 34.54 | 2.1e-22 | 3.5e-21 | 147/0/33 |
| screen_adapted_full_kd04 vs none | 180 | 28.08 -> 33.48 | 2.7e-22 | 4.3e-21 | 151/0/29 |
| ai_deglare vs none | 180 | 28.08 -> 33.08 | 1.4e-30 | 4.2e-29 | 176/0/4 |
| ai_deglare_v1 vs none | 180 | 28.08 -> 33.54 | 8.5e-31 | 3e-29 | 177/0/3 |
| ai_deglare vs screen_adapted | 180 | 33.99 -> 33.08 | 0.096 | 0.16 | 68/0/112 |
| screen_adapted vs bg_divide | 180 | 25.47 -> 33.99 | 1.7e-30 | 4.4e-29 | 173/0/7 |
| screen_adapted vs homomorphic | 180 | 28.07 -> 33.99 | 7.8e-30 | 1.8e-28 | 168/0/12 |
| ai_deglare vs ai_deglare_v1 | 180 | 33.54 -> 33.08 | 0.00025 | 0.00075 | 78/0/102 |
| screen_adapted vs bg_divide [light pages] | 120 | 29.42 -> 35.28 | 2.8e-20 | 3.6e-19 | 113/0/7 |
| bg_divide vs none [light pages] | 120 | 31.59 -> 29.42 | 0.00056 | 0.0016 | 51/0/69 |
| screen_adapted vs none [light pages] | 120 | 31.59 -> 35.28 | 5.1e-10 | 2.9e-09 | 87/0/33 |
| screen_adapted vs bg_divide [dark pages] | 60 | 17.57 -> 31.42 | 1.6e-11 | 1.2e-10 | 60/0/0 |
| bg_divide vs none [dark pages] | 60 | 21.05 -> 17.57 | 1.7e-11 | 1.2e-10 | 1/0/59 |
| screen_adapted vs none [dark pages] | 60 | 21.05 -> 31.42 | 2.2e-11 | 1.5e-10 | 58/0/2 |

## Ablations of screen_adapted (60-photo stratified test subset, 4 per type x strength; light non-sheet n=33, dark n=20)

| method | CER | CER no sheet | CER light no sheet | CER dark | wF1 | PSNR | PSNR light | PSNR dark | PSNR_affine | SSIM | pool_time_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 0.207 | 0.177 | 0.117 | 0.277 | 0.808 | 24.963 | 29.695 | 15.497 | 27.504 | 0.871 | 0.606 |
| screen_adapted | 0.071 | 0.049 | 0.019 | 0.098 | 0.922 | 30.869 | 33.758 | 25.091 | 33.397 | 0.958 | 3.854 |
| ai_deglare | 0.120 | 0.106 | 0.015 | 0.257 | 0.863 | 31.536 | 35.359 | 23.889 | 32.883 | 0.900 | 0.630 |
| screen_adapted_full | 0.054 | 0.042 | 0.013 | 0.091 | 0.920 | 9.752 | 8.077 | 13.102 | 32.746 | 0.543 | 1.304 |
| screen_additive_only | 0.071 | 0.052 | 0.021 | 0.104 | 0.916 | 30.583 | 33.334 | 25.080 | 33.618 | 0.959 | 1.613 |
| screen_mult_only | 0.140 | 0.132 | 0.020 | 0.316 | 0.856 | 28.698 | 36.163 | 13.767 | 32.527 | 0.893 | 1.501 |
| screen_srgb | 0.061 | 0.049 | 0.010 | 0.114 | 0.917 | 30.799 | 34.188 | 24.019 | 32.964 | 0.960 | 1.002 |
| screen_fixed_scale | 0.055 | 0.045 | 0.017 | 0.091 | 0.931 | 30.648 | 33.662 | 24.619 | 33.365 | 0.961 | 1.742 |
| screen_no_clip | 0.071 | 0.049 | 0.019 | 0.099 | 0.923 | 30.889 | 33.783 | 25.099 | 33.425 | 0.958 | 3.038 |
| screen_no_denoise | 0.120 | 0.089 | 0.015 | 0.212 | 0.892 | 29.836 | 32.794 | 23.918 | 31.844 | 0.835 | 1.919 |
| screen_no_slope | 0.129 | 0.043 | 0.010 | 0.098 | 0.911 | 28.115 | 29.627 | 25.091 | 30.262 | 0.959 | 1.726 |
| screen_small_kernel | 0.047 | 0.048 | 0.018 | 0.098 | 0.923 | 30.955 | 33.887 | 25.091 | 33.491 | 0.961 | 1.912 |
| screen_local_polarity | 0.059 | 0.049 | 0.019 | 0.098 | 0.922 | 30.908 | 33.817 | 25.091 | 33.443 | 0.959 | 2.359 |

| ablation vs screen_adapted | n | CER diff | p (CER) | q | better/tie/worse (CER) | wF1 diff | p (wF1) | q | better/tie/worse (wF1) | PSNR diff | p (PSNR) | q | PSNR_affine diff | p | q |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| screen_adapted_full | 60 | -0.0168 | 0.19 | 0.29 | 30/6/24 | -0.0024 | 0.53 | 0.65 | 25/7/28 | -21.12 | 1.7e-11 | 1.2e-10 | -0.65 | 0.06 | 0.11 |
| screen_additive_only | 60 | +0.0001 | 0.32 | 0.43 | 19/17/24 | -0.0065 | 0.37 | 0.5 | 23/14/23 | -0.29 | 0.95 | 0.97 | +0.22 | 0.3 | 0.41 |
| screen_mult_only | 60 | +0.0693 | 0.0078 | 0.018 | 17/8/35 | -0.0665 | 0.025 | 0.05 | 21/11/28 | -2.17 | 0.21 | 0.31 | -0.87 | 0.72 | 0.81 |
| screen_srgb | 60 | -0.0097 | 0.55 | 0.67 | 19/13/28 | -0.0052 | 0.54 | 0.65 | 23/14/23 | -0.07 | 0.64 | 0.75 | -0.43 | 0.12 | 0.19 |
| screen_fixed_scale | 60 | -0.0159 | 0.29 | 0.41 | 23/19/18 | +0.0090 | 0.34 | 0.46 | 24/19/17 | -0.22 | 0.66 | 0.76 | -0.03 | 0.31 | 0.43 |
| screen_no_clip | 60 | +0.0002 | 0.047 | 0.087 | 1/53/6 | +0.0001 | 0.81 | 0.88 | 2/55/3 | +0.02 | 0.012 | 0.026 | +0.03 | 0.0039 | 0.0097 |
| screen_no_denoise | 60 | +0.0490 | 0.42 | 0.54 | 23/11/26 | -0.0302 | 0.87 | 0.91 | 24/12/24 | -1.03 | 6.6e-06 | 2.4e-05 | -1.55 | 3e-11 | 2e-10 |
| screen_no_slope | 60 | +0.0581 | 1 | 1 | 18/29/13 | -0.0119 | 0.57 | 0.68 | 19/30/11 | -2.75 | 3.8e-06 | 1.4e-05 | -3.14 | 4.8e-07 | 2.1e-06 |
| screen_small_kernel | 60 | -0.0240 | 0.013 | 0.027 | 19/32/9 | +0.0008 | 0.16 | 0.25 | 15/33/12 | +0.09 | 0.01 | 0.023 | +0.09 | 0.019 | 0.039 |
| screen_local_polarity | 60 | -0.0112 | 0.91 | 0.94 | 4/51/5 | -0.0004 | 0.73 | 0.81 | 4/51/5 | +0.04 | 0.0098 | 0.022 | +0.05 | 0.002 | 0.0052 |

### Ablations per page polarity and per artifact type (12 photos per type)

| ablation vs screen_adapted | subset | n | CER diff | p | q | PSNR diff | p | q | b/t/w (PSNR) | PSNR_affine diff | p | q | b/t/w (affine) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| screen_adapted_full | light, no sheet | 33 | -0.0064 | 0.67 | 0.77 | -26.19 | 2.3e-10 | 1.4e-09 | 0/0/33 | -0.64 | 0.0078 | 0.018 | 12/0/21 |
| screen_adapted_full | light incl. sheet | 40 | -0.0216 | 0.77 | 0.85 | -25.68 | 1.8e-12 | 1.5e-11 | 0/0/40 | -0.47 | 0.053 | 0.096 | 17/0/23 |
| screen_adapted_full | dark | 20 | -0.0071 | 0.15 | 0.24 | -11.99 | 3.8e-06 | 1.4e-05 | 1/0/19 | -1.00 | 0.73 | 0.81 | 11/0/9 |
| screen_adapted_full | window | 12 | +0.0578 | 0.37 | 0.49 | -20.53 | 0.00049 | 0.0014 | 0/0/12 | -1.09 | 0.34 | 0.46 | 5/0/7 |
| screen_adapted_full | lamp | 12 | -0.1270 | 0.32 | 0.44 | -21.11 | 0.00098 | 0.0027 | 1/0/11 | -0.80 | 0.85 | 0.89 | 6/0/6 |
| screen_adapted_full | ceiling | 12 | -0.0116 | 0.43 | 0.56 | -20.56 | 0.00049 | 0.0014 | 0/0/12 | -0.25 | 0.85 | 0.89 | 6/0/6 |
| screen_adapted_full | haze | 12 | -0.0073 | 0.46 | 0.59 | -21.39 | 0.00049 | 0.0014 | 0/0/12 | -0.55 | 0.13 | 0.2 | 5/0/7 |
| screen_adapted_full | backlight | 12 | +0.0041 | 0.52 | 0.63 | -22.00 | 0.00049 | 0.0014 | 0/0/12 | -0.56 | 0.62 | 0.73 | 6/0/6 |
| screen_additive_only | light, no sheet | 33 | +0.0019 | 0.29 | 0.41 | -0.91 | 0.29 | 0.41 | 13/0/20 | -0.39 | 0.27 | 0.39 | 14/0/19 |
| screen_additive_only | light incl. sheet | 40 | -0.0027 | 0.29 | 0.41 | -0.42 | 0.94 | 0.96 | 19/0/21 | +0.26 | 0.64 | 0.74 | 21/0/19 |
| screen_additive_only | dark | 20 | +0.0059 | 0.64 | 0.74 | -0.01 | 0.52 | 0.64 | 11/0/9 | +0.14 | 0.11 | 0.17 | 12/0/8 |
| screen_additive_only | window | 12 | +0.0705 | 0.57 | 0.68 | +0.39 | 0.23 | 0.34 | 8/0/4 | +0.59 | 0.11 | 0.18 | 8/0/4 |
| screen_additive_only | lamp | 12 | -0.0846 | 0.15 | 0.23 | +1.19 | 0.077 | 0.13 | 9/0/3 | +1.40 | 0.052 | 0.095 | 9/0/3 |
| screen_additive_only | ceiling | 12 | +0.0080 | 0.039 | 0.074 | -0.11 | 0.18 | 0.27 | 3/0/9 | -0.13 | 0.47 | 0.59 | 5/0/7 |
| screen_additive_only | haze | 12 | +0.0032 | 0.25 | 0.36 | +0.41 | 0.064 | 0.11 | 9/0/3 | +0.71 | 0.052 | 0.095 | 9/0/3 |
| screen_additive_only | backlight | 12 | +0.0035 | 0.7 | 0.78 | -3.31 | 0.0068 | 0.016 | 1/0/11 | -1.46 | 0.034 | 0.067 | 2/0/10 |
| screen_mult_only | light, no sheet | 33 | +0.0014 | 0.28 | 0.39 | +2.06 | 0.0026 | 0.0066 | 23/0/10 | +2.55 | 0.0024 | 0.0062 | 23/0/10 |
| screen_mult_only | light incl. sheet | 40 | -0.0050 | 0.51 | 0.63 | +2.40 | 0.00022 | 0.00068 | 29/0/11 | +3.17 | 0.00015 | 0.00048 | 29/0/11 |
| screen_mult_only | dark | 20 | +0.2179 | 0.0014 | 0.0039 | -11.32 | 1.9e-06 | 7.5e-06 | 0/0/20 | -8.95 | 3.8e-06 | 1.4e-05 | 1/0/19 |
| screen_mult_only | window | 12 | +0.0526 | 0.76 | 0.84 | -6.35 | 0.012 | 0.026 | 1/0/11 | -5.36 | 0.027 | 0.053 | 2/0/10 |
| screen_mult_only | lamp | 12 | +0.0390 | 0.62 | 0.73 | -0.66 | 0.85 | 0.89 | 7/0/5 | +0.26 | 0.52 | 0.63 | 8/0/4 |
| screen_mult_only | ceiling | 12 | +0.0294 | 0.24 | 0.35 | -2.01 | 0.68 | 0.77 | 7/0/5 | -1.06 | 0.62 | 0.73 | 6/0/6 |
| screen_mult_only | haze | 12 | +0.2162 | 0.02 | 0.041 | -4.75 | 0.064 | 0.11 | 4/0/8 | -2.76 | 0.13 | 0.2 | 3/0/9 |
| screen_mult_only | backlight | 12 | +0.0092 | 0.28 | 0.4 | +2.91 | 0.052 | 0.095 | 10/0/2 | +4.56 | 0.0068 | 0.016 | 11/0/1 |
| screen_srgb | light, no sheet | 33 | -0.0091 | 0.2 | 0.3 | +0.47 | 0.75 | 0.83 | 15/0/18 | +0.17 | 0.83 | 0.89 | 16/0/17 |
| screen_srgb | light incl. sheet | 40 | -0.0228 | 0.28 | 0.4 | +0.43 | 0.64 | 0.74 | 20/0/20 | +0.17 | 0.69 | 0.78 | 21/0/19 |
| screen_srgb | dark | 20 | +0.0164 | 0.066 | 0.12 | -1.07 | 0.083 | 0.14 | 9/0/11 | -1.63 | 1.9e-06 | 7.5e-06 | 0/0/20 |
| screen_srgb | window | 12 | +0.0051 | 0.46 | 0.58 | -1.08 | 0.23 | 0.34 | 4/0/8 | -1.61 | 0.0093 | 0.021 | 1/0/11 |
| screen_srgb | lamp | 12 | -0.0550 | 0.92 | 0.95 | -0.16 | 1 | 1 | 7/0/5 | -0.24 | 0.97 | 0.98 | 6/0/6 |
| screen_srgb | ceiling | 12 | -0.0171 | 0.32 | 0.44 | +0.84 | 0.34 | 0.46 | 6/0/6 | +0.40 | 0.38 | 0.5 | 6/0/6 |
| screen_srgb | haze | 12 | +0.0198 | 0.36 | 0.48 | -0.13 | 0.97 | 0.98 | 6/0/6 | -0.63 | 0.052 | 0.095 | 2/0/10 |
| screen_srgb | backlight | 12 | -0.0014 | 0.32 | 0.44 | +0.17 | 0.91 | 0.94 | 6/0/6 | -0.08 | 0.85 | 0.89 | 6/0/6 |
| screen_fixed_scale | light, no sheet | 33 | -0.0020 | 0.41 | 0.53 | -0.04 | 0.48 | 0.6 | 19/0/14 | -0.08 | 0.077 | 0.13 | 13/0/20 |
| screen_fixed_scale | light incl. sheet | 40 | -0.0203 | 0.26 | 0.38 | -0.10 | 0.92 | 0.95 | 20/2/18 | -0.15 | 0.0096 | 0.022 | 13/2/25 |
| screen_fixed_scale | dark | 20 | -0.0072 | 0.78 | 0.86 | -0.47 | 0.68 | 0.77 | 10/1/9 | +0.20 | 0.37 | 0.5 | 11/1/8 |
| screen_fixed_scale | window | 12 | -0.0053 | 0.82 | 0.89 | -0.72 | 0.73 | 0.81 | 8/0/4 | -0.14 | 0.85 | 0.89 | 5/0/7 |
| screen_fixed_scale | lamp | 12 | -0.0623 | 0.69 | 0.78 | -0.85 | 0.12 | 0.2 | 3/1/8 | -0.97 | 0.12 | 0.2 | 4/1/7 |
| screen_fixed_scale | ceiling | 12 | -0.0023 | 0.73 | 0.81 | +0.08 | 0.85 | 0.89 | 5/0/7 | +0.19 | 0.34 | 0.46 | 4/0/8 |
| screen_fixed_scale | haze | 12 | -0.0125 | 0.31 | 0.43 | +0.15 | 0.41 | 0.54 | 5/1/6 | +0.43 | 0.83 | 0.89 | 6/1/5 |
| screen_fixed_scale | backlight | 12 | +0.0027 | 0.85 | 0.89 | +0.24 | 0.12 | 0.2 | 9/1/2 | +0.33 | 0.9 | 0.93 | 5/1/6 |
| screen_no_clip | light, no sheet | 33 | +0.0001 | n/a | n/a | +0.03 | n/a | n/a | 1/32/0 | +0.02 | n/a | n/a | 1/32/0 |
| screen_no_clip | light incl. sheet | 40 | +0.0001 | n/a | n/a | +0.03 | n/a | n/a | 1/39/0 | +0.02 | n/a | n/a | 1/39/0 |
| screen_no_clip | dark | 20 | +0.0006 | 0.094 | 0.16 | +0.01 | 0.023 | 0.047 | 7/12/1 | +0.05 | 0.0078 | 0.018 | 8/12/0 |
| screen_no_clip | window | 12 | +0.0004 | n/a | n/a | +0.00 | n/a | n/a | 2/9/1 | +0.02 | n/a | n/a | 3/9/0 |
| screen_no_clip | lamp | 12 | +0.0002 | n/a | n/a | +0.08 | n/a | n/a | 2/10/0 | +0.06 | n/a | n/a | 2/10/0 |
| screen_no_clip | ceiling | 12 | -0.0001 | n/a | n/a | +0.00 | n/a | n/a | 1/11/0 | +0.00 | n/a | n/a | 1/11/0 |
| screen_no_clip | haze | 12 | +0.0006 | n/a | n/a | +0.01 | n/a | n/a | 2/10/0 | +0.06 | n/a | n/a | 2/10/0 |
| screen_no_clip | backlight | 12 | +0.0001 | n/a | n/a | +0.00 | n/a | n/a | 1/11/0 | +0.00 | n/a | n/a | 1/11/0 |
| screen_no_denoise | light, no sheet | 33 | -0.0037 | 0.97 | 0.98 | -1.13 | 4.8e-08 | 2.3e-07 | 2/0/31 | -1.41 | 4.4e-09 | 2.4e-08 | 1/0/32 |
| screen_no_denoise | light incl. sheet | 40 | +0.0167 | 0.66 | 0.76 | -0.96 | 1.4e-09 | 8e-09 | 2/0/38 | -1.19 | 1.3e-10 | 7.9e-10 | 1/0/39 |
| screen_no_denoise | dark | 20 | +0.1137 | 0.23 | 0.34 | -1.17 | 0.14 | 0.22 | 8/0/12 | -2.28 | 1.9e-06 | 7.5e-06 | 0/0/20 |
| screen_no_denoise | window | 12 | +0.0956 | 0.83 | 0.89 | -1.75 | 0.077 | 0.13 | 3/0/9 | -2.09 | 0.00049 | 0.0014 | 0/0/12 |
| screen_no_denoise | lamp | 12 | +0.0056 | 0.2 | 0.3 | -1.14 | 0.012 | 0.026 | 1/0/11 | -1.35 | 0.00049 | 0.0014 | 0/0/12 |
| screen_no_denoise | ceiling | 12 | +0.0091 | 1 | 1 | -0.83 | 0.0068 | 0.016 | 2/0/10 | -0.80 | 0.0024 | 0.0063 | 1/0/11 |
| screen_no_denoise | haze | 12 | +0.1371 | 0.039 | 0.074 | -0.76 | 0.13 | 0.2 | 3/0/9 | -2.53 | 0.00049 | 0.0014 | 0/0/12 |
| screen_no_denoise | backlight | 12 | -0.0022 | 0.12 | 0.2 | -0.69 | 0.016 | 0.034 | 1/0/11 | -1.00 | 0.00049 | 0.0014 | 0/0/12 |
| screen_no_slope | light, no sheet | 33 | -0.0093 | 0.19 | 0.28 | -3.31 | 0.00024 | 0.00075 | 6/0/27 | -3.88 | 4.2e-05 | 0.00014 | 7/0/26 |
| screen_no_slope | light incl. sheet | 40 | +0.0872 | 1 | 1 | -4.13 | 3.8e-06 | 1.4e-05 | 6/0/34 | -4.70 | 4.8e-07 | 2.1e-06 | 7/0/33 |
| screen_no_slope | dark | 20 | +0.0000 | n/a | n/a | +0.00 | n/a | n/a | 0/20/0 | +0.00 | n/a | n/a | 0/20/0 |
| screen_no_slope | window | 12 | +0.1281 | n/a | n/a | -2.09 | 0.062 | 0.11 | 1/6/5 | -2.29 | 0.062 | 0.11 | 1/6/5 |
| screen_no_slope | lamp | 12 | +0.0593 | 0.69 | 0.78 | -4.10 | 0.098 | 0.16 | 1/3/8 | -4.43 | 0.039 | 0.074 | 1/3/8 |
| screen_no_slope | ceiling | 12 | -0.0236 | 0.58 | 0.69 | -1.39 | 0.46 | 0.58 | 3/4/5 | -1.99 | 0.2 | 0.29 | 3/4/5 |
| screen_no_slope | haze | 12 | +0.0650 | n/a | n/a | -1.78 | 0.047 | 0.087 | 1/5/6 | -2.06 | 0.078 | 0.13 | 2/5/5 |
| screen_no_slope | backlight | 12 | +0.0618 | 0.56 | 0.67 | -4.40 | 0.002 | 0.0052 | 0/2/10 | -4.90 | 0.002 | 0.0052 | 0/2/10 |
| screen_small_kernel | light, no sheet | 33 | -0.0010 | 0.07 | 0.12 | +0.17 | 0.00016 | 0.0005 | 29/0/4 | +0.19 | 7.5e-05 | 0.00025 | 27/0/6 |
| screen_small_kernel | light incl. sheet | 40 | -0.0361 | 0.013 | 0.027 | +0.13 | 0.01 | 0.023 | 31/0/9 | +0.14 | 0.019 | 0.039 | 28/0/12 |
| screen_small_kernel | dark | 20 | +0.0000 | n/a | n/a | +0.00 | n/a | n/a | 0/20/0 | +0.00 | n/a | n/a | 0/20/0 |
| screen_small_kernel | window | 12 | -0.0008 | 0.19 | 0.28 | +0.03 | 0.84 | 0.89 | 4/6/2 | +0.19 | 0.56 | 0.67 | 4/6/2 |
| screen_small_kernel | lamp | 12 | -0.1160 | 0.16 | 0.24 | +0.05 | 0.43 | 0.55 | 7/3/2 | +0.01 | 1 | 1 | 5/3/4 |
| screen_small_kernel | ceiling | 12 | -0.0028 | 0.16 | 0.24 | +0.08 | 0.2 | 0.29 | 6/4/2 | +0.02 | 0.55 | 0.66 | 4/4/4 |
| screen_small_kernel | haze | 12 | +0.0005 | n/a | n/a | +0.12 | 0.47 | 0.59 | 5/5/2 | +0.14 | 0.078 | 0.13 | 6/5/1 |
| screen_small_kernel | backlight | 12 | -0.0011 | 0.38 | 0.5 | +0.15 | 0.027 | 0.054 | 9/2/1 | +0.12 | 0.014 | 0.029 | 9/2/1 |
| screen_local_polarity | light, no sheet | 33 | +0.0001 | 0.3 | 0.41 | +0.05 | 0.039 | 0.074 | 7/25/1 | +0.05 | 0.0078 | 0.018 | 8/25/0 |
| screen_local_polarity | light incl. sheet | 40 | -0.0168 | 0.91 | 0.94 | +0.06 | 0.0098 | 0.022 | 9/30/1 | +0.07 | 0.002 | 0.0052 | 10/30/0 |
| screen_local_polarity | dark | 20 | +0.0000 | n/a | n/a | +0.00 | n/a | n/a | 0/20/0 | +0.00 | n/a | n/a | 0/20/0 |
| screen_local_polarity | window | 12 | -0.0002 | n/a | n/a | +0.00 | n/a | n/a | 1/10/1 | +0.02 | n/a | n/a | 2/10/0 |
| screen_local_polarity | lamp | 12 | -0.0559 | n/a | n/a | +0.07 | n/a | n/a | 2/10/0 | +0.08 | n/a | n/a | 2/10/0 |
| screen_local_polarity | ceiling | 12 | +0.0000 | n/a | n/a | +0.06 | n/a | n/a | 2/10/0 | +0.06 | n/a | n/a | 2/10/0 |
| screen_local_polarity | haze | 12 | -0.0000 | n/a | n/a | +0.03 | n/a | n/a | 1/11/0 | +0.03 | n/a | n/a | 1/11/0 |
| screen_local_polarity | backlight | 12 | +0.0001 | n/a | n/a | +0.04 | n/a | n/a | 3/9/0 | +0.05 | n/a | n/a | 3/9/0 |

### Ablation means per artifact type

| method | CER window | CER lamp | CER ceiling | CER haze | CER backlight | PSNR window | PSNR lamp | PSNR ceiling | PSNR haze | PSNR backlight |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 0.269 | 0.216 | 0.186 | 0.216 | 0.149 | 21.25 | 25.45 | 25.22 | 25.94 | 26.95 |
| screen_adapted | 0.040 | 0.162 | 0.067 | 0.069 | 0.015 | 30.59 | 31.02 | 30.79 | 31.22 | 30.72 |
| ai_deglare | 0.049 | 0.165 | 0.142 | 0.229 | 0.017 | 29.19 | 31.83 | 31.60 | 30.38 | 34.67 |
| screen_adapted_full | 0.098 | 0.035 | 0.055 | 0.061 | 0.019 | 10.06 | 9.91 | 10.23 | 9.84 | 8.72 |
| screen_additive_only | 0.111 | 0.078 | 0.075 | 0.072 | 0.019 | 30.98 | 32.21 | 30.67 | 31.64 | 27.41 |
| screen_mult_only | 0.093 | 0.201 | 0.096 | 0.285 | 0.024 | 24.24 | 30.36 | 28.78 | 26.47 | 33.63 |
| screen_srgb | 0.046 | 0.107 | 0.050 | 0.088 | 0.014 | 29.52 | 30.87 | 31.63 | 31.10 | 30.89 |
| screen_fixed_scale | 0.035 | 0.100 | 0.064 | 0.056 | 0.018 | 29.87 | 30.17 | 30.86 | 31.38 | 30.96 |
| screen_no_clip | 0.041 | 0.162 | 0.067 | 0.069 | 0.015 | 30.60 | 31.11 | 30.79 | 31.23 | 30.72 |
| screen_no_denoise | 0.136 | 0.168 | 0.076 | 0.206 | 0.013 | 28.84 | 29.89 | 29.96 | 30.46 | 30.03 |
| screen_no_slope | 0.169 | 0.222 | 0.043 | 0.134 | 0.077 | 28.50 | 26.92 | 29.39 | 29.44 | 26.32 |
| screen_small_kernel | 0.040 | 0.046 | 0.064 | 0.069 | 0.014 | 30.62 | 31.07 | 30.87 | 31.35 | 30.87 |
| screen_local_polarity | 0.040 | 0.106 | 0.067 | 0.068 | 0.015 | 30.60 | 31.09 | 30.85 | 31.25 | 30.76 |

## SmartDoc-QA lighting (existing dataset: paper documents, Samsung S4, frontal, lighting L1-L5, n=50)

| method | CER L1 | CER L2 | CER L3 | CER L4 | CER L5 | CER all | WER all | wF1 all | time_s |
|---|---|---|---|---|---|---|---|---|---|
| none | 0.087 | 0.111 | 0.435 | 0.138 | 0.372 | 0.229 | 0.259 | 0.814 | 0.000 |
| bg_divide | 0.071 | 0.042 | 0.086 | 0.107 | 0.110 | 0.083 | 0.100 | 0.931 | 0.328 |
| homomorphic | 0.095 | 0.160 | 0.157 | 0.180 | 0.136 | 0.146 | 0.179 | 0.872 | 0.713 |
| screen_adapted_full | 0.100 | 0.173 | 0.254 | 0.133 | 0.138 | 0.160 | 0.178 | 0.873 | 10.836 |
| ai_deglare | 0.149 | 0.154 | 0.166 | 0.179 | 0.188 | 0.167 | 0.235 | 0.833 | 3.336 |

| comparison (b vs a) | n | mean a | mean b | CER diff b-a | Wilcoxon p | BH q | b better | tie | b worse |
|---|---|---|---|---|---|---|---|---|---|
| bg_divide vs none | 50 | 0.2286 | 0.0830 | -0.1456 | 3.8e-06 | 1.4e-05 | 38 | 3 | 9 |
| homomorphic vs none | 50 | 0.2286 | 0.1456 | -0.0830 | 0.0058 | 0.014 | 31 | 0 | 19 |
| screen_adapted_full vs none | 50 | 0.2286 | 0.1596 | -0.0691 | 0.0004 | 0.0012 | 39 | 1 | 10 |
| ai_deglare vs none | 50 | 0.2286 | 0.1672 | -0.0614 | 0.081 | 0.14 | 24 | 0 | 26 |
| screen_adapted_full vs bg_divide | 50 | 0.0830 | 0.1596 | +0.0765 | 0.0039 | 0.0097 | 17 | 5 | 28 |
| screen_adapted_full vs homomorphic | 50 | 0.1456 | 0.1596 | +0.0139 | 0.89 | 0.93 | 30 | 1 | 19 |
| ai_deglare vs bg_divide | 50 | 0.0830 | 0.1672 | +0.0842 | 3.3e-08 | 1.7e-07 | 5 | 0 | 45 |

## Runtime (one process, 1920 px wide input, median of 10 test photos; one thread, except ai_deglare: 2 torch CPU threads)

| method | median_s | max_s |
|---|---|---|
| clahe | 0.03 | 0.06 |
| bg_divide | 0.15 | 0.16 |
| homomorphic | 0.36 | 0.39 |
| sauvola | 0.09 | 0.10 |
| screen_adapted | 1.13 | 1.63 |
| screen_adapted_full | 0.83 | 1.90 |
| screen_adapted_full_kd04 | 0.73 | 1.14 |
| ai_deglare | 0.47 | 0.70 |

## Dev set (72 train-distribution photos, data/synth/dev/glare; used for all choices; dark n=18)

| method | CER | CER no sheet | wF1 | PSNR | SSIM | CER dark | wF1 dark | CER code_dark+terminal (old split) | CER light no sheet |
|---|---|---|---|---|---|---|---|---|---|
| ai_deglare_v1 | 0.151 | 0.131 | 0.817 | 31.612 | 0.910 | 0.315 | 0.649 | 0.424 | 0.046 |
| ai_deglare_v1_smooth16 | 0.147 | 0.136 | 0.819 | 31.375 | 0.910 | 0.307 | 0.682 | 0.443 | 0.057 |
| ai_deglare_v1_smooth32 | 0.163 | 0.136 | 0.819 | 31.053 | 0.908 | 0.308 | 0.674 | 0.422 | 0.057 |
| ai_deglare_v1_smooth64 | 0.155 | 0.143 | 0.815 | 30.397 | 0.907 | 0.247 | 0.738 | 0.340 | 0.095 |
| ai_deglare_v1_smooth8 | 0.141 | 0.131 | 0.820 | 31.553 | 0.910 | 0.324 | 0.650 | 0.461 | 0.042 |
| ai_deglare_v2 | 0.152 | 0.132 | 0.838 | 31.718 | 0.894 | 0.295 | 0.723 | 0.379 | 0.056 |
| ai_deglare_v3 | 0.171 | 0.138 | 0.835 | 31.783 | 0.886 | 0.284 | 0.732 | 0.369 | 0.071 |
| homomorphic | 0.221 | 0.155 | 0.823 | 16.913 | 0.569 | 0.214 | 0.798 | 0.304 | 0.128 |
| none | 0.304 | 0.295 | 0.693 | 25.414 | 0.867 | 0.416 | 0.605 | 0.431 | 0.239 |
| oracle_ref | 0.036 | 0.022 | 0.922 | 99.000 | 1.000 | 0.043 | 0.932 | 0.050 | 0.012 |
| screen_adapted | 0.110 | 0.062 | 0.893 | 31.430 | 0.959 | 0.118 | 0.873 | 0.165 | 0.036 |
| screen_adapted_full | 0.091 | 0.062 | 0.894 | 9.853 | 0.585 | 0.129 | 0.881 | 0.179 | 0.031 |
| screen_adapted_full_kd04 | 0.067 | 0.032 | 0.902 | 9.928 | 0.589 | 0.034 | 0.910 | 0.036 | 0.031 |
| screen_adapted_kd04 | 0.099 | 0.048 | 0.900 | 31.574 | 0.960 | 0.076 | 0.904 | 0.100 | 0.036 |
| screen_fixed_scale | 0.111 | 0.060 | 0.898 | 31.299 | 0.962 | 0.113 | 0.900 | 0.156 | 0.035 |
| screen_small_kernel | 0.114 | 0.063 | 0.891 | 31.545 | 0.964 | 0.118 | 0.873 | 0.165 | 0.038 |

## EasyOCR check (32-photo stratified subset)

| method | n | EasyOCR CER | EasyOCR wF1 | Tesseract CER (same ids) | Tesseract wF1 (same ids) |
|---|---|---|---|---|---|
| none | 32 | 0.069 | 0.718 | 0.306 | 0.725 |
| homomorphic | 32 | 0.060 | 0.735 | 0.171 | 0.874 |
| screen_adapted | 32 | 0.064 | 0.737 | 0.133 | 0.915 |
| screen_adapted_full | 32 | 0.077 | 0.694 | 0.083 | 0.915 |
| ai_deglare | 32 | 0.071 | 0.718 | 0.177 | 0.832 |
| oracle_ref | 32 | 0.056 | 0.761 | 0.064 | 0.914 |

### EasyOCR paired CER (Tesseract on the same photos for comparison)

| comparison | metric | n | mean a | mean b | diff | Wilcoxon p | BH q | b better | tie | b worse |
|---|---|---|---|---|---|---|---|---|---|---|
| homomorphic vs none | easyocr_cer | 32 | 0.0692 | 0.0600 | -0.0092 | 0.0038 | 0.0095 | 19 | 3 | 10 |
| homomorphic vs none | tesseract_cer | 32 | 0.3056 | 0.1706 | -0.1350 | 0.004 | 0.0099 | 22 | 2 | 8 |
| screen_adapted vs none | easyocr_cer | 32 | 0.0692 | 0.0643 | -0.0049 | 0.047 | 0.088 | 20 | 2 | 10 |
| screen_adapted vs none | tesseract_cer | 32 | 0.3056 | 0.1329 | -0.1726 | 0.0076 | 0.018 | 21 | 2 | 9 |
| screen_adapted_full vs none | easyocr_cer | 32 | 0.0692 | 0.0771 | +0.0079 | 0.021 | 0.042 | 12 | 0 | 20 |
| screen_adapted_full vs none | tesseract_cer | 32 | 0.3056 | 0.0831 | -0.2225 | 0.00021 | 0.00065 | 23 | 2 | 7 |
| ai_deglare vs none | easyocr_cer | 32 | 0.0692 | 0.0706 | +0.0014 | 0.021 | 0.043 | 9 | 8 | 15 |
| ai_deglare vs none | tesseract_cer | 32 | 0.3056 | 0.1767 | -0.1288 | 0.012 | 0.026 | 21 | 4 | 7 |
| oracle_ref vs none | easyocr_cer | 32 | 0.0692 | 0.0558 | -0.0134 | 1e-05 | 3.7e-05 | 27 | 1 | 4 |
| oracle_ref vs none | tesseract_cer | 32 | 0.3056 | 0.0642 | -0.2414 | 7.9e-05 | 0.00026 | 24 | 2 | 6 |
| homomorphic vs oracle_ref | easyocr_cer | 32 | 0.0558 | 0.0600 | +0.0042 | 0.011 | 0.025 | 11 | 2 | 19 |
| homomorphic vs oracle_ref | tesseract_cer | 32 | 0.0642 | 0.1706 | +0.1064 | 0.039 | 0.074 | 8 | 3 | 21 |
| screen_adapted vs oracle_ref | easyocr_cer | 32 | 0.0558 | 0.0643 | +0.0085 | 0.0028 | 0.007 | 7 | 3 | 22 |
| screen_adapted vs oracle_ref | tesseract_cer | 32 | 0.0642 | 0.1329 | +0.0687 | 0.042 | 0.079 | 7 | 7 | 18 |
| screen_adapted_full vs oracle_ref | easyocr_cer | 32 | 0.0558 | 0.0771 | +0.0213 | 4.4e-06 | 1.6e-05 | 5 | 2 | 25 |
| screen_adapted_full vs oracle_ref | tesseract_cer | 32 | 0.0642 | 0.0831 | +0.0189 | 0.14 | 0.21 | 6 | 6 | 20 |
| ai_deglare vs oracle_ref | easyocr_cer | 32 | 0.0558 | 0.0706 | +0.0148 | 3.8e-06 | 1.4e-05 | 4 | 2 | 26 |
| ai_deglare vs oracle_ref | tesseract_cer | 32 | 0.0642 | 0.1767 | +0.1126 | 8.2e-05 | 0.00027 | 4 | 6 | 22 |

## Multiple comparisons

513 paired tests in this file (465 with a defined p-value): 251 have p < 0.05, 232 have a Benjamini-Hochberg q < 0.05 (false discovery rate 5% over the whole family). Results with p < 0.05 but q >= 0.05 are nominal / exploratory.
