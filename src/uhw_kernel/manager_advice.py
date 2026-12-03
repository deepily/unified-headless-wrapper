"""
manager_advice.py: what the kernel tells a persona's manager on its own account, to whom and how loudly.

Ruled 2026-11-20 (row 107 of "Outstanding actions", under D57, context exhaustion):
  1   a line to a manager is a `kernel` block in the manager's inbox, never urgent: it never interrupts a turn;
      a persona with no manager has no block
  2   the manager receives its block, and nobody above the manager; the human receives one card for every event,
      whose priority and type are suggestions that the receiving client renders as it is configured (Rick)
  3   `alert` (card `priority: high`, `type: alert`): a held tool call, a process killed for memory, context pressure
      under `advise`, unmerged commits at dismissal (Rick: the manager reassigns them);
      `info` (card `priority: low`, `type: info`): context pressure under `respin`, a compaction, a day's hibernation.
      `info` is a notification type Lupin gains (Rick); the head word `report` is retired for these lines
  4   a compaction sends the manager a line
  5   the seven head words and sentences below
  6   the held call and the memory kill are ruled with the other four
  7   the one call is `advise_manager( persona, level, word, body )`

Ruled 2026-11-21 (row 108 of "Outstanding actions", under D57):
  1   a deferred wake is an eighth line: `deferred_wake.build_deferral_advice` builds it and `advise_manager` sends it
  2   the card's three fields are Lupin's own names: `message`, `priority`, `type`
  6   a block or a card that cannot be delivered never reaches the caller: each writer is tried on its own, a failure
      is logged as `advice.undelivered { persona_id, level, word, channel, error }`, and nothing is retried
  8   the word agrees with the number: "1 hour", "1 second", as "1 commit"
  10  only an `alert` wakes a manager that is itself hibernated; an `info` block waits in its inbox for its next wake:
      `write_block( manager_id, block, wakes )`

Ruled 2026-11-29 (rows 156 and 163 of "Outstanding actions", under D65, kernel lifecycle):
  156   a new persona whose engine refuses the launch, or is not ready within the launch clock, is an `alert` headed
        `refused`; a turn with no tool call open and nothing from the engine past the held-turn threshold is an
        `alert` headed `held`
  163   the lines of row 156 are built here and nowhere else (ruling 5); the word agrees with the number in them too
        (ruling 1); a silent launch "was not ready within" its clock (ruling 2); the quiet turn's seconds are its
        measured age, as the held call's are (ruling 6)

The block's grammar is the one ruled the same morning for a deferred wake (row 104):
`[kernel HH:MM:SS <alert|info> <word> <id8>]`, then the body.

Dependency-free.
"""
import collections

ALERT = "alert"
INFO  = "info"

CARD_LEVELS = { ALERT: ( "high", "alert" ), INFO: ( "low", "info" ) }        # ( priority, type ) suggested on the human's card

PRESSURE   = "pressure"
COMPACTED  = "compacted"
HIBERNATED = "hibernated"
UNMERGED   = "unmerged"
HELD       = "held"
KILLED     = "killed"
DEFERRED   = "deferred"                                                      # built by deferred_wake.py
REFUSED    = "refused"                                                       # a new persona's launch, refused or silent

RESPIN    = "respin"
ADVISE    = "advise"
INTERRUPT = "interrupt"

UNDELIVERED = "advice.undelivered"                                           # the record of a block or a card that failed

Advice = collections.namedtuple( "Advice", "level word body" )

def check_level( level ):
    """Raises: ValueError for a level that is neither `alert` nor `info`."""
    if level not in CARD_LEVELS:
        raise ValueError( f"a line to a manager is an alert or an info, not {level!r}" )

def build_count( number, unit ):
    """Ensures: the number and its unit, the unit singular for exactly one: "1 hour", "24 hours"."""
    return f"{number} {unit}" if number == 1 else f"{number} {unit}s"

def build_pressure_advice( name, ratio, ceiling_tokens, action ):
    """Ensures: the line for a persona that crossed its re-spin line. `action` is the manifest's `pressure.action`."""
    if action not in ( RESPIN, ADVISE ):
        raise ValueError( f"pressure.action is respin or advise, not {action!r}" )
    where = f"{name} is at {ratio:.0%} of its {ceiling_tokens:,}-token ceiling."
    if action == RESPIN:
        return Advice( INFO, PRESSURE, where + " It re-spins when its turn ends." )
    return Advice( ALERT, PRESSURE, where + " Nothing re-spins it: its settings say advise only." )

def build_compaction_advice( name ):
    """Ensures: the line for a persona whose engine compacted its own context."""
    return Advice( INFO, COMPACTED, f"{name}'s engine compacted its context. It has been asked to write its memento." )

def build_hibernation_advice( name, hours ):
    """Ensures: the line for a persona hibernated past `kernel fleet idle advise hours`; `hours` is that key's value."""
    return Advice( INFO, HIBERNATED, f"{name} has been hibernated for {build_count( hours, 'hour' )}. It keeps its place in the fleet until it is dismissed." )

def build_unmerged_advice( name, commits, branch ):
    """Ensures: the line for a dismissal whose branch probe found commits the working line lacks."""
    if commits < 1:
        raise ValueError( "the branch probe advises only when it found a commit" )
    return Advice( ALERT, UNMERGED, f"{name} was dismissed with {build_count( commits, 'commit' )} its working line lacks, on {branch}. The branch is kept. "
                                    "Reassign it: someone must merge it or finish its work." )

