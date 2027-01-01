# Reuse records of the older functions of `gate_reader`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate_reader.GuardPool.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: RELATED :: the class it belongs to and its owner
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: RELATED :: the class it belongs to and its owner
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.api.SpawnBody :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not set up a guard pool
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: DISTINCT it sets up one guard pool's workers, name, report and semaphore :: reuse-receipt: a52cf504e794c2dd :: search: rs-492d4f2ba6
REUSE-OUTCOME a52cf504e794c2dd :: rs-492d4f2ba6 :: WROTE_NEW initialises the pool's four fields :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.GuardPool.run_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread :: RELATED :: sends a blocking request in a thread, with no pool or deadline bookkeeping
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not run a call under a pool's deadline
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: DISTINCT it runs a call on the pool's own daemon thread with a deadline and abandoned-worker count, which no other function does :: reuse-receipt: 3bd7b6bd3cb525ec :: search: rs-6ddcbc96c7
REUSE-OUTCOME 3bd7b6bd3cb525ec :: rs-6ddcbc96c7 :: WROTE_NEW returns the function's value or raises LateCall :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
