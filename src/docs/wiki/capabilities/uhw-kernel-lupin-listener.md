---
capability: uhw-kernel-lupin-listener
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.build_socket_address@c7f5457eb2
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener@70d0b5dc6d
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.__init__@c15f0dbeec
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.is_connected@831f7dfc02
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.authorization@e05768ff16
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run@634d07ce57
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.stop@0ff31202ae
---
# Lupin WebSocket listener

`uhw_kernel.lupin_listener` is the base WebSocket client under each persona socket. See [[uhw-kernel-persona-socket]] and [[uhw-kernel-lupin-link]].

- `build_socket_address` builds the WebSocket address of a listener's queue from the Lupin address and a session name.
- `BaseWebSocketListener` signs in, subscribes to events and sends each one to its callback.
- `run` connects, signs in and receives. It reconnects with exponential backoff, without a limit on attempts, and returns when `stop` is called.
- `stop` ends the listener and closes an open connection.
- `is_connected` says whether the socket is connected and signed in. `authorization` returns the last bearer token, or None before the first sign-in.
