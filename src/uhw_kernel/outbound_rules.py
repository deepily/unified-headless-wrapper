"""
Row 216 (2026-12-02): the small rules ruled before phase 4's outbound part. Standard library only.

Copied from the Phase 1 spec's amendment of 2026-12-02 (row 216), "Reference implementation", with only
the layout brought under the house style. The console levels feed `log/mapper.py` (rulings 10 and 11);
`resolve_documents` is the documents start check (ruling 14); the restart rules serve the test VM (rulings 2 and 3).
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
    Requires:
        - data is the `voice.posted` record's data, a dict

    Ensures:
        - returns INFO when Lupin answered the post (`http_status` a whole number from 200 to 299)
        - returns NOTICE for a post that failed: no answer, or an answer outside 200 to 299
    """
    status   = data.get( "http_status" )
    answered = isinstance( status, int ) and not isinstance( status, bool ) and 200 <= status <= 299
    return INFO if answered else NOTICE


def resolve_documents( word, check_folders ):
    """
    Requires:
        - word is the value of `kernel voice out documents`
        - check_folders is called with nothing and returns True when both documents folders exist and can be written to

    Ensures:
        - returns { "mode": "write" | "off", "refused": bool, "reason": None | UPLOAD_UNAVAILABLE | FOLDERS_UNWRITABLE }
        - `off` and `upload` never call check_folders; `upload` runs `off` with a reason, until Lupin's upload door exists
        - `write` on folders that cannot be written to is refused: the kernel does not start
        - `auto` on such folders runs `off` with a reason
        - a reason that is not None is written once at the start, as one record

    Raises:
        - ValueError for a word outside DOCUMENT_WORDS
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
