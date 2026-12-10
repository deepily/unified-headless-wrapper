"""
Look up a persona's context window row from the model name its engine reports.

The default table defines eight engine and model rows. Lookups go through `config.configuration_tables.get_context_window`.
"""
import collections

from uhw_kernel.config.configuration_tables import get_context_window

ContextWindow = collections.namedtuple( "ContextWindow", "window_tokens ceiling_tokens" )

DEFAULT_ROWS = (
    ( "agy",    "fable-5.1-high",   1000000, 256000 ),
    ( "agy",    "fable-5.2-high",   1000000, 256000 ),
    ( "agy",    "opus-5.5-high",    1000000, 256000 ),
    ( "jetski", "fable-5.1-high",   1000000, 256000 ),
    ( "jetski", "fable-5.2-high",   1000000, 256000 ),
    ( "jetski", "opus-5.5-high",    1000000, 256000 ),
    ( "claude", "claude-fable-5-1", 1000000, 987000 ),
    ( "claude", "claude-opus-5-5",  1000000, 987000 ),
)


def build_table( rows=DEFAULT_ROWS ):
    """
    Build a lookup dictionary mapping (engine, model) pairs to ContextWindow values.

    Requires:
        - Each item in rows unpacks into (engine, model, window, ceiling).

    Ensures:
        - Returns a dict mapping (engine, model) to ContextWindow(window, ceiling).

    Raises:
        - nothing
    """
    return { ( engine, model ): ContextWindow( window, ceiling ) for engine, model, window, ceiling in rows }


def should_narrate_unknown_window( table, engine, reported_model ):
    """
    Return whether to narrate `pressure.window_unknown` for a reported model.

    Ensures:
        - Returns True when `reported_model` is set and has no row in `table`.
        - Returns False before the first report, when there is no usage to measure.

    Raises:
        - nothing
    """
    return reported_model is not None and get_context_window( table, engine, reported_model ) is None
