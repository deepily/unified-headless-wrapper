# Reuse records of the older functions of `kernel_clock`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `kernel_clock.get_dotted_names`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: RELATED :: gives the targets it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not resolve dotted names
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: DISTINCT it resolves a syntax node's dotted names through the imports, which no other function does :: reuse-receipt: bb189a1fdeedcc13 :: search: rs-91cfa7f690
REUSE-OUTCOME bb189a1fdeedcc13 :: rs-91cfa7f690 :: WROTE_NEW returns every name the node may stand for :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_clock.get_import_targets`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: RELATED :: reads the targets it gives
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not map a module's imports
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not map a module's imports
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not map a module's imports
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not map a module's imports
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: rs-d073a7fbd0 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: does not map a module's imports
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: DISTINCT it maps every imported name of a parsed module to what it may stand for, which no other function does :: reuse-receipt: 740d491f1a6fef3b :: search: rs-d073a7fbd0
REUSE-OUTCOME 740d491f1a6fef3b :: rs-d073a7fbd0 :: WROTE_NEW returns the bindings as sets of dotted names :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_clock.get_last_parts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: rs-cad5c46125 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not cut dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: rs-cad5c46125 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: does not cut dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: rs-cad5c46125 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not cut dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: rs-cad5c46125 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.check_relations :: UNRELATED :: does not cut dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: rs-cad5c46125 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: UNRELATED :: does not cut dotted names
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts :: DISTINCT it cuts each dotted name to its last parts, and no candidate does :: reuse-receipt: e369459331dd3e03 :: search: rs-cad5c46125
REUSE-OUTCOME e369459331dd3e03 :: rs-cad5c46125 :: WROTE_NEW returns the set of tails :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_clock.is_stray_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: RELATED :: callers that walk nodes and files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.find_stray_clock_reads :: RELATED :: callers that walk nodes and files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: RELATED :: gives the targets it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not judge a call for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not judge a call for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not judge a call for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not judge a call for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: rs-edd6e1c64c :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not judge a call for a clock read
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: DISTINCT it decides whether one call node reads the host's clock or zone, which no other function does :: reuse-receipt: ae78ae604fe119ba :: search: rs-edd6e1c64c
REUSE-OUTCOME ae78ae604fe119ba :: rs-edd6e1c64c :: WROTE_NEW checks host calls, stray methods and written zones :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_clock.is_stray_node`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call :: RELATED :: tests it hands on to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.find_stray_clock_reads :: RELATED :: its caller over a whole source
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: RELATED :: tests it hands on to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: UNRELATED :: does not judge a node for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: UNRELATED :: does not judge a node for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not judge a node for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not judge a node for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_compaction :: UNRELATED :: does not judge a node for a clock read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: rs-7eb06eccfa :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: does not judge a node for a clock read
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: DISTINCT it sorts any node to the right stray test, which no other function does :: reuse-receipt: 91d680674dbf51a6 :: search: rs-7eb06eccfa
REUSE-OUTCOME 91d680674dbf51a6 :: rs-7eb06eccfa :: WROTE_NEW returns True for a stray call, alias, name, attribute or text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_clock.is_stray_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.find_stray_clock_reads :: UNRELATED :: does not find written UTC
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: does not find written UTC
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: UNRELATED :: does not find written UTC
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: does not find written UTC
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: rs-6232a36fa8 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not find written UTC
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text :: DISTINCT it finds UTC written as text in constants, concatenations and f-strings, which no other function does :: reuse-receipt: 3952a41e55bfa9e9 :: search: rs-6232a36fa8
REUSE-OUTCOME 3952a41e55bfa9e9 :: rs-6232a36fa8 :: WROTE_NEW returns True for an offset or a trailing Z form :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
