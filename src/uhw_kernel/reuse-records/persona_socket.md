# Reuse records of the older functions of `persona_socket`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `persona_socket.PersonaSockets.count_sockets`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: RELATED :: The host's method that reports these counts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_sockets :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.handle_event :: RELATED :: Fills the per-socket tally summed here.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._connect_and_listen :: UNRELATED :: Socket lifecycle and request senders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: rs-64f5864299 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._on_connected :: UNRELATED :: Socket lifecycle and request senders.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: DISTINCT It counts the held sockets, the connected ones and their frame kinds, and no other symbol tallies them. :: reuse-receipt: 5389bb20d1f71caf :: search: rs-64f5864299
REUSE-OUTCOME 5389bb20d1f71caf :: rs-64f5864299 :: WROTE_NEW the socket counts for status :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
