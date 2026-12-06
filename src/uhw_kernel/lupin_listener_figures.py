"""
Reconnect backoff constants for the lupin listener.

These four values are fixed module constants. No maximum-attempts cap is defined because the kernel retries indefinitely. Only `lupin_listener.py` imports this module, and only `lupin_compat.py` imports `lupin_listener.py`.
"""

RECONNECT_INITIAL_DELAY  = 1.0     # seconds
RECONNECT_MAX_DELAY      = 10.0    # seconds
RECONNECT_BACKOFF_FACTOR = 2.0

# Jitter is DOWNWARD ONLY: delay is drawn from [ (1-fraction)*base, base ]. Symmetric jitter could exceed RECONNECT_MAX_DELAY,
# and lupin's server-side all-clear settle deadline is derived from that cap being a real ceiling.
RECONNECT_JITTER_FRACTION = 0.5
