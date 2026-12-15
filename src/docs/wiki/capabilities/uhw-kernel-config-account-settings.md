---
capability: uhw-kernel-config-account-settings
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountTimings@c8278d7657
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.ModelPrice@797b9e4230
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountSettings@9549c8e9d3
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least@0ef17f6d3b
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_account_timings@8656323095
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_overage@5f7e3bc616
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names@7eee94b95f
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_price_key@d282935685
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_prices@0b207239d1
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.get_model_price@80d03b9d70
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_account_settings@60ab474689
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record@587ae72d81
---
# Engine account settings

`engine_account_settings` reads account timings, pool names and model prices at kernel start. It fails loudly on a missing or malformed value.

## Records
- `AccountTimings` holds timings read at start only. `ModelPrice` holds list prices in dollars for a million tokens.
- `AccountSettings` holds the timings, pool names and prices, immutably.

## Loading
- `parse_whole_number_at_least` parses a required whole number with a minimum.
- `load_account_timings`, `parse_overage`, `load_pool_names` and `load_prices` read each part.
- `build_price_key` builds a price key. `get_model_price` looks up a price by normalized model name.
- `load_account_settings` loads the three parts for kernel startup.
- `build_lapse_record` builds the `engine.login` fields for a lapsed session.
