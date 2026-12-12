---
capability: uhw-kernel-control-api-callers
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.control_api.PeerAddress@a3aae0d655
  - unified-headless-wrapper-builder:uhw_kernel.control_api.PeerProtocol@262cb7c4a1
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_persona_of_cgroup@dc3fa8e1c7
  - unified-headless-wrapper-builder:uhw_kernel.control_api.read_cgroup@fc6f1e64c8
  - unified-headless-wrapper-builder:uhw_kernel.control_api.Caller@494779a52f
  - unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller@440ad31c43
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_operator@b0ce8ffa46
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_self_or_operator@a83e1fb40e
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller@db68a2eb38
---
# Control API: who is calling

`uhw_kernel.control_api` identifies each caller of the kernel's socket. It is a different module from `uhw_kernel.api`, which builds the routes ([[uhw-kernel-control-api]]). See [[uhw-kernel-control-api-rules]] for the rest of `control_api`.

- `PeerProtocol` records each connection's user, process and cgroup in a `PeerAddress`. The cgroup is read once, when the connection opens.
- `read_cgroup` returns a process's cgroup text through `file_reading.read_text_file`, or `None` when it cannot be read.
- `find_persona_of_cgroup` returns the persona whose scope that text names, or `None`.
- `Caller` is the immutable record of a caller's kind (`persona` or `operator`), name, identity and contract version.
- `identify_caller` returns a persona witnessed by its cgroup, a persona asserted when the host cannot scope, or a declared operator.
- It raises `caller_unidentified` when the process is known but its cgroup is unreadable. An unknown caller is never the operator.
- `require_operator` raises `operator_only` for a persona.
- `require_self_or_operator` raises `not_your_persona` when a persona acts on another.
- `require_gate_caller` is the gate route's own caller check: the caller must be the persona the request body names. It refuses the operator. It also refuses an asserted persona where every safeguard is required.
