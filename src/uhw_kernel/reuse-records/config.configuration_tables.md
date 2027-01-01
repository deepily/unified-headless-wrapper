# Reuse records of the older functions of `config.configuration_tables`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `config.configuration_tables.check_fraction`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: RELATED :: thin callers that give it the name and text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_ratio :: RELATED :: thin callers that give it the name and text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory_settings :: RELATED :: check other relations between settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables._check_notice_below_respin :: RELATED :: check other relations between settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_pressure :: RELATED :: check other relations between settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.load_quota_settings :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: does not check a fraction setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: rs-0628abaaa2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not check a fraction setting
RULING unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: DISTINCT it is the one range check of a fraction setting, which parse_fraction and parse_ratio both call :: reuse-receipt: b47920119e5ea7a1 :: search: rs-0628abaaa2
REUSE-OUTCOME b47920119e5ea7a1 :: rs-0628abaaa2 :: WROTE_NEW returns the float or raises ConfigurationError naming the setting :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `config.configuration_tables.check_word`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word :: RELATED :: thin callers that fetch the value and hand it to this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.parse_reserve_mode :: RELATED :: thin callers that fetch the value and hand it to this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_overage :: RELATED :: thin callers that fetch the value and hand it to this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_level :: RELATED :: checks an advice level against its own list without a setting name or lowercasing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_word :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.parse_reserved_roles :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.normalize_model_name :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names :: UNRELATED :: does not check a setting's word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: rs-3b217b9686 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_whole :: UNRELATED :: does not check a setting's word
RULING unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: DISTINCT it is the one allowed-word check of a setting, which the word parsers all call :: reuse-receipt: 797ecec0e06cac81 :: search: rs-3b217b9686
REUSE-OUTCOME 797ecec0e06cac81 :: rs-3b217b9686 :: WROTE_NEW returns the lowercased word or raises ConfigurationError :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `config.configuration_tables.parse_fraction`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_ratio :: RELATED :: the same check for a Setting and its already fetched value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables._check_notice_below_respin :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory_settings :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_launch_words :: UNRELATED :: does not parse a fraction key from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: rs-13ce1d201f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_configuration :: UNRELATED :: does not parse a fraction key from the pairs
RULING unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction :: DISTINCT it reads a required key from the pairs and checks it as a fraction, the pairs-side form of parse_ratio :: reuse-receipt: d403c3bc120dc011 :: search: rs-13ce1d201f
REUSE-OUTCOME d403c3bc120dc011 :: rs-13ce1d201f :: WROTE_NEW fetches with get_required_value and hands to check_fraction :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
