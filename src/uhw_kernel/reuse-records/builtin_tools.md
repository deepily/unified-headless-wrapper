# Reuse records of the older functions of `builtin_tools`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `builtin_tools.build_instead`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: RELATED :: the row that holds the entry and the lookup that returns it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: RELATED :: use the entry in a refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: RELATED :: the row that holds the entry and the lookup that returns it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: RELATED :: use the entry in a refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not build an instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_splainer_definitions :: UNRELATED :: does not build an instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not build an instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.splain_me :: UNRELATED :: does not build an instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: rs-a9858f186a :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not build an instead entry
RULING unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: DISTINCT it builds the two-field instead entry that the tool rows carry :: reuse-receipt: d796025a37c42bfa :: search: rs-a9858f186a
REUSE-OUTCOME d796025a37c42bfa :: rs-a9858f186a :: WROTE_NEW returns a dict of lupin_tool and plain :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `builtin_tools.find_instead_entry`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: RELATED :: the row and the builder of the entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: RELATED :: matches an unknown call and may use the entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinRefused :: UNRELATED :: does not look up a tool's instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: RELATED :: the row and the builder of the entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity :: UNRELATED :: does not look up a tool's instead entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: rs-cbc15122dd :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.is_deploy_under_way :: UNRELATED :: does not look up a tool's instead entry
RULING unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: DISTINCT it looks up one tool row's instead entry by name :: reuse-receipt: 37a6bddc1177f97d :: search: rs-cbc15122dd
REUSE-OUTCOME 37a6bddc1177f97d :: rs-cbc15122dd :: WROTE_NEW returns ROWS name instead or None :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `builtin_tools.get_neutral_name`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: RELATED :: calls it and also maps arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.map_tool_call :: RELATED :: the adapter's delegate to map_tool_call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name :: RELATED :: helpers of the same table with another answer each
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate :: RELATED :: helpers of the same table with another answer each
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not give a tool's neutral name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: rs-4ebd47e6e4 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not give a tool's neutral name
RULING unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: DISTINCT it gives the neutral name of one tool, resolving a retired alias and hiding names the gate does not know :: reuse-receipt: dec313f98b72427d :: search: rs-4ebd47e6e4
REUSE-OUTCOME dec313f98b72427d :: rs-4ebd47e6e4 :: WROTE_NEW looks the canonical name up in ROWS and returns its neutral name or other :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `builtin_tools.map_tool_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.map_tool_call :: RELATED :: the adapter's one-line delegate to this function, so it holds no second copy
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: RELATED :: build the gate's shapes from a call, a step after this one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: RELATED :: it calls this for the name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: RELATED :: build the gate's shapes from a call, a step after this one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: RELATED :: reads the payload the name and arguments come from
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: UNRELATED :: does not map a tool call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: rs-f2ae44ddc3 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not map a tool call
RULING unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: DISTINCT it maps both a call's name and its argument keys, and the engine adapter's function of this name only calls it :: reuse-receipt: e6bf07985fdb14e5 :: search: rs-f2ae44ddc3
REUSE-OUTCOME e6bf07985fdb14e5 :: rs-f2ae44ddc3 :: WROTE_NEW returns the neutral tool and arguments, with the workspace as a shell call's folder :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```
