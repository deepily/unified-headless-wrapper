"""
The boundary module: the one file through which the kernel does what it would otherwise import from lupin
(Phase 1 spec, Section 3; D45). Standard library only, and no import from lupin.

In phase 4 it holds the listener's prefix, which the socket's path is built from (Section E, E1), and it is the one file that
imports the copy of lupin's listener class and its reconnect figures (row 217, ruling 1; `lupin_listener.py`,
`lupin_listener_figures.py`): the persona socket takes them from here. At the relocation the two copies are deleted and this file
imports lupin's originals.
The dismissal's two calls, a persona's voice released and its tasks reassigned, are not built here: they leave
phase 4 with the dismissal's other pieces (Phase 1 spec, amendment of 2026-12-02, row 216, ruling 7).
Naming-1's allow-list names this file and this constant, and no other place may write the prefix.
"""

LISTENER_PREFIX = "cc-listener-"

from uhw_kernel.lupin_listener import BaseWebSocketListener                           # noqa: E402,F401
from uhw_kernel.lupin_listener_figures import RECONNECT_JITTER_FRACTION               # noqa: E402,F401
