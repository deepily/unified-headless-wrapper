"""
The boundary module: the one file through which the kernel does what it would otherwise import from lupin
(Phase 1 spec, Section 3; D45). Standard library only, and no import from lupin.

In phase 4 it holds the listener's prefix alone, which the socket's path is built from (Section E, E1).
The dismissal's two calls, a persona's voice released and its tasks reassigned, are not built here: they leave
phase 4 with the dismissal's other pieces (Phase 1 spec, amendment of 2026-12-02, row 216, ruling 7).
Naming-1's allow-list names this file and this constant, and no other place may write the prefix.
"""

LISTENER_PREFIX = "cc-listener-"
