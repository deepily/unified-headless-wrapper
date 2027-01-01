# Reuse records of the older functions of `owed_set`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `owed_set.build_owed_address`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answers_request :: RELATED :: builds another route's request
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: UNRELATED :: does not build the owed set's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: rs-34b42d4e9b :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text :: UNRELATED :: does not build the owed set's address
RULING unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: DISTINCT it builds the owed-rows query address for one persona and refuses a blank key, which no other builder does :: reuse-receipt: 9c3dfb9eac9c6a0b :: search: rs-34b42d4e9b
REUSE-OUTCOME 9c3dfb9eac9c6a0b :: rs-34b42d4e9b :: WROTE_NEW returns the encoded address :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `owed_set.read_owed_rows`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply :: RELATED :: decodes JSON and returns None on failure, without this route's checks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_list :: RELATED :: reads a list under a key for another route, with other failure handling
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_key :: UNRELATED :: does not read owed rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: rs-844ca9d33c :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_price_key :: UNRELATED :: does not read owed rows
RULING unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: DISTINCT it parses the owed response into rows and has_more, refusing a malformed answer, which no other parser does :: reuse-receipt: bb146e31ef891db1 :: search: rs-844ca9d33c
REUSE-OUTCOME bb146e31ef891db1 :: rs-844ca9d33c :: WROTE_NEW returns rows and the flag or raises LupinRefused :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `owed_set.read_owed_set`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: RELATED :: the shared GET and POST sender, which returns parsed JSON and hides why there was no answer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinUnreachable :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: RELATED :: wraps it to return None on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinRefused :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_error_reply :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: UNRELATED :: does not fetch the owed set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: rs-95ee35a404 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: does not fetch the owed set
RULING unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: DISTINCT it fetches the owed set and tells refused from unreachable, which send_request folds into one no-answer result :: reuse-receipt: e8dcfab41d858dbc :: search: rs-95ee35a404
REUSE-OUTCOME e8dcfab41d858dbc :: rs-95ee35a404 :: WROTE_NEW returns rows and has_more or raises one of the two errors :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `owed_set.read_owed_set_or_none`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: RELATED :: it calls this and swallows its errors
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: RELATED :: choose or call such a reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.ask :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: RELATED :: choose or call such a reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinUnreachable :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not read the owed set or none
SEARCHED unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: rs-15078e65e0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not read the owed set or none
RULING unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: DISTINCT it gives the turn-end verdict the rows or None for every failure, which read_owed_set deliberately raises :: reuse-receipt: aaeac8511d01b453 :: search: rs-15078e65e0
REUSE-OUTCOME aaeac8511d01b453 :: rs-15078e65e0 :: WROTE_NEW returns the rows or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
