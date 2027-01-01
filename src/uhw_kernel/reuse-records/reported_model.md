# Reuse records of the older functions of `reported_model`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `reported_model.compare_with_request`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.normalize_model_name :: RELATED :: The two functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.reported_model.is_placeholder_name :: RELATED :: The two functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name :: UNRELATED :: Name aliases, tables and keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.reported_model.read_report :: RELATED :: Reads the report around this comparison.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: Name aliases, tables and keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_key :: UNRELATED :: Name aliases, tables and keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountSettings :: UNRELATED :: Name aliases, tables and keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: rs-65aee94cfd :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_price_key :: UNRELATED :: Name aliases, tables and keys.
RULING unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: DISTINCT It compares the asked and reported model names after normalising both and treats a blank or placeholder report as unnamed. :: reuse-receipt: d2867057e4dbff4f :: search: rs-65aee94cfd
REUSE-OUTCOME d2867057e4dbff4f :: rs-65aee94cfd :: WROTE_NEW the comparison of a launch's model with the engine's :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
