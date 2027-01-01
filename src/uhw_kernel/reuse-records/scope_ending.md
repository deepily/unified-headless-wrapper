# Reuse records of the older functions of `scope_ending`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `scope_ending.build_end_commands`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: RELATED :: Run these commands.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group_now :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: Run these commands.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.close :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line :: UNRELATED :: Session and process ending by signal, and unrelated work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: rs-8dfaf64368 :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: Session and process ending by signal, and unrelated work.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: DISTINCT It builds the kill and stop commands for a persona's scope, and no other symbol writes them. :: reuse-receipt: 2467201dde34502d :: search: rs-8dfaf64368
REUSE-OUTCOME 2467201dde34502d :: rs-8dfaf64368 :: WROTE_NEW the two commands that end a scope :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.build_scope_ended_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: RELATED :: Use it after ending a scope.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: RELATED :: Use it after ending a scope.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Other records and log lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: rs-1b2f79e958 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: Other records and log lines.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: DISTINCT It builds the payload of session.scope_ended and refuses an unknown place of finding. :: reuse-receipt: 2f4a3f660d3894af :: search: rs-1b2f79e958
REUSE-OUTCOME 2f4a3f660d3894af :: rs-1b2f79e958 :: WROTE_NEW the scope ended record :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.build_scope_name`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_scope_command :: RELATED :: Builds the launch command that places a worker in such a scope.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.get_row :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.correct_sender :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row :: UNRELATED :: Registry reads and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: rs-717b4e4633 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Registry reads and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: DISTINCT It spells the scope unit name of a persona from the shared prefix. :: reuse-receipt: bc743fa1331a04a0 :: search: rs-717b4e4633
REUSE-OUTCOME bc743fa1331a04a0 :: rs-717b4e4633 :: WROTE_NEW the name of a persona's memory scope :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.end_scopes_at_start`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: RELATED :: The same ending for one persona before its launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Host checks, frames and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: rs-a8e114530c :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: Host checks, frames and parsers.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: DISTINCT It ends the scope of each row not taken back at a start and stops at the first command with no status. :: reuse-receipt: af0eb0912c9750ce :: search: rs-a8e114530c
REUSE-OUTCOME af0eb0912c9750ce :: rs-a8e114530c :: WROTE_NEW the ending of scopes at a start :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.find_rows_not_taken_back`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: UNRELATED :: Start plans, job tables and provisioning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Start plans, job tables and provisioning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: Start plans, job tables and provisioning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: Start plans, job tables and provisioning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: rs-3644ea6588 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: Start plans, job tables and provisioning.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: DISTINCT It picks from the registry's ids those settled or waiting to resume, in registry order. :: reuse-receipt: 37e6be2e508ee639 :: search: rs-3644ea6588
REUSE-OUTCOME 37e6be2e508ee639 :: rs-3644ea6588 :: WROTE_NEW the rows whose scope a start ends :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.free_scope_before_launch`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: RELATED :: Calls it from the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: The same ending for all rows at a start.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: Launch, descriptor and service steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: rs-0688c3c982 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: Launch, descriptor and service steps.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: DISTINCT It frees a persona's scope name before a launch and builds the record when something was there. :: reuse-receipt: 1f8dc98103efdd7c :: search: rs-0688c3c982
REUSE-OUTCOME 1f8dc98103efdd7c :: rs-0688c3c982 :: WROTE_NEW the scope freed before a launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.free_scope_name`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: RELATED :: Supplies the two commands.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: RELATED :: Calls it before a launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: RELATED :: Runs each command.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_request :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.inbox.build_block :: UNRELATED :: Session stops, gate rules and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: rs-66b5477741 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Session stops, gate rules and requests.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: DISTINCT It kills and stops a persona's scope and answers whether the kill found one, which no other symbol does. :: reuse-receipt: e5dfac3666b5bd3e :: search: rs-66b5477741
REUSE-OUTCOME e5dfac3666b5bd3e :: rs-66b5477741 :: WROTE_NEW the freeing of a scope name :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `scope_ending.run_scope_command`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: RELATED :: Runs a command too, but captures output and sets the credential storage variables.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: Is handed this as its runner.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: RELATED :: Runs two commands through it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Deadline threads, host probes and session work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: UNRELATED :: Builds the rows for a start and runs no command.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait :: UNRELATED :: Waits for a process that another started.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process :: UNRELATED :: Deadline threads, host probes and session work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: UNRELATED :: Deadline threads, host probes and session work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice :: UNRELATED :: Deadline threads, host probes and session work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: Deadline threads, host probes and session work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: rs-febd2e4763 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Deadline threads, host probes and session work.
RULING unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: DISTINCT It runs a service manager command with every stream discarded and returns the status or None, a narrower contract than any candidate. :: reuse-receipt: c316a242c8c8877d :: search: rs-febd2e4763
REUSE-OUTCOME c316a242c8c8877d :: rs-febd2e4763 :: WROTE_NEW the silent scope command runner :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
