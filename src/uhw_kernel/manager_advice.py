"""
Build and send kernel advice to a persona's manager and to the human.

Each advice goes to the direct manager as a non-urgent inbox block and to the human as
one card. Blocks use the header `[kernel HH:MM:SS <alert|info> <word> <id8>]` followed by
the body. Only `alert` lines wake a hibernated manager, while `info` lines wait in its
inbox. Delivery failures are logged as `advice.undelivered` without raising or retrying.
This module is dependency-free.
"""
import collections

ALERT = "alert"
INFO  = "info"

CARD_LEVELS = { ALERT: ( "high", "alert" ), INFO: ( "low", "info" ) }        # ( priority, type ) suggested on the human's card

PRESSURE   = "pressure"
MEMORY     = "memory"                                                        # an engine crossed the re-spin line of its memory cap
COMPACTED  = "compacted"
HIBERNATED = "hibernated"
UNMERGED   = "unmerged"
HELD       = "held"
KILLED     = "killed"
DEFERRED   = "deferred"                                                      # built by deferred_wake.py
LOST       = "lost"                                                          # the messages a kernel restart did not keep
REFUSED    = "refused"                                                       # a new persona's launch, refused or silent
LOOPING    = "looping"                                                       # the crash guard fired: no engine starts until a re-spin or a dismissal
CRASHED    = "crashed"                                                       # an engine ended in the middle of a turn
OVERDUE    = "overdue"                                                       # a memento still owed at the next day's check
SETUP      = "setup"                                                         # a worktree's setup step failed at a spawn

RESPIN    = "respin"
ADVISE    = "advise"
INTERRUPT = "interrupt"

RESPINNING      = " The kernel is re-spinning it."
NOT_NOW         = " The kernel will not re-spin it now."
MEMORY_ADVISES  = " The kernel will not re-spin it: a memory line only advises."
NO_RESPIN_ASKED = " The kernel will not re-spin it: its settings say advise only."

UNDELIVERED = "advice.undelivered"                                           # the record of a block or a card that failed

Advice = collections.namedtuple( "Advice", "level word body" )

def check_level( level ):
    """Raises: ValueError for a level that is neither `alert` nor `info`."""
    if level not in CARD_LEVELS:
        raise ValueError( f"a line to a manager is an alert or an info, not {level!r}" )

def build_count( number, unit ):
    """Ensures: the number and its unit, the unit singular for exactly one: "1 hour", "24 hours"."""
    return f"{number} {unit}" if number == 1 else f"{number} {unit}s"

def check_respin_action( setting, action ):
    """Raises: ValueError when the action is neither `respin` nor `advise`."""
    if action not in ( RESPIN, ADVISE ):
        raise ValueError( f"{setting} is respin or advise, not {action!r}" )

def build_pressure_advice( name, ratio, ceiling_tokens, action, respinning=False ):
    """
    Build pressure advice for a persona that crossed its re-spin line.

    Both settings yield an alert and only the wording differs.

    Requires:
        - `action` is the persona's `pressure.action` in force, either `respin` or `advise`.
        - `respinning` is True when the kernel has taken the re-spin.

    Ensures:
        - Returns an `Advice` item with alert severity for either value.
        - For `respin` the line says the kernel is re-spinning the persona, or will not now.
        - For `advise` the line says the settings say advise only.

    Raises:
        - ValueError when `action` is neither `respin` nor `advise`.
    """
    check_respin_action( "pressure.action", action )
    where = f"{name} is at {ratio:.0%} of its {ceiling_tokens:,}-token ceiling."
    if action != RESPIN: return Advice( ALERT, PRESSURE, where + NO_RESPIN_ASKED )
    return Advice( ALERT, PRESSURE, where + ( RESPINNING if respinning else NOT_NOW ) )

def format_cap_gibibytes( byte_count ):
    """Ensures: the count in gibibytes, whole when it is whole ("8"), else with one decimal."""
    gibibytes = byte_count / 2 ** 30
    return f"{gibibytes:.0f}" if gibibytes == int( gibibytes ) else f"{gibibytes:.1f}"

