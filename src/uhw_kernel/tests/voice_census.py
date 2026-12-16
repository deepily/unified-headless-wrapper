"""
Voice-5's census: every `voice.result` a run wrote, read back from its log folders.

The voice-out spec's Section 8 names fifteen fields, and the broadcasts spec's Section 6 adds `broadcast_only`.
Each record carries those seventeen and no other.
Each engine that detail 14 names needs at least one record.
Each folder's records equal its result frames, less interrupted turns and less the result frames of refused launches.
An interrupted turn gets no `voice.result`, which row 225 leaves unruled.
A refused launch has no turn and gets none either (row 282, question 4).
Its result frame is one that no opening frame of its launch precedes.
A launch begins at its `session.spawned` record.
Each run registers its log folders with `register_stop_run`.
`list_stop_run_logs` reads them back, so a failure names its run.
The fakes' half runs in the unit tier; the real engine's half reads the stop's test VM runs.
This module is a test helper: the kernel has one builder of the record and does not call this.
"""
import json
from dataclasses import dataclass
from pathlib import Path

from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.lifecycle import count_expected_voice_results
from uhw_kernel.watch import read_records

# The voice-out spec, Section 8, in its order, then the broadcasts spec's field and the log spec's `spoken_sha256`; copied from the specs, not from the builder, so the check is independent.
VOICE_RESULT_FIELDS = ( "engine", "model", "persona_id", "format_rules_version", "inbox_rider", "spoken_lines", "spoken_sentences",
                        "spoken_chars", "spoken_sha256", "abstract_chars", "document_mode", "document_path", "abstract_spilled", "needs_repair",
                        "repair_reasons", "payload_bytes", "broadcast_only" )
FAKE_ENGINES        = ( "fake_engine", "scripted_engine" )   # detail 14: the fakes of the tests, by script name
REAL_ENGINES        = ( "agy", )                             # detail 14: the real engine of Phase 1


@dataclass( frozen=True )
class StopRun:
    """One registered run: its name, its engine, and its log folders."""
    run         : str
    engine      : str
    log_folders : tuple


@dataclass( frozen=True )
class VoiceCensus:
    """One log folder's result frames, interrupted and refused frames, and voice records."""
    result_frames      : int
    interrupted_frames : int
    voice_results      : tuple
    refused_frames     : int = 0


def register_stop_run( register_path, run, engine, log_folders ):
    """
    Append one run and its log folders to the register file.

    Requires:
        - register_path is a writable file path; its folder exists.
        - run is a non-empty name unique to the run; engine is one of `FAKE_ENGINES` or `REAL_ENGINES`.
        - log_folders is a sequence of persona log folder paths.

    Ensures:
        - one JSON line `{ run, engine, log_folders }` is appended to the register.

    Raises:
        - ValueError when engine is not named by detail 14.
        - OSError when the register cannot be written.
    """
    if engine not in FAKE_ENGINES + REAL_ENGINES: raise ValueError( f"engine {engine!r} is not one detail 14 names" )
    line = { "run": run, "engine": engine, "log_folders": [ str( folder ) for folder in log_folders ] }
    with open( register_path, "a", encoding="utf-8" ) as handle: handle.write( json.dumps( line ) + "\n" )


def list_stop_run_logs( register_path ):
    """
    Return every run registered in the register file, in registration order.

    Requires:
        - register_path is a file path, which need not exist.

    Ensures:
        - returns a list of `StopRun`, one per register line; an absent register gives an empty list.

    Raises:
        - json.JSONDecodeError when a line of the register is not JSON.
    """
    path = Path( register_path )
    if not path.exists(): return []
    runs = []
    for line in path.read_text( encoding="utf-8" ).splitlines():
        if not line.strip(): continue
        entry = json.loads( line )
        runs.append( StopRun( entry[ "run" ], entry[ "engine" ], tuple( entry[ "log_folders" ] ) ) )
    return runs


