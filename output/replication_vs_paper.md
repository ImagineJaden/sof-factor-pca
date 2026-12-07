# Replication results (sample end 2020-12, two-sided |t|>=3)

### Table 1: summary statistics

|                                       |       CZ |      JKP |
|:--------------------------------------|---------:|---------:|
| Database start year                   | 1926     | 1926     |
| Database end year                     | 2020     | 2020     |
| Total number of factors               |  212     |  153     |
| Average number of factors per year    |  144.3   |  121.4   |
| Average IR relative to CAPM           |    0.17  |    0.12  |
| Average alpha t-stat                  |    4.6   |    3.59  |
| Average pairwise correlation          |    0.046 |    0.085 |
| Number of factors with positive alpha |  203     |  138     |
| Number of EW                          |  184     |  nan     |
| Number of VW                          |   28     |  nan     |
| Average number of quantiles           |    7.2   |  nan     |

Paper:

|                                       |       CZ |      JKP |
|:--------------------------------------|---------:|---------:|
| Database start year                   | 1926     | 1926     |
| Database end year                     | 2020     | 2020     |
| Total number of factors               |  207     |  153     |
| Number of EW                          |  180     |    0     |
| Number of VW                          |   27     |    0     |
| Average number of quantiles           |    5.98  |    3     |
| Average number of factors per year    |  141.5   |  121.3   |
| Average IR relative to CAPM           |    0.17  |    0.12  |
| Average alpha t-stat                  |    4.59  |    3.65  |
| Average pairwise correlation          |    0.046 |    0.086 |
| Number of factors with positive alpha |  199     |  137     |

### Table 2: average OOS Sharpe ratio (recommended weighting)

| Window | CZ ours | CZ paper | JKP ours | JKP paper |
|---|---|---|---|---|
| IS: 120; OOS: 120 | 3.68 | 3.75 | 1.63 | 1.65 |
| IS: 120; OOS: 60 | 3.86 | 3.90 | 1.76 | 1.74 |
| IS: 120; OOS: 36 | 4.01 | 3.99 | 1.85 | 1.86 |
| IS: 60; OOS: 60 | 2.79 | 2.71 | 1.32 | 1.21 |
| IS: 60; OOS: 36 | 2.90 | 2.78 | 1.37 | 1.24 |
| IS: 36; OOS: 36 | 2.22 | 1.98 | 1.04 | 0.82 |


### Table 2: average number of PCs used

| Window | CZ ours | CZ paper | JKP ours | JKP paper |
|---|---|---|---|---|
| IS: 120; OOS: 120 | 43.6 | 42.0 | 24.5 | 23.8 |
| IS: 120; OOS: 60 | 42.5 | 40.8 | 23.1 | 22.6 |
| IS: 120; OOS: 36 | 42.1 | 40.4 | 22.8 | 22.2 |
| IS: 60; OOS: 60 | 24.3 | 26.2 | 14.2 | 13.8 |
| IS: 60; OOS: 36 | 24.3 | 25.9 | 14.1 | 13.5 |
| IS: 36; OOS: 36 | 16.0 | 18.8 | 9.3 | 9.0 |


### Table 2: PCs as % of factors

| Window | CZ ours | CZ paper | JKP ours | JKP paper |
|---|---|---|---|---|
| IS: 120; OOS: 120 | 31.4 | 30.1 | 20.4 | 19.8 |
| IS: 120; OOS: 60 | 30.2 | 29.0 | 19.2 | 18.7 |
| IS: 120; OOS: 36 | 29.8 | 28.5 | 18.9 | 18.4 |
| IS: 60; OOS: 60 | 16.3 | 17.3 | 11.2 | 10.9 |
| IS: 60; OOS: 36 | 16.2 | 17.0 | 11.1 | 10.7 |
| IS: 36; OOS: 36 | 10.6 | 11.8 | 7.6 | 7.1 |


### Table 3 Panel A: OOS Sharpe, equal- vs value-weighted factors

| Window | CZ_EW ours | CZ_EW paper | JKP_EW ours | JKP_EW paper | CZ_VW ours | CZ_VW paper | JKP_VW ours | JKP_VW paper |
|---|---|---|---|---|---|---|---|---|
| IS: 120; OOS: 120 | 3.41 | 4.02 | 3.08 | 3.16 | 1.11 | 1.10 | 0.82 | 0.81 |
| IS: 120; OOS: 60 | 3.60 | 4.14 | 3.40 | 3.43 | 1.21 | 1.18 | 0.88 | 0.81 |
| IS: 120; OOS: 36 | 3.77 | 4.26 | 3.58 | 3.55 | 1.25 | 1.24 | 0.97 | 0.97 |
| IS: 60; OOS: 60 | 2.78 | 2.89 | 2.79 | 2.79 | 0.90 | 0.67 | 0.58 | 0.34 |
| IS: 60; OOS: 36 | 2.92 | 2.97 | 2.88 | 2.87 | 0.88 | 0.71 | 0.64 | 0.36 |
| IS: 36; OOS: 36 | 2.21 | 2.11 | 2.45 | 2.45 | 0.58 | 0.46 | 0.38 | 0.24 |


### Table 4: PCA on in-sample significant factors only

