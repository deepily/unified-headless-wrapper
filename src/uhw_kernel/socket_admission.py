"""
Socket admission, account addressing, and reconnect bounds for kernel personas.

Defines how personas address Lupin accounts, accept live answers, request owed
answers, hold sockets, and compute reconnect wait bounds. Engine words come from
`uhw_kernel.registry.SENDER_LOCAL_PARTS`, and reconnect constants come from
`uhw_kernel.lupin_listener_figures`. Every non-closed persona holds a socket,
and tests needing owed answers use `TEST_VOICE_NAME`.
"""
from uhw_kernel.lupin_listener_figures import ( RECONNECT_BACKOFF_FACTOR, RECONNECT_INITIAL_DELAY, RECONNECT_JITTER_FRACTION,
                                                RECONNECT_MAX_DELAY )
from uhw_kernel.registry import SENDER_LOCAL_PARTS

ENGINE_WORDS              = tuple( SENDER_LOCAL_PARTS.values() )
ADDRESS_FORM              = "{word}@{project}.deepily.ai"
TEST_VOICE_NAME           = "test persona"           # a voice name kept for tests; no seat on a host holds it
CLOSED                    = "closed"


def build_account_address( word, project ):
    """
    Build the target account address for an engine persona in a project.

    Lupin's web client sends this address as `target_user`. It matches the persona's sender up to its `#`. Lupin's door answers 404 unless a user holds it.

    Requires:
        - `word` is a member of `ENGINE_WORDS`.
        - `project` is a non-empty project string from a registry row.

    Ensures:
        - Returns the formatted address string for that engine and project.

    Raises:
        - ValueError when `word` is not in `ENGINE_WORDS`.
        - ValueError when `project` is not a non-empty string.
    """
    if word not in ENGINE_WORDS: raise ValueError( f"word is one of {', '.join( ENGINE_WORDS )}, not {word!r}" )
    if not isinstance( project, str ) or not project: raise ValueError( "project is a non-empty string" )
    return ADDRESS_FORM.format( word=word, project=project )


def list_account_addresses( projects, words=ENGINE_WORDS ):
    """
    List sorted unique account addresses for kernel personas in the given projects.

    Each project gets one account per engine word. All personas of that engine in the project share the same account.

    Ensures:
        - Returns a sorted list of unique account addresses built from each word and project.
        - Covers every account a host needs for a person to write to any kernel persona in those projects.

    Raises:
        - nothing
    """
    return sorted( { build_account_address( word, project ) for project in projects for word in words } )


def takes_live_answer( data, persona_id ):
    """
    Decide whether a live answer event belongs to the given persona.

    Lupin sends answer events to the asker's socket without writing the asker's ID into the payload. The receiving socket therefore identifies the asker when `job_id` is absent.

    Requires:
        - `data` is the answer event payload from `frame_delivery.read_answer_data`, with any top-level `job_id` already copied in.
        - `persona_id` is the persona whose socket received the frame.

    Ensures:
        - Returns `True` when `data` has a non-empty `notification_id`, a `response_value`, and no `job_id` or a matching `job_id`.
        - Returns `False` when `data` is not a dict, lacks an identifier or answer, or names another asker.

    Raises:
        - nothing
    """
    if not isinstance( data, dict ): return False
    identifier = data.get( "notification_id" )
    if not isinstance( identifier, str ) or not identifier or data.get( "response_value" ) is None: return False
    asker = data.get( "job_id" )
    return asker in ( None, "" ) or asker == persona_id


def asks_for_owed_answers( voice_name ):
    """
    Return whether a persona can ask for owed answers.

    Lupin's route finds owed answers by the persona's voice name alone.

    Ensures:
        - Returns True only when voice_name is a non-empty string.

    Raises:
        - nothing
    """
    return isinstance( voice_name, str ) and bool( voice_name )


def holds_socket( state ):
    """
    Return whether a persona in the given registry state holds its socket.

    A persona holds its socket from the moment the kernel serves, with or without an engine.
    A message arriving for a persona with no engine wakes it.

    Ensures:
        - Returns True for every registry state except `closed`.

    Raises:
        - nothing
    """
    return state != CLOSED


def get_reconnect_bounds( attempt ):
    """
    Return the shortest and longest reconnect wait in seconds for an attempt.

    The base delay scales with each attempt and caps at the maximum delay.
    The returned range spans the upper portion of that base delay.
    Consecutive attempts yield (1, 2), (2, 4), (4, 8), and (5, 10) from the fourth on.

    Requires:
        - attempt is a positive integer counting consecutive reconnect attempts, starting at 1.

    Ensures:
        - Returns a (min_wait, max_wait) tuple in seconds.

    Raises:
        - ValueError when attempt is not an integer, is a bool, or is below 1.
    """
    if not isinstance( attempt, int ) or isinstance( attempt, bool ) or attempt < 1: raise ValueError( "attempt is a whole number, 1 or more" )
    base = min( RECONNECT_INITIAL_DELAY * RECONNECT_BACKOFF_FACTOR ** min( attempt, 64 ), RECONNECT_MAX_DELAY )
    return base * ( 1.0 - RECONNECT_JITTER_FRACTION ), base
