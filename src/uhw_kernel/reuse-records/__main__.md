# Reuse records of the older functions of `__main__`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `__main__.build_gate_allows_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: RELATED :: the test it calls; answers a boolean and builds no record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: RELATED :: turns the setting into allow or deny
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: RELATED :: another set of start records, from kept lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfiguration :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: RELATED :: builds the record of one unreachable gate decision, a different kind
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: RELATED :: builds the record of one unreachable gate decision, a different kind
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does a different job from building the start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: rs-72542ce3f7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: does a different job from building the start record
RULING unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: DISTINCT it turns the read settings into the start record of an allowing gate, and nothing else builds that record :: reuse-receipt: 61c4aa6067496d19 :: search: rs-72542ce3f7
REUSE-OUTCOME 61c4aa6067496d19 :: rs-72542ce3f7 :: WROTE_NEW pairs the gate-allows kind with the setting and value when must_record_at_start says so :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `__main__.load_trust_gate`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_spoken_line :: RELATED :: words a configuration refusal for speech
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.__main__.StartRefused :: RELATED :: the refusal raised or a like one; it loads nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: RELATED :: calls the loaded functions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: RELATED :: chooses readers from the same setting and imports nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.KernelRefused :: RELATED :: the refusal raised or a like one; it loads nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not import the trust gate's functions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.get_splainer_line :: RELATED :: looks up the line a refusal prints
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: RELATED :: compares the trust gate's functions with the contract after they are loaded
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: UNRELATED :: does not import the trust gate's functions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: RELATED :: another start check that refuses, of the documents folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not import the trust gate's functions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: rs-cd73432c25 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not import the trust gate's functions
RULING unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: DISTINCT it imports the trust gate's functions by the reader's setting and refuses the start when one cannot be loaded :: reuse-receipt: bd65495b5d1b2c54 :: search: rs-cd73432c25
REUSE-OUTCOME bd65495b5d1b2c54 :: rs-cd73432c25 :: WROTE_NEW loads the modules of TRUST_GATE_MODULES for observe and acts and returns them as one object :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `__main__.read_host_oomd`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: RELATED :: the nested ask runs a command and returns code and output much as this does, without this one's storage variables
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: RELATED :: it calls this to parse the two answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: RELATED :: callers' side of the start; neither reads oomd itself
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: RELATED :: Takes the reading this function builds and reports it in status; it does not read systemd-oomd.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: RELATED :: runs a service manager command and returns only its status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: RELATED :: callers' side of the start; neither reads oomd itself
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: does not read systemd-oomd's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.adopt :: UNRELATED :: does not read systemd-oomd's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: rs-e5b64a3893 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: UNRELATED :: does not read systemd-oomd's state
RULING unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: DISTINCT it runs the two systemctl reads of systemd-oomd and builds host.oomd from them, and no other function reads that state :: reuse-receipt: 323ee41e6a2aaf06 :: search: rs-e5b64a3893
REUSE-OUTCOME 323ee41e6a2aaf06 :: rs-e5b64a3893 :: WROTE_NEW asks systemctl both questions and hands the answers to build_oomd_reading :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
