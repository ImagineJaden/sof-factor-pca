"""Numbers reported in Bessembinder, Burt & Hrdlicka (2022), transcribed from the paper."""

W = ["IS: 120; OOS: 120", "IS: 120; OOS: 60", "IS: 120; OOS: 36",
     "IS: 60; OOS: 60", "IS: 60; OOS: 36", "IS: 36; OOS: 36"]


def _d(vals):
    return dict(zip(W, vals))


TABLE1 = {
    "CZ": {"Database start year": 1926, "Database end year": 2020, "Total number of factors": 207,
           "Number of EW": 180, "Number of VW": 27, "Average number of quantiles": 5.98,
           "Average number of factors per year": 141.5, "Average IR relative to CAPM": 0.17,
           "Average alpha t-stat": 4.59, "Average pairwise correlation": 0.046,
           "Number of factors with positive alpha": 199},
    "JKP": {"Database start year": 1926, "Database end year": 2020, "Total number of factors": 153,
            "Number of EW": 0, "Number of VW": 0, "Average number of quantiles": 3,
            "Average number of factors per year": 121.3, "Average IR relative to CAPM": 0.12,
            "Average alpha t-stat": 3.65, "Average pairwise correlation": 0.086,
            "Number of factors with positive alpha": 137},
}

TABLE2_SR = {"CZ": _d([3.75, 3.90, 3.99, 2.71, 2.78, 1.98]),
             "JKP": _d([1.65, 1.74, 1.86, 1.21, 1.24, 0.82])}
TABLE2_NPC = {"CZ": _d([42.0, 40.8, 40.4, 26.2, 25.9, 18.8]),
              "JKP": _d([23.8, 22.6, 22.2, 13.8, 13.5, 9.0])}
TABLE2_PCT = {"CZ": _d([.301, .290, .285, .173, .170, .118]),
              "JKP": _d([.198, .187, .184, .109, .107, .071])}

TABLE3A = {"CZ_EW": _d([4.02, 4.14, 4.26, 2.89, 2.97, 2.11]),
           "JKP_EW": _d([3.16, 3.43, 3.55, 2.79, 2.87, 2.45]),
           "CZ_VW": _d([1.10, 1.18, 1.24, 0.67, 0.71, 0.46]),
           "JKP_VW": _d([0.81, 0.81, 0.97, 0.34, 0.36, 0.24])}

TABLE4 = {"CZ": _d([3.92, 4.10, 4.25, 3.53, 3.63, 3.27]),
          "JKP": _d([1.61, 1.72, 1.82, 1.46, 1.54, 1.37]),
          "CZ_EW": _d([3.88, 4.07, 4.21, 3.52, 3.61, 3.29]),
          "JKP_EW": _d([2.72, 2.95, 3.13, 2.51, 2.59, 2.48]),
          "CZ_VW": _d([2.01, 2.13, 2.30, 1.75, 1.86, 1.45]),
          "JKP_VW": _d([0.84, 1.02, 1.17, 0.87, 0.95, 0.86])}

TABLE5 = {"CZ": _d([1.61, 1.66, 1.69, 1.29, 1.31, 1.12]),
          "JKP": _d([1.16, 1.18, 1.18, 1.02, 1.04, 0.87]),
          "CZ_EW": _d([1.63, 1.72, 1.77, 1.29, 1.31, 1.11]),
          "JKP_EW": _d([2.14, 2.20, 2.28, 1.78, 1.84, 1.42]),
          "CZ_VW": _d([0.95, 0.95, 0.95, 0.73, 0.77, 0.62]),
          "JKP_VW": _d([0.47, 0.47, 0.51, 0.41, 0.45, 0.40])}
