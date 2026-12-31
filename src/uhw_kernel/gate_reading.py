"""
How one call's command lines are read and matched by the trust gate's reader.

The string reader needs none of this: `gate_rules.build_gate_call` reads its lines on the event loop, as it always has.
Under `acts` the lines are read, and `match_acts` called, once for each call and before `decide`, off the loop and within one budget.
Under `observe` and `acts` a write or an edit of a file is put to `match_file_call` in the same way.
Under `observe` and `acts` the witness, the whole gate as the other setting would run it, runs after the reply and decides nothing.
The guard itself and the records are `gate_reader`'s.
"""
import asyncio
from dataclasses import replace

from uhw_kernel.gate import ALLOW, find_match
from uhw_kernel.gate_reader import ( ACTS, BUDGET_SECONDS, DECIDING_WORKERS, FILE_SHAPES, LATE_READER, NO_ACTS, NO_COMMAND, NO_MATCHES, NOT_ASKED, STRINGS, WITNESS_WORKERS, Act, GuardPool, LateCall,
                                     build_failed_match, build_opaque_act, build_persona_bounds, call_guarded_rules, call_rules, choose_readers, copy_matches, copy_records,
                                     find_witness_difference, join_matches, read_guarded, read_strings )
from uhw_kernel.gate_rules import build_call_table, find_command_texts, find_folder_of, find_shapes

STUCK_KIND         = "gate.reader_stuck"
DISAGREEMENT_KIND  = "gate.reader_disagreement"
LATE_WITNESS       = f"the witness took longer than {BUDGET_SECONDS} seconds"
STUCK_MESSAGE      = "The tool gate's reader is stuck. Every shell command is refused until the kernel is restarted."
STUCK_CARD         = { "message": STUCK_MESSAGE, "priority": "high", "type": "alert" }
LONG_LINE          = "the command line is longer than {limit} bytes"


class WitnessFailed( Exception ):
    """The witness could not judge the call; the message says why."""


