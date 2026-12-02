"""
deferred_wake.py: what a deferred wake says and how loudly, by its cause. It builds the line; `advise_manager` sends it.

Ruled 2026-11-20 (row 104 of "Outstanding actions", under D62 part 10):
  2   the manager's line has one form: whose wake, why, that the message is kept, what ends the wait; it asks for nothing
  3   by cause, without interrupting the manager: a broken settings file is an `alert` (the human's card `priority: high`,
      `type: alert`; the block headed `alert deferred`); no room on the host is an `info` (`priority: low`, `type: info`;
      `info deferred`); the human gets one card for every deferred wake; the settings file's own spoken line, once for
      each refused state of the file, is `priority: urgent`, `type: alert` (Rick, row 107)

Ruled 2026-11-21 (row 108, under D57, context exhaustion):
  1   the deferred wake is an eighth line of `manager_advice.py`: this module returns an `Advice` and sends nothing
  3   a cause whose words are not ruled is a ValueError on every path; so is a key that is missing, empty or blank
      for a broken file, or named for any other cause

Ruled 2026-11-22 (row 106, under D68, engine sign-in and quota):
  1   a lapsed sign-in: "its engine's sign-in has lapsed", ended when "the sign-in is restored"; no parameter
  2   it is an `alert`, as a broken settings file is: only a person ends it
  3   the lapse's own card and spoken line, once for each lapse and at each reminder, are `priority: urgent`, `type: alert`
  4   a wake deferred by a blocked pool sends its block and its card like every other deferred wake
  5   an exhausted allowance: "the <name> token buffet is exhausted until <time>", ended when "the buffet refills";
      "token buffet" is the word for a pool wherever a person reads it (Rick); records and keys keep `pool`
  6   the time is written `3:42 PM Thursday`, in `app timezone`, the zone not named
  7   it is an `info`, as no room on the host is: time ends it
  8   the pool's own cards: blocked `priority: high`, `type: alert`; reopened `priority: low`, `type: info`
  and, as findings while recording: the names below; the pool's name in words is passed in by the caller

Ruled 2026-11-23 (row 21, under D68):
  8   a reset six or more days away carries its date, `3:42 PM Thursday, December 3`; nearer, the form of row 106 stands.
      The weekday alone is ambiguous at that distance, so the present time is passed in beside the reset time

Ruled 2026-11-29 (rows 156 and 163, under D65, kernel lifecycle):
  156   an existing persona whose relaunch the engine refuses, or whose engine is not ready within the launch clock, has
        its wake deferred: an `alert`, as a lapsed sign-in is, ended when "it is re-spun"
  163   the two causes are held here with the other four (ruling 5); their words are `manager_advice.py`'s, stated once

All six causes of a deferred wake now have words. A cause this module does not know is still refused.

Depends on `manager_advice.py` alone.
"""
from uhw_kernel.manager_advice import ALERT, DEFERRED, INFO, Advice, build_refused_launch_cause, build_silent_launch_cause

CONFIGURATION = "configuration"
HOST_CAPACITY = "host_capacity"
ENGINE_LOGIN  = "engine_login"
ENGINE_QUOTA  = "engine_quota"
ENGINE_REFUSED = "engine_refused"
ENGINE_SILENT  = "engine_silent"

LEVELS   = { CONFIGURATION: ALERT, HOST_CAPACITY: INFO, ENGINE_LOGIN: ALERT, ENGINE_QUOTA: INFO,
             ENGINE_REFUSED: ALERT, ENGINE_SILENT: ALERT }
CAUSES   = { CONFIGURATION: "the kernel's settings file has a bad key, {key}",
             HOST_CAPACITY: "the host has no room for it",
             ENGINE_LOGIN:  "its engine's sign-in has lapsed",
             ENGINE_QUOTA:  "the {pool_name} token buffet is exhausted until {reset_time}",
             ENGINE_REFUSED: "{launch_cause}",      # `manager_advice.build_refused_launch_cause`: the engine's own sentence
             ENGINE_SILENT:  "{launch_cause}" }     # `manager_advice.build_silent_launch_cause`: the launch clock's seconds
REMEDIES = { CONFIGURATION: "the file is corrected", HOST_CAPACITY: "room is freed",
             ENGINE_LOGIN:  "the sign-in is restored", ENGINE_QUOTA: "the buffet refills",
             ENGINE_REFUSED: "it is re-spun", ENGINE_SILENT: "it is re-spun" }

