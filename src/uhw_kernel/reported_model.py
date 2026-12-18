"""
Track the engine-reported model name for a session launch.

A session holds the first model name an engine reports after launch. Later reports with a different name leave the held name and context window row unchanged. Each new later name emits one `session.model_changed` record and narrates nothing. Names in angle brackets, such as `<synthetic>`, are placeholders and are ignored.

Sessions track two model names: requested and reported. The requested name comes from the manifest's `model:` line, stored as `model_requested` on `session.spawned` and in every `model` field. The reported name comes from the engine, recorded once per launch as `session.model_reported` and stored as `reported_model` on the registry row. An opening frame echoes the requested name and is never a report.

The `is_report` function checks both `REPORT_SOURCES` and `SOURCES`, raising `ValueError` for unknown engines or sources. Names are normalized by `config.configuration_tables.normalize_model_name`.
"""
import collections

from uhw_kernel.config.configuration_tables import normalize_model_name

MODEL_REPORTED = "session.model_reported"
MODEL_CHANGED  = "session.model_changed"
LEVELS         = { MODEL_REPORTED: "info", MODEL_CHANGED: "notice" }      # the console's levels; neither is narrated

# The places a model name can be read, closed; and the one of them in which each engine gives its own name for the
# model. Nothing else is passed to read_report.
SOURCES        = ( "opening_frame", "hook_payload", "reply" )
REPORT_SOURCES = { "agy": "hook_payload", "jetski": "hook_payload", "claude": "reply" }

ModelReading = collections.namedtuple( "ModelReading", "model other_names" )
ModelReading.__doc__ = "model: the name held, None from the launch until the first report. other_names: later names already recorded."


def is_placeholder_name( name ):
    """Ensures: True for a name wholly in angle brackets, which names no model."""
    name = name.strip()
    return len( name ) >= 2 and name.startswith( "<" ) and name.endswith( ">" )


def is_report( engine, source ):
    """
    Return whether a source is where the engine reports its own model name.

    An opening frame is never a report.

    Requires:
        - engine is a known engine string.
        - source is a known source string where the model name was read.

    Ensures:
        - Returns True only for the single source where that engine gives its own name.

    Raises:
        - ValueError naming the invalid value when engine or source is unknown.
    """
    if not isinstance( engine, str ) or engine not in REPORT_SOURCES:
        raise ValueError( f"unknown engine {engine!r}: is_report knows {', '.join( sorted( REPORT_SOURCES ) )}" )
    if not isinstance( source, str ) or source not in SOURCES:
        raise ValueError( f"unknown source {source!r}: is_report knows {', '.join( SOURCES )}" )
    return REPORT_SOURCES[ engine ] == source


def begin_launch():
    """Ensures: the reading of a launch that has reported nothing. A respawn begins again here."""
    return ModelReading( None, frozenset() )


def read_report( reading, reported_model ):
    """
    Record a reported model name and emit any resulting model event.

    Nothing here is narrated.

    Requires:
        - reported_model is a model name from an engine report, or None.

    Ensures:
        - Returns (reading, record) with the updated reading and optional event record.
        - Blank, None, or placeholder names leave reading unchanged and return None as the record.
        - The first valid name is normalized, held for the launch, and returns (MODEL_REPORTED, {"model": name}).
        - A later unseen name leaves the held model unchanged and returns (MODEL_CHANGED, {"from": held, "to": name}).
        - Repeated names leave reading unchanged and return None as the record.

    Raises:
        - nothing
    """
    if reported_model is None or not reported_model.strip() or is_placeholder_name( reported_model ):
        return reading, None
    name = normalize_model_name( reported_model )
    if reading.model is None:
        return ModelReading( name, reading.other_names ), ( MODEL_REPORTED, { "model": name } )
    if name == reading.model or name in reading.other_names:
        return reading, None
    return ModelReading( reading.model, reading.other_names | { name } ), ( MODEL_CHANGED, { "from": reading.model, "to": name } )


def compare_with_request( asked, reported ):
    """
    Compare the model a launch asked for with the model the engine reported.

    Requires:
        - asked is the name the launch asked for; reported is the name the engine reported, or None or blank when it reported none.

    Ensures:
        - Both names are normalized by the one normalizer before they are compared; a placeholder name counts as no report.
        - Returns None when they are the same.
        - Returns `( asked, None )`, the asked name normalized, when the engine reported no usable name.
        - Returns `( asked, reported )`, both normalized, when they differ.

    Raises:
        - nothing
    """
    wanted = normalize_model_name( asked )
    if reported is None or not reported.strip() or is_placeholder_name( reported ): return ( wanted, None )
    named = normalize_model_name( reported )
    return None if named == wanted else ( wanted, named )