def build_memory_advice( name, ratio, cap_bytes, action ):
    """
    Build the line for a persona whose engine crossed the re-spin line of its memory cap.

    Requires:
        - `cap_bytes` is positive; `action` is the persona's `memory.action` in force, `respin` or `advise`.

    Ensures:
        - Returns an `Advice` at `alert` under the word `memory` for either value; only the second sentence differs.

    Raises:
        - ValueError when `action` is neither `respin` nor `advise`.
    """
    check_respin_action( "memory.action", action )
    where = f"{name}'s engine is at {ratio:.0%} of its {format_cap_gibibytes( cap_bytes )} GiB memory cap."
    return Advice( ALERT, MEMORY, where + ( MEMORY_ADVISES if action == RESPIN else NO_RESPIN_ASKED ) )

def build_compaction_advice( name ):
    """Ensures: the line for a persona whose engine compacted its own context."""
    return Advice( INFO, COMPACTED, f"{name}'s engine compacted its context. It has been asked to write its memento." )

def build_hibernation_advice( name, hours ):
    """
    Build advice for a persona hibernated past the idle threshold.

    The `hours` argument holds the value of `kernel fleet idle advise hours`.

    Ensures:
        - returns an `Advice` reporting how long `name` has been hibernated.

    Raises:
        - nothing
    """
    return Advice( INFO, HIBERNATED, f"{name} has been hibernated for {build_count( hours, 'hour' )}. It keeps its place in the fleet until it is dismissed." )

def build_unmerged_advice( name, commits, branch ):
    """Ensures: the line for a dismissal whose branch probe found commits the working line lacks."""
    if commits < 1:
        raise ValueError( "the branch probe advises only when it found a commit" )
    return Advice( ALERT, UNMERGED, f"{name} was dismissed with {build_count( commits, 'commit' )} its working line lacks, on {branch}. The branch is kept. "
                                    "Reassign it: someone must merge it or finish its work." )

def build_held_advice( what, action ):
    """
    Build the alert advice shared by a held call and a quiet turn.

    Requires:
        - `what` is the sentence saying what is held.
        - `action` is the manifest's `watch.held_turn_action` (`advise` or `interrupt`).

    Ensures:
        - Returns an `Advice` alert holding `what` and whether the turn was interrupted.

    Raises:
        - ValueError when `action` is neither `advise` nor `interrupt`.
    """
    if action not in ( ADVISE, INTERRUPT ):
        raise ValueError( f"watch.held_turn_action is advise or interrupt, not {action!r}" )
    after = " It has been interrupted." if action == INTERRUPT else " It is not interrupted: its settings say advise only."
    return Advice( ALERT, HELD, what + after )

def build_held_call_advice( name, tool, age_seconds, action ):
    """
    Build alert advice for a tool call held past its threshold.

    Requires:
        - `action` is the manifest's `watch.held_turn_action` (`advise` or `interrupt`).

    Ensures:
        - Returns an `Advice` alert describing the held call and whether it was interrupted.

    Raises:
        - ValueError when `action` is neither `advise` nor `interrupt`.
    """
    return build_held_advice( f"{name}'s call to {tool} has been open for {build_count( int( age_seconds ), 'second' )} with nothing from the engine.", action )

def build_quiet_turn_advice( name, age_seconds, action ):
    """
    Build held-turn advice for a quiet turn past the held-turn threshold.

    Used when no tool call is open and the engine has been silent. `age_seconds` is the time since the newest frame, or since the turn's start if none arrived. `action` is the manifest's `watch.held_turn_action`.

    Requires:
        - `action` is `advise` or `interrupt`.

    Ensures:
        - Returns an `Advice` alert stating the silent duration and whether the turn was interrupted.

    Raises:
        - `ValueError` when `action` is neither `advise` nor `interrupt`.
    """
    return build_held_advice( f"{name}'s turn has had nothing from the engine for {build_count( int( age_seconds ), 'second' )}.", action )

