---
capability: uhw-kernel-launch-box
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused@47f4a298ee
---
# The box in a persona's launch

`uhw_kernel.launch` can put a persona's engine inside the trust gate's box. The rest of the launch is in [[uhw-kernel-launch]].

- With `LaunchContext.box` set, `build_launch` launches the box's line. `engine_argv` stays the engine's own words, and the scope wraps the box's line.
- With no box, the context holds None and the launch is bare.
- `Launch.boxed` is true when the launch holds the box function.
- `LaunchRefused` is a launch refused before any process starts. It carries a reason word, a one-line sentence and the settings key at fault.
- The sentence has no double quote and is never blank.
- Any failure of the box function refuses the launch with the reason `box_refused`.
