"""
launch_environment.py: the runtime settings an engine is launched with, beside its memory cap.

Rulings of 2026-11-23 (rows 122, 22 and 61 of "Outstanding actions", decisions 7 and 8; recorded under D60, host
capacity, whose parts 5 and 6 are amended):
  7   the heap setting is withdrawn for `agy`, a Go program with no heap to limit; it is kept, optional, for Jetski
      until Jetski is read
  8   the relaunch variable has the same treatment: no longer sent to `agy`, kept for Jetski until Jetski is read

Ruling 16 of 2026-11-23 (rows 124 and 125): the refusal's reason is worded to be true of every engine it is said to.

It replaces `engine_environment` in the host-capacity spec's Section 10. Dependency-free but for the tables module of
the turn-end policy spec. `memory_table` is what `load_memory` returns: { engine: EngineMemory }.
"""
from uhw_kernel.config.configuration_tables import ConfigurationError, build_memory_key

HEAP_ENGINES = ( "jetski", )            # the engines that may carry `kernel memory <engine> heap mebibytes`
HEAP_KEY_REFUSAL = "withdrawn: the heap setting is read for jetski only"   # true of `agy` (no heap) and of `claude` (a heap, no setting sent)

def check_heap_keys( memory_table ):
    """
    Raises: ConfigurationError, naming the key, when an engine outside HEAP_ENGINES carries a heap key:
            a withdrawn key is refused as an unknown one is, so it cannot stand in a file as protection that is not there
    """
    for engine, memory in memory_table.items():
        if memory.heap_mebibytes is not None and engine not in HEAP_ENGINES:
            raise ConfigurationError( build_memory_key( engine, "heap mebibytes" ), HEAP_KEY_REFUSAL )

def build_launch_environment( engine, memory ):
    """
    Ensures: the environment variables added to the engine's launch: the relaunch switch and the heap limit together
             for an engine in HEAP_ENGINES whose row carries a heap, and nothing for every other engine,
             whose one memory bound is the cap on its control group
    """
    if engine in HEAP_ENGINES and memory.heap_mebibytes:
        return { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": f"--max-old-space-size={memory.heap_mebibytes}" }
    return {}
