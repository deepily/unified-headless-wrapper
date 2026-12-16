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


NO_USAGE         = "no_usage"            # why a pressure reading is `unknown`; the status stays one of its four words
MODEL_UNREPORTED = "model_unreported"
WINDOW_UNKNOWN   = "window_unknown"

REASON_SENTENCES = {
    NO_USAGE         : "no turn has reported usage yet",
    MODEL_UNREPORTED : "the engine has not named its model yet (on AGY, at its first tool call)",
    WINDOW_UNKNOWN   : "no context window is on file for this model",
}


def build_unknown_pressure( reason, measured_at=None ):
    """
    Build the pressure reading of a persona whose context cannot be measured.

    Ensures:
        - Returns `{ ratio: None, status: unknown, reason, measured_at }`.

    Raises:
        - ValueError for a reason outside the three.
    """
    if reason not in REASON_SENTENCES: raise ValueError( f"an unknown reading's reason is one of {', '.join( REASON_SENTENCES )}, not {reason!r}" )
    return { "ratio": None, "status": "unknown", "reason": reason, "measured_at": measured_at }


def describe_pressure( pressure ):
    """Ensures: the status, and for an unknown reading `unknown: <sentence>`."""
    if pressure[ "status" ] != "unknown": return pressure[ "status" ]
    return f"unknown: {REASON_SENTENCES[ pressure[ 'reason' ] ]}"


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
