# resolve
`resolve(registry, root)` chooses one version for every package that is necessary.
- `registry` is `{package: {version: {dependency: range}}}`. `root` is `{package: range}`.
- The result is `{package: version}`. If there is no solution, raise `Unresolvable`.

## Versions (`version.py`)
`MAJOR.MINOR.PATCH`, with an optional pre-release after `-`, for example `1.4.0-beta.2`. `parse(text)` raises `ValueError` for anything else (leading zeros in a number are an error too). `key(text)` returns a sort key with this order: numbers compare as numbers; a pre-release is lower than the same version without it; pre-release parts (between the dots) compare from left to right, numeric parts as numbers, other parts as text, a numeric part is lower than a text part, and if all parts are equal, the shorter pre-release is lower.

## Ranges (`ranges.py`)
`matches(version, range)` returns True or False.
- `1.2.3` exact; `>`, `>=`, `<`, `<=` with a full version; `*` any version.
- `1.x` and `1.2.x`: any version with that beginning.
- `~1.2.3`: at least 1.2.3 and lower than 1.3.0.
- `^1.2.3`: at least 1.2.3 and lower than 2.0.0. If the major number is 0: `^0.2.3` is lower than 0.3.0. If major and minor are 0: `^0.0.3` is lower than 0.0.4.
- Conditions separated by spaces must all be true. Alternatives are separated by `||`.
- A pre-release version matches an alternative only if at least one condition in **that** alternative names a pre-release of the same MAJOR.MINOR.PATCH (`>=1.4.0-beta.1` can match `1.4.0-beta.2`, but not `1.5.0-beta.1`), and all conditions are true. `*` and `1.x` never match a pre-release.
- Anything else raises `ValueError`.

## Which solution
A solution contains exactly the packages that can be reached from `root` through the dependencies of the chosen versions, each with a version in every range that asks for it. Packages can depend on each other in a circle. A dependency that is not in the registry makes that version impossible to use.

If there is more than one solution, go through all package names in alphabetical order. At the first name where two solutions differ, a solution **without** that package is better than one with it; if both have it, the **higher** version is better.

The registry can have 25 packages with 6 versions each. A call must finish in less than about two seconds, so do not try all combinations.
