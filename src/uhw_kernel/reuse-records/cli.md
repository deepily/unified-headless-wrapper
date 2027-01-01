# Reuse records of the older functions of `cli`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `cli.build_refusal_line`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.cli.print_refusal :: RELATED :: prints a server's refusal document, not an exception from the command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceRefused :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.__main__.StartEnded :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: RELATED :: words a gate refusal for an engine
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.announce :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not build a command's refusal line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: rs-6b1590c945 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: does not build a command's refusal line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line :: DISTINCT it words a command's missing-thing refusal as one line with the refused exit code :: reuse-receipt: 21db96149927ba3c :: search: rs-6b1590c945
REUSE-OUTCOME 21db96149927ba3c :: rs-6b1590c945 :: WROTE_NEW returns the lupin line and EXIT_REFUSED from an exception :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.force_job`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: RELATED :: the job run command that parses arguments and calls it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: RELATED :: force the run inside the kernel, the other side of the request
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: RELATED :: the other caller, sweep with apply
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: force the run inside the kernel, the other side of the request
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_job :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobUnknown :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not force a job from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: rs-25f543f16a :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: UNRELATED :: does not force a job from the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: DISTINCT it forces a job over the control socket, waits for its end and prints it, which job run and sweep apply share :: reuse-receipt: 6794e69bda0da4fa :: search: rs-25f543f16a
REUSE-OUTCOME 6794e69bda0da4fa :: rs-25f543f16a :: WROTE_NEW posts the run, maps the refusals and waits through wait_for_job :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.format_engine`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: RELATED :: builds the entries it formats
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: RELATED :: prints the rows this formats
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not format an engine entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not format an engine entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: does not format an engine entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_stalled :: UNRELATED :: does not format an engine entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: rs-fa2a167c13 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard :: UNRELATED :: does not format an engine entry
RULING unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: DISTINCT it formats one vetted engine entry as a command line row, and no other function does :: reuse-receipt: ef68cb658c38264e :: search: rs-fa2a167c13
REUSE-OUTCOME ef68cb658c38264e :: rs-fa2a167c13 :: WROTE_NEW returns engine, version, verdict, cause, time and running in columns :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.format_job`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: RELATED :: build job entries or status summaries as data, not text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: RELATED :: prints the rows this formats
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: RELATED :: build job entries or status summaries as data, not text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: RELATED :: build job entries or status summaries as data, not text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not format a job entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.list_due_jobs :: UNRELATED :: does not format a job entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: does not format a job entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: UNRELATED :: does not format a job entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not format a job entry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: rs-ab135c5d85 :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: UNRELATED :: does not format a job entry
RULING unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: DISTINCT it formats one job entry as a command line row, and no other function does :: reuse-receipt: 93ec628e50a87f70 :: search: rs-ab135c5d85
REUSE-OUTCOME 93ec628e50a87f70 :: rs-ab135c5d85 :: WROTE_NEW returns name, cadence, enabled, last run, result and detail :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.format_swept_row`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: RELATED :: build the row's data, not its text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: RELATED :: prints the rows this formats
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: RELATED :: build the row's data, not its text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.find_next_after :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not format a swept row for the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: rs-9fe35cd720 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not format a swept row for the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: DISTINCT it formats one dry-run sweep row as a command line line, and no other function does :: reuse-receipt: 55cf32b7f4b927c5 :: search: rs-9fe35cd720
REUSE-OUTCOME 55cf32b7f4b927c5 :: rs-9fe35cd720 :: WROTE_NEW returns reason, owner, bytes and the deleted names in columns :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.list_engines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: RELATED :: formats the lines it prints
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: RELATED :: build or read the vetted data behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: build or read the vetted data behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: build or read the vetted data behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: RELATED :: dispatcher and transport
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: RELATED :: dispatcher and transport
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not list engines on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: rs-222ec19655 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not list engines on the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: DISTINCT it is the engines command: one GET of /engines printed, which no other function does :: reuse-receipt: 3c21e079e78cc80a :: search: rs-222ec19655
REUSE-OUTCOME 3c21e079e78cc80a :: rs-222ec19655 :: WROTE_NEW reads options, calls the route and prints each entry through format_engine :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.list_jobs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: RELATED :: formats the lines it prints
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: RELATED :: build the job entries behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: RELATED :: build the job entries behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: RELATED :: build the job entries behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: RELATED :: build the job entries behind the route
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: RELATED :: dispatcher and transport
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: RELATED :: dispatcher and transport
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.cli.spawn_personas :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ConfigurationError.__init__ :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not list jobs on the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: rs-937fc3eb7d :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not list jobs on the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: DISTINCT it is the jobs command: one GET of /jobs printed, which no other function does :: reuse-receipt: 70aba0071f7e852a :: search: rs-937fc3eb7d
REUSE-OUTCOME 70aba0071f7e852a :: rs-937fc3eb7d :: WROTE_NEW reads options, calls the route and prints each job through format_job :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.respin_persona`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: do the re-spin inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: RELATED :: do the re-spin inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt :: RELATED :: serve the route it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.api.RespinBody :: RELATED :: serve the route it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.cli.UsageError :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_running :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.mint_persona_id :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: does not request a re-spin from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: rs-d57aef5ac5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not request a re-spin from the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: DISTINCT it is the respin command, which posts the re-spin request and prints the answer :: reuse-receipt: ef258248dfa3c1ae :: search: rs-d57aef5ac5
REUSE-OUTCOME ef258248dfa3c1ae :: rs-d57aef5ac5 :: WROTE_NEW sends the operator trigger and the now flag with a fresh key :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.run_job`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: RELATED :: holds the forcing and waiting this command calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: force or run the job inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: RELATED :: force or run the job inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: RELATED :: dispatcher
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_job :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: RELATED :: force or run the job inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not parse the job run command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: rs-dde0444ac9 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not parse the job run command
RULING unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: DISTINCT it parses the words of job run and hands the name to force_job, which holds the work :: reuse-receipt: 83110095578fd02f :: search: rs-dde0444ac9
REUSE-OUTCOME 83110095578fd02f :: rs-dde0444ac9 :: WROTE_NEW checks for run and one name and calls force_job :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.sweep_logs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: list and delete inside the kernel, the route's side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: RELATED :: list and delete inside the kernel, the route's side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: RELATED :: list and delete inside the kernel, the route's side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: RELATED :: holds the apply path it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: list and delete inside the kernel, the route's side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobAlreadyRunning :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.api.JobRunBody :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: RELATED :: transport
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not run the sweep from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: rs-bb2f487308 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not run the sweep from the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: DISTINCT it is the sweep command: a dry run by default and force_job on apply :: reuse-receipt: 768a0a4b7b45cc56 :: search: rs-bb2f487308
REUSE-OUTCOME 768a0a4b7b45cc56 :: rs-bb2f487308 :: WROTE_NEW posts the dry run and prints each row, or forces log.sweep :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.vet_engine`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: run the trial inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: RELATED :: run the trial inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: run the trial inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.api.VetBody :: RELATED :: the route's body and refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_engine :: RELATED :: the route's body and refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: run the trial inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: run the trial inside the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: UNRELATED :: does not force a trial from the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: rs-b0bd445d15 :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not force a trial from the command line
RULING unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: DISTINCT it is the vet command, which posts a forced trial and prints that it started :: reuse-receipt: 6b05db8e5ebb845a :: search: rs-b0bd445d15
REUSE-OUTCOME 6b05db8e5ebb845a :: rs-b0bd445d15 :: WROTE_NEW posts the engine and model and maps the refusals :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `cli.wait_for_job`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: RELATED :: a like poll loop for the gate answer in the hook, with its own retry rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: RELATED :: waits for all forced runs inside the kernel at shutdown
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not wait for a job to finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: rs-c01a94b475 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not wait for a job to finish
RULING unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: DISTINCT it polls the jobs route until one forced run stops running, which no other function does over the socket :: reuse-receipt: 54ebac0d369b4298 :: search: rs-c01a94b475
REUSE-OUTCOME 54ebac0d369b4298 :: rs-c01a94b475 :: WROTE_NEW returns the job's entry once not running, or None at the deadline :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
