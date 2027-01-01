# Reuse records of the older functions of `launch`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `launch.Launch.boxed`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.launch.Launch :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_scope_command :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not say whether a launch is boxed
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: rs-8cb7fe2cea :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not say whether a launch is boxed
RULING unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: DISTINCT it says whether a launch holds the box's line, which no other member says :: reuse-receipt: 23b7e9ab333e5127 :: search: rs-8cb7fe2cea
REUSE-OUTCOME 23b7e9ab333e5127 :: rs-8cb7fe2cea :: WROTE_NEW returns True when box is set :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `launch.LaunchRefused.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_sentence :: RELATED :: clean a line of text for other uses, without this quote rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: RELATED :: clean a line of text for other uses, without this quote rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_permission_sentence :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.is_named :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_message :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.read_report :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not initialise a refused launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: rs-a55ba9dca0 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: does not initialise a refused launch
RULING unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: DISTINCT it makes the refused launch's sentence one quote-free non-empty line and keeps the reason word and key :: reuse-receipt: 6604b1b3bb80a1de :: search: rs-a55ba9dca0
REUSE-OUTCOME 6604b1b3bb80a1de :: rs-a55ba9dca0 :: WROTE_NEW stores the three fields :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
