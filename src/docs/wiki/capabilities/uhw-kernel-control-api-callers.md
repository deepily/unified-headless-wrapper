---
capability: uhw-kernel-control-api-callers
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.control_api.PeerAddress@1967eac383
  - unified-headless-wrapper-builder:uhw_kernel.control_api.PeerProtocol@427adc2a79
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_persona_of_cgroup@c2e4526559
  - unified-headless-wrapper-builder:uhw_kernel.control_api.read_cgroup@0e934c59a2
  - unified-headless-wrapper-builder:uhw_kernel.control_api.Caller@ff2a3c9e6f
  - unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller@234468f2e2
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_operator@4aa5339941
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_self_or_operator@60788896fe
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller@8130137003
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
