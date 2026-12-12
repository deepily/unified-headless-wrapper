---
capability: uhw-kernel-launch
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.launch.Launch@78abe8a8c8
  - unified-headless-wrapper-builder:uhw_kernel.launch.LaunchContext@3e35cd0b83
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_launch@28aabec2e3
  - unified-headless-wrapper-builder:uhw_kernel.launch.write_launch_files@5c7b9ed39f
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_layers@a8436b9d67
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_system_prompt@08ed78a477
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_kernel_contract@50c58778f7
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_agent_definition@b2e7d6171a
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_hooks_document@da5dd6cb4a
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_mandates@1938a35662
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment@3e343c84cd
  - unified-headless-wrapper-builder:uhw_kernel.launch.build_format_rules_version@cb9b92a490
  - unified-headless-wrapper-builder:uhw_kernel.launch.read_launch_opening_seconds@60ad0158e7
---
# Persona launch

`uhw_kernel.launch` turns a filled manifest and a registry row into one persona's launch. It builds the engine command, the environment and the files; it starts nothing.

- `build_launch` returns a `Launch`: `engine_argv`, the scoped `command`, the environment and `files`. It refuses a snap-installed engine binary and an engine or mode the adapter does not launch.
- `Launch` holds those four fields. `files` maps a full path to its text. `LaunchContext` is what the kernel hands a launch beside the manifest and the row. It also holds the gate's retry seconds, its decision when unreachable, the kernel's version word, the contract number and the application's zone name.
- It holds the persona folder, the socket, the API address and the hook interpreter. It also holds the engine's memory row and whether a scope can be made.
- `write_launch_files` writes each file whole to a temporary sibling and renames it over the old copy, so a respawn takes effect.

## The prompt layers
- `build_layers` returns the four layer files: the kernel contract, the role's charter, the manifest's instructions and the format rules.
- `build_kernel_contract` fills the persona id, the role and the route for asking the human. It raises `KeyError` for a role outside the table.
- `build_system_prompt` joins the four layers in order, each stripped, with a trailing newline.
- `build_format_rules_version` returns the first eight hex digits of the format rules' SHA-256, which each turn logs.
- `build_agent_definition` builds `.agents/agents/<role>.md`: frontmatter naming the role and its tools, then the system prompt.
- `build_mandates` builds `AGENTS.md`: `CLAUDE.md` then `CLAUDE.local.md` from the worktree, whole, or empty when neither exists.

## Hooks, environment and clock
- `build_hooks_document` builds `.agents/hooks.json`, which registers the shim as the pre-tool-use hook for every tool. Its limit is the shim's `render_hook_limit` for the retry seconds. The command is the interpreter and the shim file's full path, each quoted with `shlex.quote`.
- `build_spawn_environment` sets the persona id, sender id, engine, kernel socket and API address, with no API key. It adds the shim's five variables: the retry seconds, the decision when unreachable, the client build, the client contract number and the zone name. It adds the engine's runtime settings.
- `read_launch_opening_seconds` returns `kernel launch opening seconds`, the launch clock the session waits on.