# The ( priority, type ) of each condition's own line to the human, sent apart from any persona it stops.
SETTINGS_FILE_NOTICE_LEVEL = ( "urgent", "alert" )      # the line `announce()` returns, once for each refused state of the file
SIGN_IN_NOTICE_LEVEL       = ( "urgent", "alert" )      # the lapse's card and spoken line, and each reminder of it
POOL_BLOCKED_NOTICE_LEVEL  = ( "high", "alert" )        # one card for each pool and block
POOL_REOPENED_NOTICE_LEVEL = ( "low", "info" )          # one card when the pool reopens

WEEKDAYS = ( "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday" )
MONTHS   = ( "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December" )
DATED_FROM_DAYS = 6     # a reset this many days away or more carries its date (row 21, ruling 8)

def check_reason( reason ):
    """Raises: ValueError for a cause whose words are not ruled."""
    if reason not in LEVELS:
        raise ValueError( f"no line is ruled for a wake deferred by {reason!r}" )

def format_reset_time( moment, now ):
    """
    Requires: `moment` and `now` are datetimes already in `app timezone`, both aware or both naive.
    Ensures:  the time as a line states it, "3:42 PM Thursday": twelve-hour, no leading zero, the weekday, no zone;
              with its date, "3:42 PM Thursday, December 3", when it is six or more days after `now`.
    """
    hour  = moment.hour % 12 or 12
    half  = "AM" if moment.hour < 12 else "PM"
    words = f"{hour}:{moment.minute:02d} {half} {WEEKDAYS[ moment.weekday() ]}"
    if ( moment - now ).total_seconds() >= DATED_FROM_DAYS * 86400:
        words += f", {MONTHS[ moment.month - 1 ]} {moment.day}"
    return words

def is_named( value ):
    """Ensures: whether a string parameter was given and is not blank."""
    return value is not None and value.strip() != ""

def build_manager_sentence( name, reason, key=None, pool_name=None, reset_time=None, now=None, engine_sentence=None, opening_seconds=None ):
    """
    Ensures: the body of the manager's block and the human's card: two sentences, and a third for a refused launch,
             which quotes the engine.
             `key` is the key at fault, for `configuration` alone;
             `pool_name` is the pool's vendor or family name in words ("Claude"), `reset_time` the datetime, in `app timezone`,
             until which it is blocked, and `now` the present time in the same zone, all three for `engine_quota` alone;
             `engine_sentence` is `launch_outcome.read_engine_sentence`'s, for `engine_refused` alone;
             `opening_seconds` is the value of `kernel launch opening seconds`, for `engine_silent` alone.
    Raises:  ValueError for a cause whose words are not ruled, and for a parameter missing, blank or named for another cause.
    """
    check_reason( reason )
    if reason == CONFIGURATION and not is_named( key ) or reason != CONFIGURATION and key is not None:
        raise ValueError( "a key is named for a broken settings file and for nothing else" )
    quota_named = is_named( pool_name ) and reset_time is not None and now is not None
    if reason == ENGINE_QUOTA and not quota_named or reason != ENGINE_QUOTA and ( pool_name is not None or reset_time is not None or now is not None ):
        raise ValueError( "a pool, its reset time and the present time are named for an exhausted allowance and for nothing else" )
    if reason != ENGINE_REFUSED and engine_sentence is not None:
        raise ValueError( "the engine's sentence is named for a refused launch and for nothing else" )
    if reason != ENGINE_SILENT and opening_seconds is not None:
        raise ValueError( "the launch clock's seconds are named for a silent launch and for nothing else" )
    time_words   = format_reset_time( reset_time, now ) if reason == ENGINE_QUOTA else None
    launch_cause = ( build_refused_launch_cause( engine_sentence ) if reason == ENGINE_REFUSED else
                     build_silent_launch_cause( opening_seconds ) if reason == ENGINE_SILENT else None )
    cause = CAUSES[ reason ].format( key=key, pool_name=pool_name, reset_time=time_words, launch_cause=launch_cause )
    return f"{name}'s wake is deferred: {cause}. Its message is kept, and it wakes when {REMEDIES[ reason ]}."

def build_deferral_advice( name, reason, key=None, pool_name=None, reset_time=None, now=None, engine_sentence=None, opening_seconds=None ):
    """Ensures: the line for one deferred wake, which `advise_manager` sends as it sends the others."""
    check_reason( reason )
    body = build_manager_sentence( name, reason, key, pool_name, reset_time, now, engine_sentence, opening_seconds )
    return Advice( LEVELS[ reason ], DEFERRED, body )
