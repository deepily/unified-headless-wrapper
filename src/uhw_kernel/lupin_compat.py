"""
Boundary module for kernel access to functionality otherwise imported from lupin.

Uses only the standard library and local copies, with no direct imports from lupin.
Defines `LISTENER_PREFIX` for socket paths; no other file may define this prefix.
Re-exports `BaseWebSocketListener` and `RECONNECT_JITTER_FRACTION` from local copies for the persona socket.
At relocation, those copies are removed and this module imports lupin's originals.
"""

LISTENER_PREFIX = "cc-listener-"

from uhw_kernel.lupin_listener import BaseWebSocketListener                           # noqa: E402,F401
from uhw_kernel.lupin_listener_figures import RECONNECT_JITTER_FRACTION               # noqa: E402,F401
