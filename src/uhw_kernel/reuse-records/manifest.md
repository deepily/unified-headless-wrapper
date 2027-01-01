# Reuse records of the older functions of `manifest`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `manifest.check_setting_blocks`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_ratio :: RELATED :: check fraction settings of the configuration, raising, not collecting faults
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction :: RELATED :: check fraction settings of the configuration, raising, not collecting faults
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.ManifestError :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._sanity_check_config_block :: UNRELATED :: does not validate the manifest's setting blocks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: rs-96462b92d5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ContextPressure :: UNRELATED :: does not validate the manifest's setting blocks
RULING unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: DISTINCT it validates a manifest's pressure, watch and memory blocks into faults, which no other function does :: reuse-receipt: 8e22f2637d4527e1 :: search: rs-96462b92d5
REUSE-OUTCOME 8e22f2637d4527e1 :: rs-96462b92d5 :: WROTE_NEW appends one fault for each bad key or value :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manifest.find_manifest_value`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.cli.flatten_status :: RELATED :: flattens a document to dotted keys, the other direction
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_kinds :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not find a manifest value
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: rs-6493a00206 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not find a manifest value
RULING unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: DISTINCT it walks a dotted key through a manifest's nested mapping, which no other function does :: reuse-receipt: 75efae62def7fde4 :: search: rs-6493a00206
REUSE-OUTCOME 75efae62def7fde4 :: rs-6493a00206 :: WROTE_NEW returns the value or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manifest.read_persona_setting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: RELATED :: it calls this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: RELATED :: wrappers that read a setting in force for a persona or session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: RELATED :: wrappers that read a setting in force for a persona or session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row_of :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.get_current :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not read a persona setting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: rs-3751a6a34a :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_launch_words :: UNRELATED :: does not read a persona setting
RULING unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: DISTINCT it is the order row setting, manifest value, default for one persona key, which its host and session callers build on :: reuse-receipt: 142da1a3891fce63 :: search: rs-3751a6a34a
REUSE-OUTCOME 142da1a3891fce63 :: rs-3751a6a34a :: WROTE_NEW returns the first present :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
