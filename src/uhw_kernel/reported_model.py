"""Which model name a session holds: the one of the engine's first report after a launch, read once (row 153, ruling 1;
row 155; row 158).

A later report naming another model does not change the name held, so it does not change the row of the context windows
table the session reads; the kernel writes one `session.model_changed` record for each other name in a launch and
narrates nothing. A name in angle brackets (`<synthetic>`) is one an engine writes on messages it composes itself: it is
no model and is passed over.

Two names exist for a session's model (row 155). The asked-for name is the manifest's `model:` line, known before the
launch; it is what `session.spawned` holds as `model_requested` and what every field named `model` holds. The reported
name is the engine's own, read here; the kernel writes it once for each launch as `session.model_reported` and keeps it
on the registry row as `reported_model`. An engine's opening frame echoes the asked-for name as the launch spelled it,
so it is not a report.

Which of an engine's writings is its report is asked of `is_report`, which is closed on both sides (row 158): an engine
`REPORT_SOURCES` does not hold, or a source `SOURCES` does not hold, is refused with a ValueError naming the word, so a
misspelling fails the first test that meets it and never passes every report over in silence. Dependency-free.
"""
import collections
import re

MODEL_REPORTED = "session.model_reported"
MODEL_CHANGED  = "session.model_changed"
LEVELS         = { MODEL_REPORTED: "info", MODEL_CHANGED: "notice" }      # the console's levels; neither is narrated

# The places a model name can be read, closed; and the one of them in which each engine gives its own name for the
# model. Nothing else is passed to read_report.
SOURCES        = ( "opening_frame", "hook_payload", "reply" )
REPORT_SOURCES = { "agy": "hook_payload", "jetski": "hook_payload", "claude": "reply" }

ModelReading = collections.namedtuple( "ModelReading", "model other_names" )
ModelReading.__doc__ = "model: the name held, None from the launch until the first report. other_names: later names already recorded."


def normalize_model_name( name ):
    """Ensures: lowercase; a hyphen for each colon, equals sign or run of spaces (turn-end policy spec, row 57)."""
    return re.sub( r"[:=\s]+", "-", name.strip().lower() )


def is_placeholder_name( name ):
    """Ensures: True for a name wholly in angle brackets, which names no model."""
    name = name.strip()
    return len( name ) >= 2 and name.startswith( "<" ) and name.endswith( ">" )


def is_report( engine, source ):
    """Requires: engine is one REPORT_SOURCES holds; source is one of SOURCES, where the model name was read.
    Ensures: True only for the one source in which that engine gives its own name. An opening frame is never a report.
    Raises: ValueError naming the word, for an engine or a source outside the two tables."""
    if not isinstance( engine, str ) or engine not in REPORT_SOURCES:
        raise ValueError( f"unknown engine {engine!r}: is_report knows {', '.join( sorted( REPORT_SOURCES ) )}" )
    if not isinstance( source, str ) or source not in SOURCES:
        raise ValueError( f"unknown source {source!r}: is_report knows {', '.join( SOURCES )}" )
    return REPORT_SOURCES[ engine ] == source


def begin_launch():
    """Ensures: the reading of a launch that has reported nothing. A respawn begins again here."""
    return ModelReading( None, frozenset() )


def read_report( reading, reported_model ):
    """Requires: reported_model is the model name one engine report carries, or None when it carries none.
    Ensures: ( reading, record ). The first name reported is held for the launch and returns one record,
    ( MODEL_REPORTED, { "model" } ). A later report naming another model leaves the name held as it was and returns one
    record, ( MODEL_CHANGED, { "from", "to" } ), the first time that name is seen; record is None otherwise. Nothing
    here is narrated."""
    if reported_model is None or not reported_model.strip() or is_placeholder_name( reported_model ):
        return reading, None
    name = normalize_model_name( reported_model )
    if reading.model is None:
        return ModelReading( name, reading.other_names ), ( MODEL_REPORTED, { "model": name } )
    if name == reading.model or name in reading.other_names:
        return reading, None
    return ModelReading( reading.model, reading.other_names | { name } ), ( MODEL_CHANGED, { "from": reading.model, "to": name } )
