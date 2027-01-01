"""
The two ways a message can be delivered twice or skipped, each shown failing as built.

Neither is closed by these cases.
"""
from uhw_kernel.inbox import LEDGER_CAPACITY
from uhw_kernel.tests.test_inbox import make_inbox, make_voice


def test_an_id_older_than_the_ledgers_five_hundred_is_delivered_again( tmp_path ):
    """
    Ensures:
        - an id older than the ledgers five hundred is delivered again
    """
    inbox, _ = make_inbox( tmp_path )
    first    = make_voice( notification_id="first" )
    inbox.ledger.acknowledge( [ first ] + [ make_voice( notification_id=f"later-{number}" ) for number in range( LEDGER_CAPACITY - 1 ) ] )
    assert inbox.receive( first, "pull" ) is False                                      # still among the 500
    inbox.ledger.acknowledge( [ make_voice( notification_id="one-more" ) ] )
    assert inbox.receive( first, "pull" ) is True                                       # dropped from the ledger, so taken as new


def test_a_rebuilt_ledger_reads_past_a_direct_message_that_was_never_written( tmp_path ):
    """
    Ensures:
        - a rebuilt ledger reads past a direct message that was never written
    """
    inbox, _ = make_inbox( tmp_path )
    inbox.ledger.load( lambda: [ { "kind": "inbox.received", "timestamp": "2026-12-01T13:02:40.000000-05:00", "data": { "notification_id": "unwritten", "kind": "dm" } } ] )
    assert inbox.ledger.has_seen( "unwritten" ) is False
    asked = []
    inbox.catch_up( lambda since: [], lambda since: asked.append( since ) or [] )
    assert asked == [ "2026-12-01T13:02:40.000000-05:00" ]                              # the pull asks for what is newer than the message itself
