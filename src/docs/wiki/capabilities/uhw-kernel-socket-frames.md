---
capability: uhw-kernel-socket-frames
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind@89e7740860
  - unified-headless-wrapper-builder:uhw_kernel.socket_frames.takes_frame@36895b38b2
  - unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind@c230913130
---
# Which frames of a persona's socket are handled

`uhw_kernel.socket_frames` is the one filter of a persona's inbound socket. A frame it gives no kind is ignored without a log record.

- `read_frame_kind` names the kind of a handled frame, or None.
- `takes_frame` says whether a frame has a kind.
- `name_frame_kind` names the kind a frame is counted under, passed-over frames included.
