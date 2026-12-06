"""
Runtime environment settings an engine is launched with, beside its memory cap.

Heap and relaunch settings apply only to engines in `HEAP_ENGINES` (currently `jetski`). Refusal messages are worded to be true of every engine they apply to. Depends only on `uhw_kernel.config.configuration_tables`. `memory_table` is the `{ engine: EngineMemory }` mapping returned by `load_memory`.
"""
from uhw_kernel.config.configuration_tables import ConfigurationError, build_memory_key

HEAP_ENGINES = ( "jetski", )            # the engines that may carry `kernel memory <engine> heap mebibytes`
HEAP_KEY_REFUSAL = "withdrawn: the heap setting is read for jetski only"   # true of `agy` (no heap) and of `claude` (a heap, no setting sent)

def check_heap_keys( memory_table ):
    """
    Reject heap keys on engines outside `HEAP_ENGINES`.

    A withdrawn heap key is refused like an unknown key. This prevents it from remaining in a configuration file as nonexistent protection.

    Raises:
        - ConfigurationError naming the key when an engine outside `HEAP_ENGINES` sets `heap_mebibytes`.
    """
    for engine, memory in memory_table.items():
        if memory.heap_mebibytes is not None and engine not in HEAP_ENGINES:
            raise ConfigurationError( build_memory_key( engine, "heap mebibytes" ), HEAP_KEY_REFUSAL )

def build_launch_environment( engine, memory ):
    """
    Return extra environment variables for an engine launch.

    Ensures:
        - returns the relaunch switch and heap limit together when `engine` is in `HEAP_ENGINES` and `memory.heap_mebibytes` is set
        - returns an empty dictionary for all other engines, whose sole memory bound is the control group cap

    Raises:
        - nothing
    """
    if engine in HEAP_ENGINES and memory.heap_mebibytes:
        return { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": f"--max-old-space-size={memory.heap_mebibytes}" }
    return {}
