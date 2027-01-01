# Reuse records of the older functions of `box_host_check`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `box_host_check.find_hidden_name_fault`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: RELATED :: also imports a trust gate module, but refuses the start and asks nothing about hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: RELATED :: builds the box before a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: does not check the box's hidden names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: rs-ff86fe15ff :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: UNRELATED :: does not check the box's hidden names
RULING unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: DISTINCT it turns every failure to list the box's hidden paths into one line of words, which no other function does :: reuse-receipt: e1a29e32e4c718d9 :: search: rs-ff86fe15ff
REUSE-OUTCOME e1a29e32e4c718d9 :: rs-ff86fe15ff :: WROTE_NEW reads the key file setting, asks the trust gate's box module and returns its refusal or why the check could not be made :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `box_host_check.read_key_file_setting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: RELATED :: it calls this to read the path from the pairs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: RELATED :: the same pairs comprehension inside the kernel's settings reader, which returns raw text for admissions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_settings_reader :: RELATED :: builds lupin's reader, not one key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.BoxFacts :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: RELATED :: validates address and key from given settings; reads no block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: does not read the key file setting of a block
SEARCHED unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: rs-6607cf2610 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_key_value_pairs_from_file :: UNRELATED :: does not read the key file setting of a block
RULING unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: DISTINCT it reads the key file path of a named settings block from disk with its own manager, which the loaders of a connection do from settings already read :: reuse-receipt: 9bdfebefdd12c329 :: search: rs-6607cf2610
REUSE-OUTCOME 9bdfebefdd12c329 :: rs-6607cf2610 :: WROTE_NEW builds a ConfigurationManager for one block and hands its pairs to read_key_file_path :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```
