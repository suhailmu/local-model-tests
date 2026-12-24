Write a Python module (standard library only) with these functions:

- `mcnemar_exact(b: int, c: int) -> float`: the two-sided exact McNemar p-value from the discordant counts (twice the smaller binomial tail with p = 0.5, capped at 1.0; 1.0 when b + c is 0). It must work for b + c up to 5,000 without overflow.
- `wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]`: the Wilson score interval for a proportion, clipped to [0, 1]; (0.0, 1.0) when n is 0.
- `holm(pvalues: list[float]) -> list[float]`: Holm-Bonferroni adjusted p-values in the original order, monotone and capped at 1.0.
- `auroc(labels: list[int], scores: list[float]) -> float`: the area under the ROC curve with ties counted as half, in O(n log n); raise ValueError if only one class is present.
- `cohen_kappa(a: list, b: list) -> float`: Cohen's kappa for two raters over any hashable labels; return 1.0 when expected agreement is 1; raise ValueError if the lengths differ or the lists are empty.
