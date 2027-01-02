# Reuse records of the older functions of `engine_account_host`

## `engine_account_host.apply_overage_setting`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: rs-1657274c5b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not write the engine's credit switches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: rs-1657274c5b :: unified-headless-wrapper-builder:uhw_kernel.cli.watch_persona :: UNRELATED :: does not write the engine's credit switches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: rs-1657274c5b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not write the engine's credit switches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: rs-1657274c5b :: unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings :: UNRELATED :: does not write the engine's credit switches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: rs-1657274c5b :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not write the engine's credit switches
RULING unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: DISTINCT it is the one function that sets both credit switches in the engine's settings files to the overage word :: reuse-receipt: excluded :: search: rs-1657274c5b
REUSE-OUTCOME excluded :: rs-1657274c5b :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting names OSError in its docstring; the body is unchanged :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```

## `engine_account_host.make_shared_hook_file`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: RELATED :: its caller, which records the fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: RELATED :: it calls this for the file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_entry :: RELATED :: reads what stands at a name in an open folder; this uses lstat on a path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.find_kind_words :: RELATED :: words a non-plain entry in general terms
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.memento_files.write_mirror_record :: UNRELATED :: does not make the machine-wide hook file or folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not make the machine-wide hook file or folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: UNRELATED :: does not make the machine-wide hook file or folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: rs-a8948d4738 :: unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: UNRELATED :: does not make the machine-wide hook file or folders
RULING unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: DISTINCT it makes the shared hook file and the projects and tmux folders where absent and words the fault, which no other function does :: reuse-receipt: ee235d941d08f73d :: search: rs-a8948d4738
REUSE-OUTCOME ee235d941d08f73d :: rs-a8948d4738 :: WROTE_NEW makes the tmux folder too, and its docstring names it :: bbacdbaa-f78f-48b6-b077-7e22f9530b83#diff
```
