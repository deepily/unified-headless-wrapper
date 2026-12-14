"""
The trust gate: reads what a command line does, for the kernel's tool gate, and builds the box an engine runs in.

It imports nothing from `uhw_kernel` and nothing from lupin (TG-Decision-2); `tests/test_import_census.py` proves it.
Its side of the reader contract, `trust-gate.contract-1`, is in `contract.py`.
"""
