---
capability: uhw-kernel-config-account-settings
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountTimings@1191fac57e
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.ModelPrice@052386dbf5
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountSettings@3314b8ae63
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least@2997e3ab52
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_account_timings@515eb24ced
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_overage@55bec5ca2c
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names@86afc3cb9b
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_price_key@5ea11d96d9
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_prices@c0c2674ba1
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.get_model_price@36299b0b76
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_account_settings@09cdaafd8e
  - unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record@ebeb8e8137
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
