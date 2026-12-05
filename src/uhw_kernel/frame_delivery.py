"""
frame_delivery.py: what the kernel does with a frame its persona's socket has read (the plan of stage 2, Section E).

PLACEHOLDER from Seat 1 (the socket). Seat 2 owns the real module, which replaces this file at the merge: it filters the frame
(`socket_frames.py`), routes it to its persona, writes it once to the inbox and runs the turn, takes the persona's own answers and
acknowledges them. The contract Seat 1 builds to, given by María:

    async def deliver_frame( host, persona_id, event_type, event_data )  ->  a word, or None
        host        the PersonaHost; persona_id the persona whose socket read the frame
        event_type  the frame's `type`; event_data the whole frame, the parsed JSON object
        returns     one short word naming what became of the frame, or None; never raises

`PersonaHost.deliver_frame` delegates here, and each persona's socket calls that method for every frame it reads except the
keep-alive ping, which the copied listener answers itself. The socket catches and logs anything this function raises.
"""


async def deliver_frame( host, persona_id, event_type, event_data ):
    """
    Requires:
        - host is the PersonaHost; persona_id is a persona whose socket is held; event_type is a text; event_data the frame's object

    Ensures:
        - the placeholder does nothing and returns None
    """
    return None
