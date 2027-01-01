# Reuse records of the older functions of `context_window_lookup`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `context_window_lookup.build_unknown_pressure`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: RELATED :: produces the measured readings and uses this shape for the rest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row :: UNRELATED :: does not build an unknown pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.check_reason :: RELATED :: checks another reason list
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.session.Session.report_model :: UNRELATED :: does not build an unknown pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not build an unknown pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: does not build an unknown pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: UNRELATED :: does not build an unknown pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: rs-58450201ad :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not build an unknown pressure reading
RULING unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: DISTINCT it builds the unknown-status pressure reading and refuses an unknown reason :: reuse-receipt: 1d3b9c5b98f39270 :: search: rs-58450201ad
REUSE-OUTCOME 1d3b9c5b98f39270 :: rs-58450201ad :: WROTE_NEW returns ratio None, status unknown, reason and time :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `context_window_lookup.describe_pressure`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure :: RELATED :: builds the reading it words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.cli.format_row :: RELATED :: formats a persona row, which shows a context status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.capacity.HostPressure :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.capacity.get_memory_status :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.should_narrate_unknown_window :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.cli.flatten_status :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_context_window :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not word a pressure reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: rs-cedcc08b44 :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row_of :: UNRELATED :: does not word a pressure reading
RULING unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure :: DISTINCT it words a pressure reading as its status, with the sentence for an unknown one :: reuse-receipt: 5114480794d104c5 :: search: rs-cedcc08b44
REUSE-OUTCOME 5114480794d104c5 :: rs-cedcc08b44 :: WROTE_NEW returns the status or unknown with the reason's sentence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
