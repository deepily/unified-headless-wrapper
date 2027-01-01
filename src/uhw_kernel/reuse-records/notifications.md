# Reuse records of the older functions of `notifications`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `notifications.is_broadcast_only`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.take_envelope :: UNRELATED :: does not test an envelope for broadcasts only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not test an envelope for broadcasts only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: does not test an envelope for broadcasts only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.voice_out :: RELATED :: takes the flag it computes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: does not test an envelope for broadcasts only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: rs-41f10b3f65 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: does not test an envelope for broadcasts only
RULING unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only :: DISTINCT it tells whether an envelope holds broadcasts only, which no other function does :: reuse-receipt: d3ee1c283ba9db68 :: search: rs-41f10b3f65
REUSE-OUTCOME d3ee1c283ba9db68 :: rs-41f10b3f65 :: WROTE_NEW returns True for a non-empty all-broadcast list :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