def build_refused_launch_cause( engine_sentence ):
    """
    Format the cause message for a launch refused by its engine.

    Requires:
        - `engine_sentence` is a non-blank, single-line string without double quotes, as returned by `launch_outcome.read_engine_sentence`.

    Ensures:
        - Returns the refusal cause quoting `engine_sentence`, with no closing period.

    Raises:
        - ValueError when `engine_sentence` is missing, blank, or not a string.
    """
    if not isinstance( engine_sentence, str ) or engine_sentence.strip() == "":
        raise ValueError( "a refused launch carries the engine's sentence" )
    return f'its engine refused the launch. The engine said: "{engine_sentence}"'

def build_silent_launch_cause( opening_seconds ):
    """
    Return the cause phrase for a launch that wrote no opening frame.

    Requires:
        - `opening_seconds` is the value of `kernel launch opening seconds`.

    Ensures:
        - Returns a cause phrase with no closing period explaining why the launch did not start within the launch clock.

    Raises:
        - ValueError when `opening_seconds` is not an integer of at least 1 or is a boolean.
    """
    if isinstance( opening_seconds, bool ) or not isinstance( opening_seconds, int ) or opening_seconds < 1:
        raise ValueError( "a silent launch carries the launch clock's seconds, a whole number of at least 1" )
    return f"its engine was not ready within {build_count( opening_seconds, 'second' )}"

def build_refused_launch_advice( name, engine_sentence ):
    """
    Build advice for a new persona whose engine refused the launch.

    Ensures:
        - Returns an alert advice stating the persona did not start, using the engine's sentence.

    Raises:
        - nothing
    """
    return Advice( ALERT, REFUSED, f"{name} did not start: {build_refused_launch_cause( engine_sentence )}." )

def build_setup_failed_advice( name, number, total, started=True ):
    """
    Build advice for a persona that remains although one of its worktree's setup steps failed.

    Requires:
        - number is the failed step, from 1; total is the count of steps; started says whether the engine started.

    Ensures:
        - Returns an alert advice: with `started`, the ruled sentence (detail 391); without, one that is not yet ruled.

    Raises:
        - nothing
    """
    ending = "the persona was started without it" if started else "the persona is not started yet"     # Not ruled: the second ending
    return Advice( ALERT, SETUP, f"{name}'s worktree setup failed at step {number} of {total}; {ending}." )

def build_vetting_refused_advice( name ):
    """
    Build advice for a new persona whose engine's version did not pass vetting.

    `build_refused_launch_advice` wraps every text as the engine's own refusal, so it cannot give the ruled sentence.

    Ensures:
        - Returns an alert advice whose body is exactly `<name> did not start: its engine did not pass vetting.`

    Raises:
        - nothing
    """
    return Advice( ALERT, REFUSED, f"{name} did not start: its engine did not pass vetting." )

def build_vetting_unfinished_advice( name, engine, version=None ):
    """
    Build advice for a new persona whose engine's vetting could not finish.

    Ensures:
        - Returns an alert advice whose body is `<name> did not start: the vetting of <engine> <version> could not finish. Starting it again tries the vetting again.`
        - The version is left out when the engine gave none.

    Raises:
        - nothing
    """
    subject = f"{engine} {version}" if version else engine
    return Advice( ALERT, REFUSED, f"{name} did not start: the vetting of {subject} could not finish. Starting it again tries the vetting again." )

MESSAGES_LOST_SENTENCE = "Messages held for it are lost by a restart."

def build_vetting_refused_card_body( engine, version, detail ):
    """
    Build the body of the card for a refused version, with the held messages' sentence.

    Requires:
        - engine, version and detail are non-blank strings; detail is the cause's own wording

    Ensures:
        - Returns `<engine> <version> did not pass vetting: <detail>. Nothing starts on it. A new version is tried by itself; "lupin kernel vet <engine>" tries this one again. Messages held for it are lost by a restart.`

    Raises:
        - nothing
    """
    return ( f"{engine} {version} did not pass vetting: {detail}. Nothing starts on it. "
             f"A new version is tried by itself; \"lupin kernel vet {engine}\" tries this one again. {MESSAGES_LOST_SENTENCE}" )

