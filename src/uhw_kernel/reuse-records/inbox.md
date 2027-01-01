# Reuse records of the older functions of `inbox`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `inbox.Inbox.discard`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: UNRELATED :: does not discard a queued message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: UNRELATED :: does not discard a queued message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not discard a queued message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: rs-6cdbe581c0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not discard a queued message
RULING unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: DISTINCT it removes one queued message without acknowledging it, which no other inbox method does :: reuse-receipt: bb6baf44a6523c31 :: search: rs-6cdbe581c0
REUSE-OUTCOME bb6baf44a6523c31 :: rs-6cdbe581c0 :: WROTE_NEW filters the queue and says whether one was found :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