def is_interrupted_frame( frame ):
    """
    Tell whether a logged result frame is an interrupted turn's, by the adapter's own reading.

    Requires:
        - frame is the `raw` of an `engine.frame` record whose `event_kind` is `result`.

    Ensures:
        - returns True only when the adapter maps the frame to a result with status `interrupted`.

    Raises:
        - nothing
    """
    return any( event.kind == "result" and event.status == "interrupted" for event in adapter.parse_frame( frame ) )


def count_voice_census( log_folder ):
    """
    Read one log folder's segments and count its result frames and `voice.result` records.

    Requires:
        - log_folder is a folder of `*.jsonl` segments written by `SessionLog`.

    Ensures:
        - returns a `VoiceCensus` over every segment, oldest first.
        - a result frame read after a `session.spawned` record and before any opening (`init`) frame of that launch is counted
          in `refused_frames`, not in `interrupted_frames`; frames before the folder's first `session.spawned` count as opened,
          since a swept folder may begin inside a launch.

    Raises:
        - json.JSONDecodeError when a complete line is not JSON.
    """
    frames, interrupted, refused, results, opened = 0, 0, 0, [], True
    for record in read_records( Path( log_folder ), follow=False ):
        kind = record[ "kind" ]
        if kind == "voice.result": results.append( record[ "data" ] )
        elif kind == "session.spawned": opened = False                       # a launch begins; its opening frame is still to come
        elif kind == "engine.frame" and record[ "data" ].get( "event_kind" ) == "init": opened = True
        elif kind == "engine.frame" and record[ "data" ].get( "event_kind" ) == "result":
            frames += 1
            if not opened: refused += 1                                       # a refused launch's frame: no turn, no voice record
            elif is_interrupted_frame( record[ "data" ][ "raw" ] ): interrupted += 1
    return VoiceCensus( frames, interrupted, tuple( results ), refused )


def find_field_faults( record ):
    """
    Name the fields a `voice.result` record lacks or adds against the seventeen.

    Requires:
        - record is the `data` of one `voice.result` record.

    Ensures:
        - returns an empty string when the record's keys are exactly `VOICE_RESULT_FIELDS`.
        - otherwise returns one sentence naming the missing and the added fields.

    Raises:
        - nothing
    """
    missing = [ name for name in VOICE_RESULT_FIELDS if name not in record ]
    added   = sorted( name for name in record if name not in VOICE_RESULT_FIELDS )
    if not missing and not added: return ""
    return f"missing {missing}, added {added}"


def check_stop_runs( runs, engines ):
    """
    Check Voice-5 over registered runs and return one line per fault, each naming its run.

    Requires:
        - runs is a list of `StopRun`, as `list_stop_run_logs` returns.
        - engines is the engine names that must each have at least one record (`FAKE_ENGINES`, `REAL_ENGINES`, or both).

    Ensures:
        - one line for each record whose keys differ from the seventeen.
        - one line for each log folder whose records differ from its result frames less its interrupted frames and less its
          refused launches' result frames.
        - one line for each engine of `engines` with no record in any run.
        - returns an empty list when Voice-5 holds.

    Raises:
        - json.JSONDecodeError when a segment line is not JSON.
    """
    faults, counted = [], { engine: 0 for engine in engines }
    for run in runs:
        for folder in run.log_folders:
            census   = count_voice_census( folder )
            expected = count_expected_voice_results( census.result_frames, census.interrupted_frames, census.refused_frames )
            if len( census.voice_results ) != expected:
                faults.append( f"{run.run}: {folder} holds {len( census.voice_results )} voice.result for {census.result_frames} result frames, "
                               f"{census.interrupted_frames} interrupted, {census.refused_frames} of a refused launch; expected {expected}" )
            for index, record in enumerate( census.voice_results ):
                fault = find_field_faults( record )
                if fault: faults.append( f"{run.run}: {folder} voice.result {index + 1}: {fault}" )
            if run.engine in counted: counted[ run.engine ] += len( census.voice_results )
    for engine, count in counted.items():
        if count == 0: faults.append( f"no voice.result on the engine {engine} in any registered run" )
    return faults