def build_vetting_unfinished_card_body( engine, version, cause, detail="" ):
    """
    Build the body of the card for a forced run whose vetting could not finish.

    Requires:
        - cause is the word that ended the trial (a key of `vetting.UNFINISHED_SPAWN_REASONS`, or `no_version`); version is None when the engine gave none; detail is the sentence that ended the trial, or empty

    Ensures:
        - Returns `The vetting of <engine> <version> could not finish: <cause> (<detail>). Nothing is stored. "lupin kernel vet <engine>" tries it again.`
        - The version is left out when there is none, and the parenthesis when there is no detail.

    Raises:
        - nothing
    """
    subject = f"{engine} {version}" if version else engine
    sentence = f" ({detail})" if detail else ""
    return f"The vetting of {subject} could not finish: {cause}{sentence}. Nothing is stored. \"lupin kernel vet {engine}\" tries it again."

def build_undelivered_advice( name, error_class ):
    """
    Build advice for a persona whose message could not be delivered after the route answered.

    Ensures:
        - Returns an alert advice, tagged deferred, naming the persona and the error's class.

    Raises:
        - nothing
    """
    return Advice( ALERT, DEFERRED, f"{name}'s wake is deferred: a message to it could not be delivered ({error_class}). Send it again." )

def build_lost_messages_advice( name, arrivals ):
    """
    Build the manager's line for the waiting messages a kernel restart lost (detail 405).

    Requires:
        - arrivals is a non-empty list of `inbox.received` data, each with `kind`, `channel` and, in a newer log, `sender`

    Ensures:
        - returns an alert Advice that counts the messages and names each one's kind, channel and sender
        - names at most five and counts the rest
        - a sender's words stay on one line and at most 64 characters, so a name cannot make a second line

    Raises:
        - nothing
    """
    named = [ f"{entry[ 'kind' ]}{' on ' + entry[ 'channel' ] if entry[ 'channel' ] else ''} from {' '.join( str( entry.get( 'sender' ) or 'the kernel' ).split() )[ :64 ]}" for entry in arrivals ]
    rest  = f", and {len( named ) - 5} more" if len( named ) > 5 else ""
    verb  = "it was" if len( named ) == 1 else "they were"
    return Advice( ALERT, LOST, f"{name} had {build_count( len( named ), 'message' )} waiting when the kernel restarted; {verb} not kept: {', '.join( named[ :5 ] )}{rest}." )

def build_silent_launch_advice( name, opening_seconds ):
    """
    Build advice for a new persona whose engine wrote no opening frame.

    Ensures:
        - returns an Advice stating the persona did not start within the launch clock

    Raises:
        - nothing
    """
    return Advice( ALERT, REFUSED, f"{name} did not start: {build_silent_launch_cause( opening_seconds )}." )

def build_kill_advice( name ):
    """Ensures: the line for a persona whose process was killed for memory."""
    return Advice( ALERT, KILLED, f"{name}'s process was killed for memory. Its row is kept, and it restarts at its next message." )

def build_crash_loop_advice( name, crashes, window_minutes ):
    """
    Build the line for a persona whose engine keeps crashing.

    The crash-loop notice, in the kernel lifecycle spec's amendment for row 167.

    Requires:
        - `crashes` and `window_minutes` are `kernel crash loop count` and `kernel crash loop minutes` in force.

    Ensures:
        - Returns an alert `Advice` with the word `looping`, both numbers counted in the singular for one.

    Raises:
        - ValueError when either number is below 1.
    """
    if crashes < 1 or window_minutes < 1:
        raise ValueError( "the guard's count and window are at least 1" )
    return Advice( ALERT, LOOPING, f"{name}'s engine ended in the middle of a turn {build_count( crashes, 'time' )} in {build_count( window_minutes, 'minute' )}. "
                                   "It is not started again, and its messages are kept. Re-spin it to start it, or dismiss it." )

def build_crash_advice( name ):
    """Ensures: the alert line, word `crashed`, for one crash in a turn."""
    return Advice( ALERT, CRASHED, f"{name}'s engine ended in the middle of a turn. Its row is kept, and it starts again at its next message, which repeats the text it was answering." )

