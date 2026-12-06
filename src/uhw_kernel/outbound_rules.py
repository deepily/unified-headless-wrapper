"""
Outbound rules for console levels, document startup checks, and test VM restarts.

Uses the standard library only. The console levels feed `log/mapper.py`. `resolve_documents` runs the documents startup check, and the restart rules serve the test VM.
"""

ALERT  = "alert"
NOTICE = "notice"
INFO   = "info"

LEVEL_OF_ADVICE_UNDELIVERED = NOTICE

DOCUMENT_WORDS     = ( "off", "write", "auto", "upload" )
UPLOAD_UNAVAILABLE = "upload_unavailable"
FOLDERS_UNWRITABLE = "folders_unwritable"
MAXIMUM_RERUNS     = 1


def get_level_of_voice_posted( data ):
    """
    Return the level for a `voice.posted` record based on its HTTP status.

    Requires:
        - `data` is a dict holding the `voice.posted` record's data.

    Ensures:
        - returns the info level when Lupin answered the post (`http_status` is an int from 200 to 299, excluding bools).
        - returns the notice level when the post failed (no answer, or an answer outside 200 to 299).

    Raises:
        - nothing
    """
    status   = data.get( "http_status" )
    answered = isinstance( status, int ) and not isinstance( status, bool ) and 200 <= status <= 299
    return INFO if answered else NOTICE


def resolve_documents( word, check_folders ):
    """
    Resolve the outbound documents mode from the configured word and folder check.

    Requires:
        - word is the value of `kernel voice out documents`
        - check_folders takes no arguments and returns True when both documents folders exist and are writable

    Ensures:
        - returns a dict with keys `mode` ("write" or "off"), `refused` (bool), and `reason` (None, UPLOAD_UNAVAILABLE, or FOLDERS_UNWRITABLE)
        - `off` and `upload` never call check_folders
        - `upload` returns `off` with UPLOAD_UNAVAILABLE until Lupin's upload door exists
        - `write` on unwritable folders is refused, so the kernel does not start
        - `auto` on unwritable folders returns `off` with FOLDERS_UNWRITABLE
        - a non-None reason is written once at the start as one record

    Raises:
        - ValueError when word is outside DOCUMENT_WORDS
    """
    if word not in DOCUMENT_WORDS: raise ValueError( f"kernel voice out documents is one of {', '.join( DOCUMENT_WORDS )}" )
    if word == "off":    return { "mode": "off", "refused": False, "reason": None }
    if word == "upload": return { "mode": "off", "refused": False, "reason": UPLOAD_UNAVAILABLE }
    if check_folders():  return { "mode": "write", "refused": False, "reason": None }
    if word == "write":  return { "mode": "off", "refused": True, "reason": FOLDERS_UNWRITABLE }
    return { "mode": "off", "refused": False, "reason": FOLDERS_UNWRITABLE }


def decide_rerun( failed_on_connection, reruns_so_far ):
    """
    A test on the test VM that met a restart of Lupin's test server.

    Requires:
        - failed_on_connection is True when the failure was a refused or reset connection to the server
        - reruns_so_far counts the reruns this test has already had in this run

    Ensures:
        - returns True only for a connection failure that has not yet been rerun; any other failure stands
    """
    return bool( failed_on_connection ) and reruns_so_far < MAXIMUM_RERUNS


def may_restart_test_server( jobs_of_others_in_flight, deploy_under_way ):
    """
    The reconnect's test, before it restarts the container of Lupin's test server.

    Requires:
        - jobs_of_others_in_flight counts the jobs on the server's test queue that are not this run's own
        - deploy_under_way is True while a deploy is recreating the server

    Ensures:
        - returns True only when nobody else has a job in flight and no deploy is under way
    """
    return jobs_of_others_in_flight == 0 and not deploy_under_way
