---
capability: uhw-kernel-control-api-holds
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.api.HoldBody@42432fc2c3
---
# Control API: a persona's hold

`uhw_kernel.api` serves the hold routes of a persona. Who may declare and lift a hold is decided in [[uhw-kernel-control-api-rules]]; the rest of the application is in [[uhw-kernel-control-api]].

- `HoldBody` is the body of `POST /personas/{id}/hold`. It holds a reason, a lifetime in seconds (900 unless given), what the persona awaits (`none` unless given) and the pairs the hold covers.
- `POST /personas/{id}/hold` stores the persona's own hold, stamped from the kernel's clock and capped. It writes one `turn_end.hold` record.
- The hold covers the owed set as it stands unless the request names what it covers. When the task store cannot be read and nothing is named, it covers nothing.
- `DELETE /personas/{id}/hold` lifts the hold. It writes one `turn_end.release` record when there was a hold.
- `KernelServices` carries `read_owed_rows`, which reads the owed set a hold covers by default; None reads nothing. It also carries `hold_maximum_seconds`, the cap on a declared hold.
- The message route does not touch an operator's hold itself. Only a person's own message lifts it: a `voice` message, and for a socket frame one sent `human_to_ai`. Delivery (`PersonaHost.deliver`) makes that check; a `dm`, `answer`, `broadcast` or `kernel` message never lifts it.
