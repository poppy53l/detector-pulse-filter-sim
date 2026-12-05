| noise level | SNR | filter | parameter | baseline RMS | peak | peak error (%) | timing error (samples) | timing error (us) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| low noise | 10 | none | - | 0.0900 | 1.0729 | +7.29 | 15 | +150.0 |
| low noise | 10 | moving_average | window=5 | 0.0424 | 0.9739 | -2.61 | -3 | -30.0 |
| low noise | 10 | moving_average | window=21 | 0.0259 | 0.9306 | -6.94 | 5 | +50.0 |
| low noise | 10 | moving_average | window=61 | 0.0177 | 0.7724 | -22.76 | 14 | +140.0 |
| low noise | 10 | exponential_smoothing | alpha=0.2 | 0.0336 | 0.9426 | -5.74 | 6 | +60.0 |
| low noise | 10 | exponential_smoothing | alpha=0.05 | 0.0195 | 0.7544 | -24.56 | 26 | +260.0 |
| medium noise | 5 | none | - | 0.2096 | 1.3344 | +33.44 | -4 | -40.0 |
| medium noise | 5 | moving_average | window=5 | 0.1062 | 1.1173 | +11.73 | 13 | +130.0 |
| medium noise | 5 | moving_average | window=21 | 0.0467 | 0.9928 | -0.72 | 5 | +50.0 |
| medium noise | 5 | moving_average | window=61 | 0.0199 | 0.8071 | -19.29 | 17 | +170.0 |
| medium noise | 5 | exponential_smoothing | alpha=0.2 | 0.0794 | 1.0627 | +6.27 | 15 | +150.0 |
| medium noise | 5 | exponential_smoothing | alpha=0.05 | 0.0357 | 0.8062 | -19.38 | 28 | +280.0 |
| high noise | 2.5 | none | - | 0.4070 | 1.8950 | +89.50 | 4 | +40.0 |
| high noise | 2.5 | moving_average | window=5 | 0.1572 | 1.3229 | +32.29 | 5 | +50.0 |
| high noise | 2.5 | moving_average | window=21 | 0.0721 | 1.0307 | +3.07 | 1 | +10.0 |
| high noise | 2.5 | moving_average | window=61 | 0.0461 | 0.8310 | -16.90 | 18 | +180.0 |
| high noise | 2.5 | exponential_smoothing | alpha=0.2 | 0.1186 | 1.2617 | +26.17 | 6 | +60.0 |
| high noise | 2.5 | exponential_smoothing | alpha=0.05 | 0.0661 | 0.8241 | -17.59 | 35 | +350.0 |
