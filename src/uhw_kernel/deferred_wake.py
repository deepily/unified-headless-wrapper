"""
Build deferred-wake advice and wording for the eight ruled deferral causes.

This module returns an Advice object and sends nothing; advise_manager sends it.
Human-action causes produce alert advice, while host capacity and engine quota produce info advice.
Unknown causes or mismatched cause parameters raise ValueError on every path.
It also defines condition-level notice levels and formats quota reset times in app timezone.
Depends only on manager_advice.py.
"""
from uhw_kernel.manager_advice import ALERT, DEFERRED, INFO, Advice, build_refused_launch_cause, build_silent_launch_cause

CONFIGURATION = "configuration"
HOST_CAPACITY = "host_capacity"
ENGINE_LOGIN  = "engine_login"
ENGINE_QUOTA  = "engine_quota"
ENGINE_REFUSED = "engine_refused"
ENGINE_SILENT  = "engine_silent"
ENGINE_VETTING_FAILED     = "engine_vetting_failed"        # a hold: the engine's version did not pass vetting
ENGINE_VETTING_UNFINISHED = "engine_vetting_unfinished"    # a hold: the version's trial could not finish

LEVELS   = { CONFIGURATION: ALERT, HOST_CAPACITY: INFO, ENGINE_LOGIN: ALERT, ENGINE_QUOTA: INFO,
             ENGINE_REFUSED: ALERT, ENGINE_SILENT: ALERT, ENGINE_VETTING_FAILED: ALERT, ENGINE_VETTING_UNFINISHED: INFO }
CAUSES   = { CONFIGURATION: "the kernel's settings file has a bad key, {key}",
             HOST_CAPACITY: "the host has no room for it",
             ENGINE_LOGIN:  "its engine's sign-in has lapsed",
             ENGINE_QUOTA:  "the {pool_name} token buffet is exhausted until {reset_time}",
             ENGINE_REFUSED: "{launch_cause}",      # `manager_advice.build_refused_launch_cause`: the engine's own sentence
             ENGINE_SILENT:  "{launch_cause}",      # `manager_advice.build_silent_launch_cause`: the launch clock's seconds
             ENGINE_VETTING_FAILED:     "{subject} did not pass vetting",
             ENGINE_VETTING_UNFINISHED: "the vetting of {subject} could not finish" }
REMEDIES = { CONFIGURATION: "the file is corrected", HOST_CAPACITY: "room is freed",
             ENGINE_LOGIN:  "the sign-in is restored", ENGINE_QUOTA: "the buffet refills",
             ENGINE_REFUSED: "it is re-spun, or at its next message once the engine or its settings have changed",
             ENGINE_SILENT:  "it is re-spun, or at its next message once the engine or its settings have changed",
             ENGINE_VETTING_FAILED: "a version of {engine} passes",
             ENGINE_VETTING_UNFINISHED: "a version of {engine} passes, which its next message tries again" }
VETTING_CAUSES = ( ENGINE_VETTING_FAILED, ENGINE_VETTING_UNFINISHED )     # the two causes that name an engine and a version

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
    Format a reset time as a twelve-hour clock string with weekday.

    Requires:
        - `moment` and `now` are datetimes in the app timezone, both aware or both naive.

    Ensures:
        - Returns a twelve-hour time with no leading zero, weekday, and no timezone, such as "3:42 PM Thursday".
        - Appends the month and day, such as "3:42 PM Thursday, December 3", when `moment` is at least six days after `now`.

    Raises:
        - nothing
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

def build_manager_sentence( name, reason, key=None, pool_name=None, reset_time=None, now=None, engine_sentence=None, opening_seconds=None, engine=None, version=None ):
    """
    Build the deferred-wake body for the manager block and human card.

    Requires:
        - `key` names the faulty key for `configuration` alone.
        - `pool_name` names the pool vendor or family in words (for example, "Claude") for `engine_quota` alone.
        - `reset_time` and `now` are datetimes in `app timezone` for `engine_quota` alone.
        - `reset_time` is the time until which the pool is blocked.
        - `now` is the present time in that same timezone.
        - `engine_sentence` comes from `launch_outcome.read_engine_sentence` for `engine_refused` alone.
        - `opening_seconds` holds `kernel launch opening seconds` for `engine_silent` alone.
        - `engine` names the engine for the two vetting causes alone; `version` may name its version for them, and is left out of the line when None.

    Ensures:
        - Returns two sentences, plus a third quoting the engine for a refused launch.
        - A vetting cause names the engine and, when given, its version.

    Raises:
        - ValueError when `reason` is unknown.
        - ValueError when a required parameter is missing or blank.
        - ValueError when a parameter is supplied for another reason.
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
    if reason in VETTING_CAUSES and not is_named( engine ) or reason not in VETTING_CAUSES and ( engine is not None or version is not None ):
        raise ValueError( "an engine and its version are named for a held vetting and for nothing else" )
    subject      = f"{engine} {version}" if is_named( version ) else engine
    time_words   = format_reset_time( reset_time, now ) if reason == ENGINE_QUOTA else None
    launch_cause = ( build_refused_launch_cause( engine_sentence ) if reason == ENGINE_REFUSED else
                     build_silent_launch_cause( opening_seconds ) if reason == ENGINE_SILENT else None )
    cause  = CAUSES[ reason ].format( key=key, pool_name=pool_name, reset_time=time_words, launch_cause=launch_cause, subject=subject )
    remedy = REMEDIES[ reason ].format( engine=engine )
    kept   = "kept while the kernel runs" if reason in ( ENGINE_REFUSED, ENGINE_SILENT ) else "kept"     # such a hold and its queue are in memory
    return f"{name}'s wake is deferred: {cause}. Its message is {kept}, and it wakes when {remedy}."

def build_deferral_advice( name, reason, key=None, pool_name=None, reset_time=None, now=None, engine_sentence=None, opening_seconds=None, engine=None, version=None ):
    """
    Build the deferral `Advice` for one deferred wake.

    `advise_manager` sends the returned `Advice` as it sends the others.

    Requires:
        - `reason` is a valid deferral reason accepted by `check_reason`.

    Ensures:
        - Returns an `Advice` with level `LEVELS[reason]`, tag `DEFERRED`, and the manager sentence.

    Raises:
        - Any exception raised by `check_reason` when `reason` is invalid.
    """
    check_reason( reason )
    body = build_manager_sentence( name, reason, key, pool_name, reset_time, now, engine_sentence, opening_seconds, engine, version )
    return Advice( LEVELS[ reason ], DEFERRED, body )

def build_project_deferral_advice( name, sentence ):
    """
    Build the deferral `Advice` for a wake refused by the project file or the pinned checkout.

    Not ruled: the ruled `configuration` line names a key of the kernel's settings, and these refusals have none.

    Requires:
        - sentence is the refusal's one line.

    Ensures:
        - Returns an alert `Advice` tagged `DEFERRED` that carries the refusal's sentence.

    Raises:
        - nothing
    """
    return Advice( ALERT, DEFERRED, f"{name}'s wake is deferred: {sentence}. Its message is kept, and it wakes when the fault is corrected." )
