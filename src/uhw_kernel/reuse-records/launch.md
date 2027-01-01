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
