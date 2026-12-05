"""
The reconnect figures of lupin's listener class (row 217 of "Outstanding actions", ruling 2), copied.

Copied from lupin `src/cosa/agents/utils/proxy_agents/base_config.py` at commit b5658619c1, the last commit to touch it. Only
the four reconnect figures are taken. Left out: the default host and port (the kernel's address is `kernel lupin url`), the
credential resolver (the kernel signs in from `~/.lupin/config`, row 210) and RECONNECT_MAX_ATTEMPTS (the kernel never gives up).

They are constants and not settings (ruling 2). Nothing but `lupin_listener.py` imports them, and nothing but `lupin_compat.py`
imports that.
"""

RECONNECT_INITIAL_DELAY  = 1.0     # seconds
RECONNECT_MAX_DELAY      = 10.0    # seconds
RECONNECT_BACKOFF_FACTOR = 2.0

# Jitter is DOWNWARD ONLY: delay is drawn from [ (1-fraction)*base, base ]. Symmetric jitter could exceed RECONNECT_MAX_DELAY,
# and lupin's server-side all-clear settle deadline is derived from that cap being a real ceiling.
RECONNECT_JITTER_FRACTION = 0.5
