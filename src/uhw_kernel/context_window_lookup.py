"""
Look up a persona's context window row from the model name its engine reports.

The default table defines eight engine and model rows. This module is dependency-free.
"""
import collections
import re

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


def normalize_model_name( name ):
    """
    Normalize a model name to lowercase with hyphen separators.

    Requires:
        - name is a string

    Ensures:
        - leading and trailing whitespace is stripped
        - the result is lowercase
        - each run of colons, equals signs, or whitespace becomes a single hyphen

    Raises:
        - nothing
    """
    return re.sub( r"[:=\s]+", "-", name.strip().lower() )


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


def find_context_window( table, engine, reported_model ):
    """
    Look up the context window row for an engine and its reported model.

    The manifest `model:` line is never consulted. That field names the requested model, whereas this lookup uses the running model.

    Requires:
        - reported_model is the model name from the engine's first report after launch, or None before it.

    Ensures:
        - Returns the matching row for the engine and normalized model name.
        - Returns None when reported_model is None or no matching row exists.

    Raises:
        - nothing
    """
    if reported_model is None:
        return None
    return table.get( ( engine, normalize_model_name( reported_model ) ) )


def should_narrate_unknown_window( table, engine, reported_model ):
    """
    Return whether to narrate `pressure.window_unknown` for a reported model.

    Ensures:
        - Returns True when `reported_model` is set and has no row in `table`.
        - Returns False before the first report, when there is no usage to measure.

    Raises:
        - nothing
    """
    return reported_model is not None and find_context_window( table, engine, reported_model ) is None