| Window | CZ ours | CZ paper | JKP ours | JKP paper | CZ_EW ours | CZ_EW paper | JKP_EW ours | JKP_EW paper | CZ_VW ours | CZ_VW paper | JKP_VW ours | JKP_VW paper |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IS: 120; OOS: 120 | 3.81 | 3.92 | 1.49 | 1.61 | 3.64 | 3.88 | 2.57 | 2.72 | 1.89 | 2.01 | 0.76 | 0.84 |
| IS: 120; OOS: 60 | 3.97 | 4.10 | 1.56 | 1.72 | 3.78 | 4.07 | 2.85 | 2.95 | 1.95 | 2.13 | 0.80 | 1.02 |
| IS: 120; OOS: 36 | 4.09 | 4.25 | 1.66 | 1.82 | 3.89 | 4.21 | 3.01 | 3.13 | 2.02 | 2.30 | 0.90 | 1.17 |
| IS: 60; OOS: 60 | 3.21 | 3.53 | 1.30 | 1.46 | 3.10 | 3.52 | 2.40 | 2.51 | 1.59 | 1.75 | 0.77 | 0.87 |
| IS: 60; OOS: 36 | 3.29 | 3.63 | 1.33 | 1.54 | 3.17 | 3.61 | 2.50 | 2.59 | 1.71 | 1.86 | 0.77 | 0.95 |
| IS: 36; OOS: 36 | 2.88 | 3.27 | 1.16 | 1.37 | 2.84 | 3.29 | 2.23 | 2.48 | 1.31 | 1.45 | 0.71 | 0.86 |


### Table 5: first five PCs only

| Window | CZ ours | CZ paper | JKP ours | JKP paper | CZ_EW ours | CZ_EW paper | JKP_EW ours | JKP_EW paper | CZ_VW ours | CZ_VW paper | JKP_VW ours | JKP_VW paper |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IS: 120; OOS: 120 | 1.86 | 1.61 | 1.57 | 1.16 | 1.99 | 1.63 | 2.50 | 2.14 | 1.05 | 0.95 | 0.58 | 0.47 |
| IS: 120; OOS: 60 | 1.90 | 1.66 | 1.65 | 1.18 | 2.05 | 1.72 | 2.62 | 2.20 | 1.05 | 0.95 | 0.53 | 0.47 |
| IS: 120; OOS: 36 | 1.88 | 1.69 | 1.63 | 1.18 | 2.06 | 1.77 | 2.69 | 2.28 | 1.06 | 0.95 | 0.54 | 0.51 |
| IS: 60; OOS: 60 | 1.70 | 1.29 | 1.45 | 1.02 | 1.98 | 1.29 | 2.25 | 1.78 | 0.76 | 0.73 | 0.53 | 0.41 |
| IS: 60; OOS: 36 | 1.72 | 1.31 | 1.45 | 1.04 | 2.00 | 1.31 | 2.30 | 1.84 | 0.76 | 0.77 | 0.59 | 0.45 |
| IS: 36; OOS: 36 | 1.45 | 1.12 | 1.11 | 0.87 | 1.78 | 1.11 | 1.93 | 1.42 | 0.68 | 0.62 | 0.54 | 0.40 |


### Table 6: CZ factors with original-paper t-stat above cutoff (direct tangency, no PCA)

|                                                       |    t>3 |   t>4 |   t>5 |   t>6 |   t>7 |   t>8 |   t>9 |
|:------------------------------------------------------|-------:|------:|------:|------:|------:|------:|------:|
| ('A: full sample', 'IS: 120; OOS: 120')               |   2.53 |  3.40 |  3.87 |  4.01 |  4.16 |  4.49 |  4.22 |
| ('A: full sample', 'IS: 120; OOS: 36')                |   2.57 |  3.53 |  4.12 |  4.42 |  4.59 |  4.69 |  4.61 |
| ('A: full sample', 'IS: 120; OOS: 60')                |   2.51 |  3.49 |  4.05 |  4.29 |  4.44 |  4.55 |  4.40 |
| ('A: full sample', 'IS: 36; OOS: 36')                 |   2.65 |  2.70 |  2.66 |  2.22 |  3.11 |  3.62 |  4.12 |
| ('A: full sample', 'IS: 60; OOS: 36')                 |   2.97 |  2.74 |  2.28 |  3.54 |  3.92 |  4.15 |  4.37 |
| ('A: full sample', 'IS: 60; OOS: 60')                 |   2.92 |  2.70 |  2.29 |  3.44 |  3.85 |  4.03 |  4.18 |
| ('A: full sample', 'Max factors')                     | 131.00 | 93.00 | 60.00 | 40.00 | 27.00 | 20.00 |  9.00 |
| ('B: post-original-sample only', 'IS: 120; OOS: 120') |   2.11 |  2.23 |  2.28 |  2.23 |  1.66 |  1.66 |  1.66 |
| ('B: post-original-sample only', 'IS: 120; OOS: 36')  |   2.57 |  2.50 |  2.41 |  2.37 |  2.01 |  2.04 |  2.14 |
| ('B: post-original-sample only', 'IS: 120; OOS: 60')  |   2.41 |  2.44 |  2.40 |  2.34 |  1.82 |  1.83 |  1.86 |
| ('B: post-original-sample only', 'IS: 36; OOS: 36')   |   1.91 |  2.04 |  2.06 |  2.24 |  2.47 |  2.66 |  2.85 |
| ('B: post-original-sample only', 'IS: 60; OOS: 36')   |   2.45 |  2.33 |  2.45 |  2.55 |  2.55 |  2.62 |  2.76 |
| ('B: post-original-sample only', 'IS: 60; OOS: 60')   |   2.36 |  2.27 |  2.31 |  2.47 |  2.32 |  2.37 |  2.52 |
| ('B: post-original-sample only', 'Max factors')       | 131.00 | 93.00 | 60.00 | 40.00 | 27.00 | 20.00 |  9.00 |
