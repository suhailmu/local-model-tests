# settings
`load(file_values=None, env=None)` returns the settings as a nested dict.

- Order, from weak to strong: `DEFAULTS`, `file_values`, `env`.
- Nested dicts merge key by key. Lists and other values replace the old value.
- Environment names: `APP_` and the path in upper case, with two underscores between the levels: `APP_DB__PORT`, `APP_DB__POOL_SIZE`. Names that do not exist in `DEFAULTS` raise `KeyError` with the name of the variable.
- An environment value gets the type of the default value: bool (`true/false`, `1/0`, `yes/no`, `on/off`, upper case or lower case; everything else raises `ValueError`), int, float, list (separated by commas, spaces around the items removed, an empty text is an empty list) or str.
- `load` never changes `DEFAULTS` or its arguments, and a caller can change the result without an influence on later calls.
