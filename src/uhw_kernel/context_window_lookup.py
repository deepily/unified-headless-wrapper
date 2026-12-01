"""Which row of the context windows table a persona reads: the one under the name its engine reports (row 149, ruling 4).

The table is the eight rows of the context exhaustion spec as amended on 2026-11-29: the retired fast Gemini model is
withdrawn (ruling 1) and Fable 5.2, High, is added on agy and jetski (ruling 3). Dependency-free.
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
    """Ensures: lowercase; a hyphen for each colon, equals sign or run of spaces (turn-end policy spec, row 57)."""
    return re.sub( r"[:=\s]+", "-", name.strip().lower() )


def build_table( rows=DEFAULT_ROWS ):
    return { ( engine, model ): ContextWindow( window, ceiling ) for engine, model, window, ceiling in rows }


def find_context_window( table, engine, reported_model ):
    """Requires: reported_model is the model name of the engine's first report after this launch, or None before it.
    Ensures: the row under the reported name, normalized; None before the first report and for a name with no row.
    The manifest's `model:` line is never consulted: it is what the engine is asked for, not what it runs."""
    if reported_model is None:
        return None
    return table.get( ( engine, normalize_model_name( reported_model ) ) )


def should_narrate_unknown_window( table, engine, reported_model ):
    """Ensures: True once the engine has reported a name and the name has no row (`pressure.window_unknown`);
    False before the first report, when there is no usage to measure either."""
    return reported_model is not None and find_context_window( table, engine, reported_model ) is None
