---
capability: uhw-kernel-inbox-queue
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox@cfb0297748
---
# Persona inbox queue

`uhw_kernel.inbox.Inbox` is one persona's in-memory queue over its ledger. The envelope grammar and the ledger are in [[uhw-kernel-inbox]].

- `receive` records and queues one inbound message, from `live` or `pull`. A seen or already queued id writes `inbox.duplicate` and returns False; otherwise it writes `inbox.received` and returns True.
- Urgent messages queue ahead of non-urgent ones and behind earlier urgent ones.
- `take_envelope` drains the queue and renders one envelope. The session writes it to the engine, then calls `acknowledge`. If the write fails, `requeue` puts the messages back at the head in order.
- `acknowledge` records the messages in the ledger and writes an `inbox.written` record for each.
- `discard` takes one queued message off unwritten, so a message recorded `inbox.undelivered` is not also delivered later.
- `catch_up` runs on every connect of the persona's socket. It pulls the owed answers, and the direct messages after the cursor. On a first run it only seeds the cursor. It returns the number queued.
- `rebuild_ledger` loads the ledger, and writes `inbox.rebuilt` when it had to be rebuilt from the log.
