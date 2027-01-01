# Reuse records of the older functions of `socket_frames`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `socket_frames.name_frame_kind`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: RELATED :: The classifier it calls first.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.takes_frame :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.handle_event :: RELATED :: Tallies by this name.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.events.EngineEvent :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_scope_command :: UNRELATED :: Message builders and routing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: rs-29831da0ee :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message :: UNRELATED :: Message builders and routing.
RULING unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: DISTINCT It adds to read_frame_kind a counting name for frames that have no handled kind. :: reuse-receipt: c8a66edcc509cfaa :: search: rs-29831da0ee
REUSE-OUTCOME c8a66edcc509cfaa :: rs-29831da0ee :: WROTE_NEW the name a frame is counted under :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
