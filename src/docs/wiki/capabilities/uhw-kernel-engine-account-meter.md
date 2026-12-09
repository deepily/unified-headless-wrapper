---
capability: uhw-kernel-engine-account-meter
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_key@27e10fb566
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.Bucket@c392201659
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.get_groups@f607ea950d
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.is_fraction@08a07481a0
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_usage@87a4974b87
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_group_names@ca477b0a00
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_group_models@1eafa4ae26
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list@5e615a41e5
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.place_models@919bfd1bcd
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_reset_seconds@4599cc2fea
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error@bd7f326b51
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
