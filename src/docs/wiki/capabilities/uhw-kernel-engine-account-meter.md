---
capability: uhw-kernel-engine-account-meter
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_key@6af3f31555
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.Bucket@6681270a03
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.get_groups@973d4fa378
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.is_fraction@5fd83d9bc6
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_usage@887048e555
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_group_names@4d448bb6fe
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_group_models@9cb2192428
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list@527f858102
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.place_models@24ef956893
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_reset_seconds@2484e67a47
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error@401f90425f
---
# Engine account: reading the meter and errors

`uhw_kernel.engine_account` holds the pure model of an engine's quota. This page covers how it reads the meter and engine errors. See [[uhw-kernel-engine-account]] for the account and its decisions.

- `get_pool_key` turns a meter group name into a pool key: lowercase, with underscores between runs of other characters.
- `get_groups` returns the groups of a usage answer, or none for any other reply. `is_fraction` tells whether the meter gave a number.
- `parse_usage` returns one `Bucket` for each valid clock in a usage reply. A bucket holds a pool, a window, a remaining fraction and a reset time.
- `parse_group_names` maps each pool key to the group's printed name.
- `parse_group_models` maps model display names to pool keys from the group descriptions.
- `parse_model_list` reads the tab-separated `agy models` text into identifiers and names.
- `place_models` joins the two lists into a model-to-pool map. A model found in only one list is left out.
- `classify_error` returns a kind and a reset delay. The kinds are `login_lapsed`, `quota_exhausted`, `rate_limited`, `unavailable`, `refused_429`, `stale_error` and `other`.
- Only `quota_exhausted` carries a delay, and only it may block a pool.
- `parse_reset_seconds` reads "Resets in 148h49m28s" as seconds, or returns `None`.
