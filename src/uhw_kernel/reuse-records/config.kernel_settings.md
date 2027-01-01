# Reuse records of the older functions of `config.kernel_settings`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `config.kernel_settings.parse_folders`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: RELATED :: it calls this for each item
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: RELATED :: its caller for the shared folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not parse a list of folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: rs-adef3f3578 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_kinds :: RELATED :: the like comma list parser for kinds, not paths
RULING unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: DISTINCT it parses a comma list of folders into expanded full paths, which no other parser does :: reuse-receipt: 9bfeaed4f5b020b0 :: search: rs-adef3f3578
REUSE-OUTCOME 9bfeaed4f5b020b0 :: rs-adef3f3578 :: WROTE_NEW splits on commas and applies parse_path to each item :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `config.kernel_settings.read_shared_folders`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: RELATED :: it calls this to parse
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables._select_under :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: RELATED :: the usual fetch of a required value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.select_kernel_settings :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_prices :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read the shared folders key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: rs-50f492f2dc :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names :: UNRELATED :: does not read the shared folders key
RULING unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders :: DISTINCT it reads the shared-folders key from pairs and allows a blank value, which get_present_value refuses :: reuse-receipt: 9d6a1e8351e12734 :: search: rs-50f492f2dc
REUSE-OUTCOME 9d6a1e8351e12734 :: rs-50f492f2dc :: WROTE_NEW returns parse_folders of the key's value :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