def choose_crash_word( guard_fired, kill_told ):
    """
    Choose the one line a crash sends: one event, one line.

    Ensures:
        - Returns `LOOPING` when this crash fired the guard, whatever its cause.
        - Returns None when the crash's memory kill was already told: the `killed` line stands for it.
        - Returns `CRASHED` otherwise.

    Raises:
        - nothing
    """
    if guard_fired: return LOOPING
    return None if kill_told else CRASHED

def build_overdue_memento_advice( name ):
    """Ensures: the alert line, word `overdue`, for a memento still owed at the next day's check."""
    return Advice( ALERT, OVERDUE, f"{name} has done work with no memento: it was asked for one a day ago and has not written it. Ask it again." )

def build_manager_block( hhmmss, persona_id, level, word, body ):
    """
    Format a non-urgent `kernel` block for the manager's inbox.

    `persona_id` is the persona the line is about.

    Requires:
        - `level` is a valid level accepted by `check_level`.

    Ensures:
        - returns a string starting with the `[kernel ...]` header followed by `body`.

    Raises:
        - any exception from `check_level` when `level` is invalid.
    """
    check_level( level )
    return f"[kernel {hhmmss} {level} {word} {persona_id}]\n{body}"

def build_human_card( level, body ):
    """
    Build the card for the human from a level and message body.

    Priority and type are suggestions to the client, derived from the line's level.

    Requires:
        - level is a valid level accepted by check_level.

    Ensures:
        - returns a dict with message, priority, and type keys.

    Raises:
        - any exception raised by check_level when level is invalid.
    """
    check_level( level )
    priority, kind = CARD_LEVELS[ level ]
    return { "message": body, "priority": priority, "type": kind }

def advise_manager( persona, level, word, body, *, hhmmss, write_block, post_card, write_record ):
    """
    Tell a persona's manager, once, something the kernel has to say about that persona.

    Requires:
        - `persona` has `persona_id` and `manager_id` (None when the persona has no manager).
        - `write_block(manager_id, block, wakes)` queues a non-urgent block in that manager's inbox. It asks to wake a hibernated manager only when `wakes` is true.
        - `post_card(card, *, persona_id, level, word)` posts one card to the human. A deferred writer such as `card_poster.CardPoster` uses those keywords to log `advice.undelivered` on failure.
        - `write_record(name, fields)` writes one record to the kernel's log.

    Ensures:
        - Writes one block to the manager when `manager_id` is not None, waking it only for an alert.
        - Posts one card to the human every time.
        - Writes nothing above the manager.
        - Tries each writer independently and never retries.
        - Logs any writer failure as `advice.undelivered` and never raises it.
        - Returns True if the manager's block was written, and False otherwise.

    Raises:
        - ValueError when `level` is unknown, before anything is sent.
    """
    card = build_human_card( level, body )                                   # checks the level before anything is sent
    told = False
    if persona.manager_id is not None:
        block = build_manager_block( hhmmss, persona.persona_id, level, word, body )
        try:
            write_block( persona.manager_id, block, level == ALERT )
            told = True
        except Exception as error:
            write_record( UNDELIVERED, build_undelivered_fields( persona.persona_id, level, word, "block", error ) )
    try:
        post_card( card, persona_id=persona.persona_id, level=level, word=word )
    except Exception as error:                                               # a writer that fails at once (the card poster never does)
        write_record( UNDELIVERED, build_undelivered_fields( persona.persona_id, level, word, "card", error ) )
    return told

def build_undelivered_fields( persona_id, level, word, channel, error ):
    """
    Build the fields dict for an `advice.undelivered` event.

    Requires:
        - `channel` is `block` or `card`.

    Ensures:
        - Returns a dict with `persona_id`, `level`, `word`, `channel`, and `error` as the failure text string.

    Raises:
        - nothing
    """
    return { "persona_id": persona_id, "level": level, "word": word, "channel": channel, "error": str( error ) }
