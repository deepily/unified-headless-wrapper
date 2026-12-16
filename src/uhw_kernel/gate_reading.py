"""
How one call's command lines are read and matched by the trust gate's reader.

The string reader needs none of this: `gate_rules.build_gate_call` reads its lines on the event loop, as it always has.
Under `acts` the lines are read, and `match_acts` called, once for each call and before `decide`, off the loop and within one budget.
The guard itself and the records are `gate_reader`'s.
"""
import asyncio
from dataclasses import replace

from uhw_kernel.gate_reader import ( ACTS, BUDGET_SECONDS, DECIDING_WORKERS, LATE_READER, GuardPool, build_opaque_act, build_persona_bounds, call_rules,
                                     choose_readers, join_matches, read_guarded )
from uhw_kernel.gate_rules import find_command_texts, find_folder_of

STUCK_KIND         = "gate.reader_stuck"
STUCK_MESSAGE      = "The tool gate's reader is stuck. Every shell command is refused until the kernel is restarted."
STUCK_CARD         = { "message": STUCK_MESSAGE, "priority": "high", "type": "alert" }
LONG_LINE          = "the command line is longer than {limit} bytes"


class GateReading:
    """
    The trust gate's reader and rules as the gate route calls them, for one run of the kernel.
    """

    def __init__( self, setting, trust_gate, cap_bytes, home, key_file, find_main_checkout, write_kernel_record, post_card ):
        """
        Hold what a call is read with, and a deciding pool of its own.

        Requires:
            - setting is `observe` or `acts`; trust_gate offers `read_acts` and `match_acts`.
            - cap_bytes is `kernel gate command line maximum bytes`; key_file is `kernel lupin key file` as written.
            - find_main_checkout( row ) returns the main checkout and reads nothing.
            - write_kernel_record( kind, data ) writes to the kernel's log; post_card( card ) hands a card to the operator.

        Ensures:
            - `decides` is the reader that decides.
        """
        self.setting             = setting
        self.decides             = choose_readers( setting )[ 0 ]
        self.trust_gate          = trust_gate
        self.cap_bytes           = cap_bytes
        self.home                = home
        self.key_file            = key_file
        self.find_main_checkout  = find_main_checkout
        self.write_kernel_record = write_kernel_record
        self.post_card           = post_card
        self.told_stuck          = False
        self.deciding            = GuardPool( DECIDING_WORKERS, "gate-deciding", self.report_stuck )

    def report_stuck( self ):
        """
        Say once, for this run of the kernel, that every deciding worker is held.

        Ensures:
            - The first call writes one `gate.reader_stuck` and posts one card at high priority; later calls do nothing.

        Raises:
            - nothing
        """
        if self.told_stuck: return
        self.told_stuck = True
        self.write_kernel_record( STUCK_KIND, { "workers": DECIDING_WORKERS } )
        self.post_card( dict( STUCK_CARD ) )

    def build_bounds( self, row ):
        """Ensures: the persona's bounds for one call, as `build_persona_bounds` gives them."""
        return build_persona_bounds( row, self.home, self.key_file, self.find_main_checkout( row ) )

    def is_too_long( self, line ):
        """Ensures: True when the line is longer than the cap, counted in bytes of UTF-8."""
        return len( line.encode( "utf-8", "surrogatepass" ) ) > self.cap_bytes

    async def judge_call( self, call, row ):
        """
        Read and match every command line of a call by the trust gate, within one budget.

        Requires:
            - the setting is `acts`; call was built with no acts.

        Ensures:
            - Returns the call with one list of acts for each command line, and the matches joined across the lines.
            - A line over the cap is one opaque act and is not given to the reader; `match_acts` is still called on it.
            - A line the budget does not reach is one opaque act and neither function is called for it.
            - `match_acts` is called only while budget is left.

        Raises:
            - nothing
        """
        folder, lines = find_folder_of( call, row.workspace ), find_command_texts( call )
        if not lines: return replace( call, acts=() ), []
        loop   = asyncio.get_running_loop()
        ends   = loop.time() + BUDGET_SECONDS
        bounds = self.build_bounds( row )
        acts_by_line, matches_by_line = [], []
        for line in lines:
            if self.is_too_long( line ): acts = [ build_opaque_act( line, LONG_LINE.format( limit=self.cap_bytes ), folder ) ]
            elif ends - loop.time() <= 0: acts = [ build_opaque_act( line, LATE_READER, folder ) ]
            else: acts = await read_guarded( self.trust_gate.read_acts, line, folder, self.home, self.deciding, ends - loop.time() )
            acts_by_line.append( acts )
            if ends - loop.time() > 0: matches_by_line.append( await call_rules( self.trust_gate.match_acts, acts, bounds, self.deciding, ends - loop.time() ) )
        return replace( call, acts=tuple( acts_by_line ) ), join_matches( matches_by_line )