class GateReading:
    """
    The trust gate's reader and rules as the gate route calls them, for one run of the kernel.
    """

    def __init__( self, setting, trust_gate, cap_bytes, home, key_file, find_main_checkout, write_kernel_record, post_card,
                  witness_rules=(), write_persona_record=None ):
        """
        Hold what a call is read with, and two pools: the deciding pool and the witness's.

        Requires:
            - setting is `observe` or `acts`; trust_gate offers `read_acts`, `match_acts` and `match_file_call`.
            - cap_bytes is `kernel gate command line maximum bytes`; key_file is `kernel lupin key file` as written.
            - find_main_checkout( row ) returns the main checkout and reads nothing.
            - write_kernel_record( kind, data ) writes to the kernel's log; post_card( card ) hands a card to the operator.
            - witness_rules is the table of the setting not deciding; write_persona_record( persona_id, kind, data ) writes to a persona's log.

        Ensures:
            - `decides` is the reader that decides and `witness` the one beside it.
        """
        self.setting             = setting
        self.decides, self.witness = choose_readers( setting )
        self.trust_gate          = trust_gate
        self.cap_bytes           = cap_bytes
        self.home                = home
        self.key_file            = key_file
        self.find_main_checkout  = find_main_checkout
        self.write_kernel_record = write_kernel_record
        self.post_card           = post_card
        self.told_stuck          = False
        self.deciding            = GuardPool( DECIDING_WORKERS, "gate-deciding", self.report_stuck )
        self.witnessing          = GuardPool( WITNESS_WORKERS, "gate-witness" )
        self.witness_rules       = witness_rules
        self.write_persona_record = write_persona_record
        self.witness_tasks       = set()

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
            - A line whose rules are not asked for want of time, whatever its acts are, gets one match of `gate_rules_failed`, with `NOT_ASKED`.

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
            else:                      matches_by_line.append( [ build_failed_match( NOT_ASKED ) ] )
        return replace( call, acts=tuple( acts_by_line ) ), join_matches( matches_by_line )

    async def judge_file_call( self, call, row ):
        """
        Put each write or edit of a call to the trust gate's `match_file_call`, within one budget.

        Requires:
            - the setting is `observe` or `acts`.

        Ensures:
            - Returns the matches, joined; an empty list for a call that writes and edits no file.
            - A function that is missing, raises, is late or returns anything but a list of matches gives one match of `gate_rules_failed`.

        Raises:
            - nothing
        """
        shapes = find_shapes( call, FILE_SHAPES )
        if not shapes: return []
        loop   = asyncio.get_running_loop()
        ends   = loop.time() + BUDGET_SECONDS
        bounds = self.build_bounds( row )
        found  = []
        for shape in shapes:
            if ends - loop.time() <= 0: found.append( [ build_failed_match( NOT_ASKED ) ] )
            else: found.append( await call_guarded_rules( lambda: self.match_file_shape( shape, bounds ), self.deciding, ends - loop.time() ) )
        return join_matches( found )

    def match_file_shape( self, shape, bounds ):
        """Ensures: what `match_file_call` returns for one write or edit, on a pool's thread."""
        return self.trust_gate.match_file_call( shape[ "shape" ], shape[ "arguments" ][ "path" ], bounds )

    async def start_witness( self, call, row, decision, call_id, args_sha256 ):
        """
        Start the witness of a decided call as a task of the kernel.

        Requires:
            - the deciding verdict is fixed; call_id and args_sha256 are the deciding record's.

        Ensures:
            - Returns the task, which is held until it ends.

        Raises:
            - nothing
        """
        task = asyncio.ensure_future( self.run_witness( call, row, decision, call_id, args_sha256 ) )
        self.witness_tasks.add( task )
        task.add_done_callback( self.witness_tasks.discard )
        return task

    async def run_witness( self, call, row, decision, call_id, args_sha256 ):
        """
        Judge the call as the other setting would, and record a difference or a failure.

        Ensures:
            - The witness reads and matches on its own pool within its own budget; a witness that finds no free worker is late.
            - A difference in the deciding rule or its mode, or a witness that fails, writes one `gate.reader_disagreement`
              with `call_id` and `args_sha256` and no text; agreement writes nothing.
            - It opens no ticket, settles nothing, writes no call record and decides nothing.

        Raises:
            - nothing
        """
        fields = { "setting": self.setting, "call_id": call_id, "args_sha256": args_sha256, "decided_rule": decision.rule, "decided_mode": decision.mode }
        try:
            bounds  = self.build_bounds( row )
            verdict = await self.witnessing.run_call( lambda: self.find_witness_verdict( call, row, bounds ), BUDGET_SECONDS )
        except LateCall: fields[ "failure" ] = LATE_WITNESS
        except WitnessFailed as failure: fields[ "failure" ] = str( failure )
        except Exception as error: fields[ "failure" ] = f"the witness raised {type( error ).__name__}"
        else:
            if find_witness_difference( ( decision.rule, decision.mode ), verdict ) is None: return
            fields[ "witness_rule" ], fields[ "witness_mode" ] = verdict
        self.write_persona_record( row.persona_id, DISAGREEMENT_KIND, fields )

    def find_witness_verdict( self, call, row, bounds ):
        """
        Return the witness's ( rule, mode ) for a call; runs on the witness's thread.

        Ensures:
            - Under `acts` the string reader and the strings table, with no `match_acts`; under `observe` the trust gate's
              reader, the `acts` table and the matches.
            - Under `observe` a line that is not blank and that the reader reads to an empty list is one opaque act for the whole line,
              with the reason `NO_COMMAND` and the folder given, as `acts` judges it; a blank line keeps its empty list.

        Raises:
            - WitnessFailed for a line over the cap, or a wrong return from the trust gate
            - whatever the trust gate's functions raise
        """
        folder, lines = find_folder_of( call, row.workspace ), find_command_texts( call )
        acts_by_line, matches_by_line = [], []
        for line in lines:
            if self.witness == STRINGS:
                acts_by_line.append( read_strings( line, folder, self.home ) )
                continue
            if self.is_too_long( line ): raise WitnessFailed( LONG_LINE.format( limit=self.cap_bytes ) )
            acts = copy_records( self.trust_gate.read_acts( line, folder, self.home ), Act )
            if acts is None: raise WitnessFailed( NO_ACTS )
            if acts == [] and line.strip(): acts = [ build_opaque_act( line, NO_COMMAND, folder ) ]
            matches = copy_matches( self.trust_gate.match_acts( acts, bounds ) )
            if matches is None: raise WitnessFailed( NO_MATCHES )
            acts_by_line.append( acts )
            matches_by_line.append( matches )
        for shape in find_shapes( call, FILE_SHAPES ) if self.witness == ACTS else ():
            matches = copy_matches( self.match_file_shape( shape, bounds ) )
            if matches is None: raise WitnessFailed( NO_MATCHES )
            matches_by_line.append( matches )
        judged = replace( call, acts=tuple( acts_by_line ) )
        rule, reason = find_match( build_call_table( self.witness_rules, judged, join_matches( matches_by_line ) ), judged, row )
        return ( None, ALLOW ) if rule is None else ( rule.name, rule.mode )
