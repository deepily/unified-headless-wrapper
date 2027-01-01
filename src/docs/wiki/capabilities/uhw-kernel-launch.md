---
capability: uhw-kernel-launch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.launch.Launch@7773065105
  - unified-headless-wrapper-builder:uhw_kernel.launch.LaunchContext@e8f4bbacab
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_launch@da7d21bd2e
  - unified-headless-wrapper-builder:uhw_kernel.launch.write_launch_files@c9995269d4
  - unified-headless-wrapper-builder:uhw_kernel.launch.render_launch_files@82e3d41d46
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_layers@5b1397fcf1
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_system_prompt@523635bccf
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_kernel_contract@2efa1f276f
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_agent_definition@b944a94af6
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_hooks_document@dfcb467ddf
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_mandates@7c0235afa0
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment@c340bbf7b2
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_format_rules_version@e241b07519
  - unified-headless-wrapper-builder:uhw_kernel.launch.read_launch_opening_seconds@ae4c486b85
---
# Persona launch

`uhw_kernel.launch` turns a filled manifest and a registry row into one persona's launch. It builds the engine command, the environment and the files; it starts nothing.

- `build_launch` returns a `Launch`: `engine_argv`, the scoped `command`, the environment and `files`. It refuses a snap-installed engine binary and an engine or mode the adapter does not launch. With a box in the context it launches the box's line; see [[uhw-kernel-launch-box]]. With a render function, it hands it the files before the box's line is built.
- `Launch` holds those four fields and the box function; `boxed` is true when it has one.
- `LaunchContext` is what the kernel hands a launch beside the manifest and the row. It holds the gate's retry seconds and decision, the kernel's version word, the contract number and the zone name.
- It also holds the persona folder, the socket, the API address, the hook interpreter and the engine's memory row. It holds whether a scope can be made, the box function or None, and the render function or None.
- `write_launch_files` writes the kernel's own files whole, outside any worktree. `render_launch_files` first writes those inside the worktree by the checked render of [[uhw-kernel-rendered-places]], then the rest. A refused render writes none of the rest and raises `LaunchRefused` (`protected_folder_refused`).

## The prompt layers
- `build_layers` returns the four layer files: the kernel contract, the role's charter, the manifest's instructions and the format rules.
- `build_kernel_contract` fills the persona id, the role and the route for asking the human. It raises `KeyError` for a role outside the table.
- `build_system_prompt` joins the four layers in order, each stripped, with a trailing newline. `build_format_rules_version` returns the first eight hex digits of the format rules' SHA-256, which each turn logs.
- `build_agent_definition` builds `.agents/agents/<role>.md`: frontmatter naming the role and its tools, then the system prompt.
- `build_mandates` builds `AGENTS.md`: `CLAUDE.md` then `CLAUDE.local.md` from the worktree, whole, or empty when neither exists. It reads plain files only, following no link, and otherwise refuses the launch (`protected_folder_refused`).

## Hooks, environment and clock
- `build_hooks_document` builds `.agents/hooks.json`, which registers the shim as the pre-tool-use hook for every tool. Its limit is the shim's `render_hook_limit` for the retry seconds. The command is the interpreter and the shim file's full path, each quoted with `shlex.quote`.
- `build_spawn_environment` sets the persona id, sender id, engine, kernel socket and API address, with no API key. It adds the shim's five variables: the retry seconds, the decision when unreachable, the client build, the client contract number and the zone name. It adds the engine's runtime settings and, for every engine, the file-storage variables.
- `read_launch_opening_seconds` returns `kernel launch opening seconds`, the launch clock the session waits on.
