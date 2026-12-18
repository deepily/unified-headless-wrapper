"""
Classify engine launch outcomes, quiet turns, and unmeasured launches.

The session task calls these pure functions. Manager messages are built in
`manager_advice.py` for new personas and quiet turns, and in `deferred_wake.py` for
existing personas. Depends on `deferred_wake.py` for the two failure reasons. An
unlisted model writes no opening frame, emits an error `result` frame, repeats it on
standard error, and exits with code 1. A listed model writes its opening frame before
any input. Every launch writes a warning line to standard error first.
"""
from uhw_kernel.deferred_wake import ENGINE_REFUSED, ENGINE_SILENT, ENGINE_VETTING_FAILED, ENGINE_VETTING_UNFINISHED     # the reason on `spawn: { status: failed }` and on `session.resume_deferred`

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
    Decide the launch outcome for an undecided engine launch.

    Requires:
        - `saw_opening_frame` is True once the engine's opening `init` frame has been read.
        - `exited` is True once the process has ended.
        - `opening_seconds` is the kernel launch opening timeout in seconds.
        - The launch is not yet decided (`is_decided`).
        - The first non-waiting outcome stands, and the launch is not checked again.

    Ensures:
        - Returns the started outcome once the opening frame arrives, whatever follows.
        - Returns the refused outcome when the process ends without an opening frame, even after a `result` frame.
        - Returns the silent outcome when the timeout expires with the process alive and no opening frame.
        - Returns the waiting outcome otherwise.

    Raises:
        - nothing
    """
    if saw_opening_frame: return STARTED
    if exited: return REFUSED
    if seconds_since_launch >= opening_seconds: return SILENT
    return WAITING


def is_decided( outcome ):
    """
    Return whether a launch outcome is decided.

    A decided launch keeps its outcome. Calling `decide_launch_outcome` again after the kernel ends a silent process would return a refused outcome. Decided launches are therefore not asked again.

    Ensures:
        - Returns True for started, refused, and silent outcomes, and False for waiting.

    Raises:
        - ValueError when `outcome` is not a known launch outcome.
    """
    if outcome not in OUTCOMES: raise ValueError( f"outcome is {', '.join( OUTCOMES[ :-1 ] )} or {OUTCOMES[ -1 ]}, not {outcome!r}" )
    return outcome != WAITING


def read_engine_sentence( result_error, standard_error_lines ):
    """
    Extract a single-line reason from an engine result error or standard error.

    Requires:
        - `result_error` is the `error` field from the engine's `result` frame, or `None`.
        - `standard_error_lines` holds the engine's standard error lines, oldest first.

    Ensures:
        - Returns `result_error` when it is non-blank text, ignoring non-string values.
        - Otherwise returns the first line starting with `error: ` (case-insensitive), without that prefix.
        - Otherwise returns the last non-blank standard error line, or `NO_SENTENCE` if none exists.
        - Collapses whitespace runs to single spaces and replaces double quotes with single quotes, since the sentence is quoted.
        - Truncates results longer than `SENTENCE_LIMIT` characters, replacing the last three with `...`.

    Raises:
        - nothing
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
    """
    Map a launch outcome to its engine reason string.

    The returned reason is carried by the registry row, the record, and the deferred-wake cause.

    Requires:
        - `outcome` is `REFUSED` or `SILENT`, or one of the two vetting words, which are already reasons.

    Ensures:
        - returns `ENGINE_REFUSED` for `REFUSED` and `ENGINE_SILENT` for `SILENT`.
        - returns `engine_vetting_failed` and `engine_vetting_unfinished` each as itself.

    Raises:
        - ValueError when `outcome` is none of these.
    """
    if outcome == REFUSED: return ENGINE_REFUSED
    if outcome == SILENT:  return ENGINE_SILENT
    if outcome in ( ENGINE_VETTING_FAILED, ENGINE_VETTING_UNFINISHED ): return outcome
    raise ValueError( f"outcome is {REFUSED}, {SILENT} or a vetting word, not {outcome!r}" )


def is_retried( outcome ):
    """
    Return whether a launch outcome is retried.

    The kernel launches again only after the session's `allow_launch()` is called.

    Ensures:
        - False for both outcomes

    Raises:
        - nothing
    """
    get_reason( outcome )
    return False


def is_counted_as_crash( outcome ):
    """Ensures: False for both. Neither moves the crash guard's count."""
    get_reason( outcome )
    return False


def is_quiet_turn( busy, has_open_call, seconds_since_last_frame, held_turn_seconds, already_advised ):
    """
    Return whether a busy turn has gone quiet long enough to advise.

    When this returns True, `manager_advice.build_quiet_turn_advice` reports `seconds_since_last_frame`, and the record stores it as `age_seconds`.

    Requires:
        - `busy` is True only in state `busy`, never in `awaiting_human`.
        - `has_open_call` is True while a tool call is open.
        - `seconds_since_last_frame` counts from the newest frame, or from turn start if none arrived.

    Ensures:
        - Returns True when busy, no tool call is open, `seconds_since_last_frame` reaches `held_turn_seconds`, and `already_advised` is False.
        - Returns False otherwise.

    Raises:
        - nothing
    """
    if not busy or has_open_call or already_advised: return False
    return seconds_since_last_frame >= held_turn_seconds


def is_unmeasured( turn_ended, usage_arrived, reported_model, already_recorded ):
    """
    Report whether a launch ended a turn with usage and no reported model.

    The launch is healthy; `pressure.unmeasured` is written and no one is told.

    Requires:
        - `reported_model` is the row's `reported_model`, `None` until the engine's first report of this launch.

    Ensures:
        - Returns `True` once per launch, at the end of the first turn with usage and no model name.

    Raises:
        - nothing
    """
    return bool( turn_ended and usage_arrived and reported_model is None and not already_recorded )
