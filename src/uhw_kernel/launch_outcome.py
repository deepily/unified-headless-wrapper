"""A launch the engine refuses, a launch that stays silent, a turn that goes quiet, a launch not yet measured.

Rows 156 and 163 of "Outstanding actions", ruled 2026-11-29. Pure functions; the session task calls them.
The lines to a manager are not built here: `manager_advice.py` builds a new persona's and the quiet turn's, and
`deferred_wake.py` an existing persona's (row 163, ruling 5). Depends on `deferred_wake.py` for the two reasons.

What was measured (AGY 1.5.20, test VM, 2026-11-29): a launch under a model name the engine does not list writes no
opening frame, writes one `result` frame with `status: ERROR` and the reason in `error`, repeats the reason on
standard error, and ends by itself in under a second with exit code 1. A launch under a listed name writes its
opening frame in under a second, before any input. Every launch writes a warning line to standard error first.
"""
from uhw_kernel.deferred_wake import ENGINE_REFUSED, ENGINE_SILENT     # the reason on `spawn: { status: failed }` and on `session.resume_deferred`

STARTED = "started"     # the opening frame has arrived: the persona is ready
REFUSED = "refused"     # the process ended before it wrote an opening frame
SILENT  = "silent"      # the process wrote no opening frame within the launch clock; the kernel ends it
WAITING = "waiting"     # none of the three yet
OUTCOMES = ( STARTED, REFUSED, SILENT, WAITING )

LAUNCH_REFUSED      = "session.launch_refused"   # { exit_code, error, model_requested }
LAUNCH_SILENT       = "session.launch_silent"    # { waited_seconds, model_requested }
PRESSURE_UNMEASURED = "pressure.unmeasured"      # { turn_id }, once for each launch, info, narrated to no one

SENTENCE_LIMIT = 200
NO_SENTENCE    = "the engine gave no reason"
ERROR_PREFIX   = "error: "


def decide_launch_outcome( saw_opening_frame, exited, seconds_since_launch, opening_seconds ):
    """
    Requires: saw_opening_frame is True once the engine's opening frame (`init`) has been read;
              exited is True once the process has ended; opening_seconds is `kernel launch opening seconds`;
              the launch is not yet decided (`is_decided`): the first answer that is not WAITING stands, and the
              question is not asked of that launch again
    Ensures:  STARTED once the opening frame has arrived, whatever follows;
              REFUSED when the process ended without one, whatever else it wrote (a `result` frame included);
              SILENT when the clock has run out with the process alive and no opening frame;
              WAITING otherwise
    """
    if saw_opening_frame: return STARTED
    if exited: return REFUSED
    if seconds_since_launch >= opening_seconds: return SILENT
    return WAITING


def is_decided( outcome ):
    """
    Ensures: True for STARTED, REFUSED and SILENT. A decided launch keeps its outcome: asked again after the kernel
             has ended a silent process, `decide_launch_outcome` would answer REFUSED, so it is not asked again
    Raises:  ValueError for a word that is no outcome
    """
    if outcome not in OUTCOMES: raise ValueError( f"outcome is {', '.join( OUTCOMES[ :-1 ] )} or {OUTCOMES[ -1 ]}, not {outcome!r}" )
    return outcome != WAITING


def read_engine_sentence( result_error, standard_error_lines ):
    """
    Requires: result_error is the `error` of the `result` frame the engine wrote, or None;
              standard_error_lines are the lines of text the engine wrote to standard error, oldest first
    Ensures:  the engine's reason as one line: the result's `error` when it is text and not blank (an `error` that
              is not text is passed over); else the first line of standard error that opens `error: `, in either
              case, without that word; else the last line of standard error that is not blank; else NO_SENTENCE.
              Whitespace runs become one space; a double quote becomes a single one, since the sentence is quoted;
              cut at SENTENCE_LIMIT characters, the last three then dots
    """
    sentence = result_error.strip() if isinstance( result_error, str ) else ""
    if not sentence:
        lines   = [ line.strip() for line in standard_error_lines or [] if line.strip() ]
        errors  = [ line[ len( ERROR_PREFIX ): ] for line in lines if line.lower().startswith( ERROR_PREFIX ) ]
        sentence = errors[ 0 ] if errors else ( lines[ -1 ] if lines else "" )
    sentence = " ".join( sentence.split() ).replace( '"', "'" )
    if not sentence: return NO_SENTENCE
    if len( sentence ) > SENTENCE_LIMIT: sentence = sentence[ : SENTENCE_LIMIT - 3 ] + "..."
    return sentence


def get_reason( outcome ):
    """Ensures: the reason the registry row and the record carry, which is also the cause `deferred_wake.py` words."""
    if outcome == REFUSED: return ENGINE_REFUSED
    if outcome == SILENT:  return ENGINE_SILENT
    raise ValueError( f"outcome is {REFUSED} or {SILENT}, not {outcome!r}" )


def is_retried( outcome ):
    """Ensures: False for both. The kernel launches again only once the session's `allow_launch()` has been called."""
    get_reason( outcome )
    return False


def is_counted_as_crash( outcome ):
    """Ensures: False for both. Neither moves the crash guard's count."""
    get_reason( outcome )
    return False


def is_quiet_turn( busy, has_open_call, seconds_since_last_frame, held_turn_seconds, already_advised ):
    """
    Requires: busy is True in state `busy` only (never `awaiting_human`); has_open_call is True while a tool call
              is open, which the held-turn watch as first written covers; seconds_since_last_frame counts from the
              newest frame of any kind, or from the turn's start when the turn has had none
    Ensures:  True when the turn is busy, no tool call is open, nothing has come from the engine for
              `kernel watch held turn seconds`, and this turn has not been advised on. The advisory then states
              seconds_since_last_frame (`manager_advice.build_quiet_turn_advice`), and the record carries it as `age_seconds`
    """
    if not busy or has_open_call or already_advised: return False
    return seconds_since_last_frame >= held_turn_seconds


def is_unmeasured( turn_ended, usage_arrived, reported_model, already_recorded ):
    """
    Requires: reported_model is the row's `reported_model`, None until the engine's first report of this launch
    Ensures:  True once for each launch: at the end of the first turn in which usage arrived and no model name did.
              The launch is healthy; `pressure.unmeasured` is written and no one is told
    """
    return bool( turn_ended and usage_arrived and reported_model is None and not already_recorded )