def build_held_call_advice( name, tool, age_seconds, action ):
    """Ensures: the line for a tool call held past its threshold. `action` is the manifest's `watch.held_turn_action`."""
    if action not in ( ADVISE, INTERRUPT ):
        raise ValueError( f"watch.held_turn_action is advise or interrupt, not {action!r}" )
    what = f"{name}'s call to {tool} has been open for {build_count( int( age_seconds ), 'second' )} with nothing from the engine."
    after = " It has been interrupted." if action == INTERRUPT else " It is not interrupted: its settings say advise only."
    return Advice( ALERT, HELD, what + after )

def build_quiet_turn_advice( name, age_seconds, action ):
    """
    Ensures: the line for a turn with no tool call open and nothing from the engine past the held-turn threshold.
             `age_seconds` is the time since the newest frame, or since the turn's start when it has had none;
             `action` is the manifest's `watch.held_turn_action`.
    """
    if action not in ( ADVISE, INTERRUPT ):
        raise ValueError( f"watch.held_turn_action is advise or interrupt, not {action!r}" )
    what = f"{name}'s turn has had nothing from the engine for {build_count( int( age_seconds ), 'second' )}."
    after = " It has been interrupted." if action == INTERRUPT else " It is not interrupted: its settings say advise only."
    return Advice( ALERT, HELD, what + after )

def build_refused_launch_cause( engine_sentence ):
    """
    Requires: `engine_sentence` is what `launch_outcome.read_engine_sentence` returned: one line, no double quote.
    Ensures:  why a launch the engine refused did not start, with no closing period.
    Raises:   ValueError for a sentence that is missing, blank or not text.
    """
    if not isinstance( engine_sentence, str ) or engine_sentence.strip() == "":
        raise ValueError( "a refused launch carries the engine's sentence" )
    return f'its engine refused the launch. The engine said: "{engine_sentence}"'

def build_silent_launch_cause( opening_seconds ):
    """
    Requires: `opening_seconds` is the value of `kernel launch opening seconds`.
    Ensures:  why a launch that wrote no opening frame within the launch clock did not start, with no closing period.
    Raises:   ValueError for anything but a whole number of at least 1.
    """
    if isinstance( opening_seconds, bool ) or not isinstance( opening_seconds, int ) or opening_seconds < 1:
        raise ValueError( "a silent launch carries the launch clock's seconds, a whole number of at least 1" )
    return f"its engine was not ready within {build_count( opening_seconds, 'second' )}"

def build_refused_launch_advice( name, engine_sentence ):
    """Ensures: the line for a new persona whose engine refused the launch, in the engine's own sentence."""
    return Advice( ALERT, REFUSED, f"{name} did not start: {build_refused_launch_cause( engine_sentence )}." )

def build_silent_launch_advice( name, opening_seconds ):
    """Ensures: the line for a new persona whose engine wrote no opening frame within the launch clock."""
    return Advice( ALERT, REFUSED, f"{name} did not start: {build_silent_launch_cause( opening_seconds )}." )

def build_kill_advice( name ):
    """Ensures: the line for a persona whose process was killed for memory."""
    return Advice( ALERT, KILLED, f"{name}'s process was killed for memory. Its row is kept, and it restarts at its next message." )

def build_manager_block( hhmmss, persona_id, level, word, body ):
    """Ensures: the `kernel` block written to the manager's inbox, not urgent. `persona_id` is the persona the line is about."""
    check_level( level )
    return f"[kernel {hhmmss} {level} {word} {persona_id}]\n{body}"

def build_human_card( level, body ):
    """Ensures: the one card to the human; its priority and type are suggestions to the client, from the line's level."""
    check_level( level )
    priority, kind = CARD_LEVELS[ level ]
    return { "message": body, "priority": priority, "type": kind }

def advise_manager( persona, level, word, body, *, hhmmss, write_block, post_card, write_record ):
    """
    Tell a persona's manager, once, something the kernel has to say about that persona.

    Requires: `persona` has `persona_id` and `manager_id` (None for a persona with no manager);
              `write_block( manager_id, block, wakes )` queues a block that is not urgent in that manager's inbox,
              and asks for a hibernated manager's wake only when `wakes` is true;
              `post_card( card, *, persona_id, level, word )` posts one card to the human; the three keywords are the
              persona's id, the level and the word, which a writer that posts later (`card_poster.CardPoster`) writes into its
              own `advice.undelivered` when the card is not delivered;
              `write_record( name, fields )` writes one record to the kernel's log.
    Ensures:  one block to the manager when there is one, waking it only for an alert; one card to the human
              every time; nothing is written above the manager; each writer is tried on its own, a failure of
              either is logged as `advice.undelivered` and never raised, and nothing is retried.
    Raises:   ValueError for an unknown level, before anything is sent.
    Returns:  whether a manager was told, that is, whether its block was written.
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
    """Ensures: the fields of `advice.undelivered`; `channel` is `block` or `card`, `error` the failure's own text."""
    return { "persona_id": persona_id, "level": level, "word": word, "channel": channel, "error": str( error ) }
