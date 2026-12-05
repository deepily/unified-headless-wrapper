"""
The rulings of 2026-12-05 on the builder's three questions from the inbound test's first runs, and on two of her seats'
readings (row 239 of "Outstanding actions"; the Phase 1 spec's amendment of that date), as code.

  1  a person's message is addressed to an account in Lupin for the engine's address; the sender stays as ruled
  2  a live answer is taken on the persona's own socket; an asker the frame does name must be this persona
  3  a persona with no voice name asks for no owed answers (unchanged); a test that needs them spawns with `TEST_VOICE_NAME`
  4  every persona that is not closed holds a socket
  5  the first reconnect wait is drawn between 1 and 2 seconds: the copied class's figures, read as lupin computes them

Copied from the amendment's reference implementation, with two changes so that nothing can drift: `ENGINE_WORDS` is read from
the registry's `SENDER_LOCAL_PARTS`, which the reference names as its source, and the four reconnect figures are imported from
`lupin_listener_figures`, the copied class's own, rather than written again.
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
    Requires: word is one of ENGINE_WORDS; project is a registry row's project
    Ensures : the address Lupin's web client sends as `target_user` for a persona of that engine in that project: the persona's
              sender up to its `#`. Lupin's door answers 404 unless a user holds it
    Raises  : ValueError for a word that is no engine's, or an empty project
    """
    if word not in ENGINE_WORDS: raise ValueError( f"word is one of {', '.join( ENGINE_WORDS )}, not {word!r}" )
    if not isinstance( project, str ) or not project: raise ValueError( "project is a non-empty string" )
    return ADDRESS_FORM.format( word=word, project=project )


def list_account_addresses( projects, words=ENGINE_WORDS ):
    """
    Ensures: every account a host needs so that a person can write to any kernel persona of those projects, sorted, each once:
             one for each engine's word in each project, shared by all of that engine's personas there
    """
    return sorted( { build_account_address( word, project ) for project in projects for word in words } )


def takes_live_answer( data, persona_id ):
    """
    Requires: data is the answer event's data as `frame_delivery.read_answer_data` gives it (a `job_id` at the frame's top
              already copied in); persona_id is the persona whose socket the frame arrived on
    Ensures : True when the frame holds a notification's identifier and an answer and names no asker, or names this persona.
              Lupin sends the event to the socket named for the asker's identifier and writes no identifier into it
              (measured 2026-12-04), so the socket is the evidence. False for a frame that names another asker, or holds no
              identifier or no answer. Never raises
    """
    if not isinstance( data, dict ): return False
    identifier = data.get( "notification_id" )
    if not isinstance( identifier, str ) or not identifier or data.get( "response_value" ) is None: return False
    asker = data.get( "job_id" )
    return asker in ( None, "" ) or asker == persona_id


def asks_for_owed_answers( voice_name ):
    """Ensures: True only for a persona with a voice name; Lupin's route finds owed answers by that name alone (unchanged)."""
    return isinstance( voice_name, str ) and bool( voice_name )


def holds_socket( state ):
    """
    Ensures: True for every registry state but `closed`: a persona holds its socket from the moment the kernel serves, with or
             without an engine, and a message that arrives for one with no engine wakes it
    """
    return state != CLOSED


def get_reconnect_bounds( attempt ):
    """
    Requires: attempt is the count of reconnect attempts in a row, already raised for this one (1 for the first wait)
    Ensures : ( the shortest wait, the longest wait ) in seconds, as lupin's class and the build's copy compute them: the base
              is the initial delay doubled once for each attempt and never above the maximum; the wait is drawn from the base's
              upper half. So ( 1, 2 ) first, then ( 2, 4 ), ( 4, 8 ), and ( 5, 10 ) from the fourth on
    Raises  : ValueError for an attempt below 1
    """
    if not isinstance( attempt, int ) or isinstance( attempt, bool ) or attempt < 1: raise ValueError( "attempt is a whole number, 1 or more" )
    base = min( RECONNECT_INITIAL_DELAY * RECONNECT_BACKOFF_FACTOR ** min( attempt, 64 ), RECONNECT_MAX_DELAY )
    return base * ( 1.0 - RECONNECT_JITTER_FRACTION ), base
