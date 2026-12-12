"""
Acceptance tests for the gate's decision and its record.

The reference module's 28 tests, with the module under test being the kernel's `gate`.
The plan's cells add one canonical-digest helper shared with `settings_digest`, and a `compute_settings_digest` that is unchanged.
"""
import hashlib, unittest

from pathlib import Path

from uhw_kernel import control_api, gate
from uhw_kernel.gate import ASK, ENFORCE, OBSERVE, OFF, Rule
from uhw_kernel.settings_digest import compute_settings_digest


def match_shell( word, reason ):
    """Run match shell."""
    return lambda call, row: reason if call[ "tool" ] == "shell" and word in call[ "arguments" ][ "command" ] else None

def match_tool( tool, reason ):
    """Run match tool."""
    return lambda call, row: reason if call[ "tool" ] == tool else None

def build_call( command="ls", tool="shell" ):
    """Run build call."""
    return { "tool": tool, "arguments": { "command": command, "cwd": "/w" } }

CONTRACT_SENTENCE = "This persona was launched under an older contract; it is being re-spun."
ROW      = { "role": "implementer", "client_api": 1 }
OLD_ROW  = { "role": "implementer", "client_api": None }
CONTRACT = Rule( "contract", ENFORCE, lambda call, row: CONTRACT_SENTENCE if row[ "client_api" ] is None else None )
UNKNOWN  = Rule( "unknown_builtin_tool", ENFORCE, lambda call, row: "built-in tool not in the agy table: swarm" if call[ "tool" ] == "other" else None )
SUBAGENT = Rule( "no_subagents", ENFORCE, match_tool( "subagent", "this role does not delegate to in-process subagents; ask your manager for a persona" ) )
LIVENESS = Rule( "liveness", ENFORCE, match_shell( "systemctl stop", "this would stop the kernel or Lupin" ) )
HISTORY  = Rule( "history", ASK, match_shell( "push --force", "ASK-TEXT-FROM-THE-SPEC" ) )
PRINTING = Rule( "credential_print", OBSERVE, match_shell( "printenv", "this prints a credential" ) )
WRITTEN  = [ PRINTING, HISTORY, LIVENESS, SUBAGENT, UNKNOWN, CONTRACT ]          # written backwards, on purpose


class TheIdentifierAndTheDigest( unittest.TestCase ):
    """The tests of the identifier and the digest."""

    def test_the_identifier_form( self ):
        """Verify the identifier form."""
        self.assertEqual( gate.mint_call_id( lambda count: "0a1b2c3d4e5f"[ :count ] ), "g-0a1b2c3d4e5f" )
        for bad in ( "0A1B2C3D4E5F", "0a1b2c", "0a1b2c3d4e5g" ):
            with self.assertRaises( ValueError ): gate.mint_call_id( lambda count: bad )

    def test_the_digest_of_a_fixed_call_is_a_fixed_value( self ):
        """Verify the digest of a fixed call is a fixed value."""
        arguments = { "cwd": "/w", "command": "echo café" }
        text      = '{"command":"echo café","cwd":"/w"}'
        self.assertEqual( gate.digest_arguments( arguments ), hashlib.sha256( text.encode( "utf-8" ) ).hexdigest() )
        self.assertEqual( gate.digest_arguments( arguments ), gate.digest_arguments( dict( reversed( list( arguments.items() ) ) ) ) )   # the keys' order does not matter
        self.assertEqual( gate.digest_arguments( {} ), "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" )
        self.assertNotEqual( gate.digest_arguments( arguments ), gate.digest_arguments( { **arguments, "cwd": "/x" } ) )


class TheOrder( unittest.TestCase ):
    """The tests of the order."""

    def test_refusing_rules_first_whatever_the_written_order( self ):
        """Verify refusing rules first whatever the written order."""
        names = [ rule.name for rule in gate.order_rules( WRITTEN ) ]
        self.assertEqual( names, [ "contract", "unknown_builtin_tool", "liveness", "no_subagents", "history", "credential_print" ] )

    def test_off_is_not_read( self ):
        """Verify off is not read."""
        raised = Rule( "never", OFF, lambda call, row: 1 / 0 )
        self.assertNotIn( "never", [ rule.name for rule in gate.order_rules( WRITTEN + [ raised ] ) ] )
        self.assertTrue( gate.decide( [ raised ], build_call(), ROW ).allowed )

    def test_an_observe_rule_never_shadows_a_refusal( self ):
        """Verify an observe rule never shadows a refusal."""
        both = build_call( "printenv && git push --force" )
        observing_first = [ Rule( "credential_print", OBSERVE, PRINTING.match ), HISTORY ]
        decision = gate.decide( observing_first, both, ROW )
        self.assertEqual( ( decision.allowed, decision.rule, decision.kind ), ( False, "history", gate.GATE_DENY ) )
        decision = gate.decide( [ PRINTING, LIVENESS ], build_call( "printenv; systemctl stop lupin" ), ROW )
        self.assertEqual( ( decision.allowed, decision.rule ), ( False, "liveness" ) )

    def test_enforce_before_ask_and_the_contract_before_all( self ):
        """Verify enforce before ask and the contract before all."""
        self.assertEqual( gate.decide( WRITTEN, build_call( "git push --force; systemctl stop x" ), ROW ).rule, "liveness" )
        self.assertEqual( gate.decide( WRITTEN, build_call( "systemctl stop x" ), OLD_ROW ).rule, "contract" )
        self.assertEqual( gate.decide( WRITTEN, build_call( tool="other" ), OLD_ROW ).rule, "contract" )

    def test_a_mode_no_table_names_and_a_first_rule_not_in_enforce_are_errors( self ):
        """Verify a mode no table names and a first rule not in enforce are errors."""
        with self.assertRaises( ValueError ): gate.order_rules( [ Rule( "x", "warn", None ) ] )
        with self.assertRaises( ValueError ): gate.order_rules( [ Rule( "contract", OBSERVE, None ) ] )


class TheDecisionAndItsReply( unittest.TestCase ):
    """The tests of the decision and its reply."""

    def test_no_match_allows( self ):
        """Verify no match allows."""
        decision = gate.decide( WRITTEN, build_call(), ROW )
        self.assertEqual( decision, gate.Decision( True, None, "allow", None, None, gate.GATE_ALLOW ) )
        self.assertEqual( gate.build_reply( decision ), { "allow": True, "reason": None, "rule": None, "mode": "allow" } )

    def test_enforce_refuses_with_the_rule_named( self ):
        """Verify enforce refuses with the rule named."""
        decision = gate.decide( WRITTEN, build_call( tool="subagent" ), ROW )
        self.assertEqual( gate.build_reply( decision ), { "allow": False, "rule": "no_subagents", "mode": "enforce",
            "reason": "no_subagents: this role does not delegate to in-process subagents; ask your manager for a persona" } )
        self.assertEqual( gate.decide( WRITTEN, build_call( tool="other" ), ROW ).reason, "unknown_builtin_tool: built-in tool not in the agy table: swarm" )

    def test_the_contract_sentence_stands_unprefixed( self ):
        """Verify the contract sentence stands unprefixed."""
        self.assertEqual( gate.decide( WRITTEN, build_call(), OLD_ROW ).reason, CONTRACT_SENTENCE )

    def test_observe_allows_and_says_what_would_have_been_refused( self ):
        """Verify observe allows and says what would have been refused."""
        decision = gate.decide( WRITTEN, build_call( "printenv" ), ROW )
        self.assertEqual( ( decision.allowed, decision.rule, decision.mode, decision.kind ), ( True, "credential_print", "observe", gate.GATE_WOULD_DENY ) )
        self.assertEqual( decision.reason, "credential_print: this prints a credential" )
        self.assertIsNone( gate.build_reply( decision )[ "reason" ] )                       # the engine is told nothing

    def test_ask_with_no_store_refuses_plainly( self ):
        """Verify ask with no store refuses plainly."""
        decision = gate.decide( WRITTEN, build_call( "git push --force" ), ROW )
        self.assertEqual( gate.build_reply( decision ), { "allow": False, "rule": "history", "mode": "ask",
            "reason": "history: this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it" } )
        self.assertEqual( decision.kind, gate.GATE_DENY )

    def test_ask_in_each_state_of_the_ticket_and_never_waits( self ):
        """Verify ask in each state of the ticket and never waits."""
        call, expected = build_call( "git push --force" ), { gate.OPENED: ( False, gate.GATE_ASK ), gate.PENDING: ( False, gate.GATE_DENY ),
                                                             gate.REFUSED: ( False, gate.GATE_DENY ), gate.APPROVED: ( True, gate.GATE_ALLOW ) }
        for state, ( allow, kind ) in expected.items():
            decision = gate.decide( WRITTEN, call, ROW, state, "t-17" )
            self.assertEqual( ( decision.allowed, decision.kind, decision.ticket, decision.mode ), ( allow, kind, "t-17", "ask" ), state )
            self.assertEqual( gate.build_reply( decision )[ "ticket" ], "t-17" )
            self.assertEqual( gate.build_reply( decision )[ "reason" ], None if allow else "ASK-TEXT-FROM-THE-SPEC" )
        with self.assertRaises( ValueError ): gate.decide( WRITTEN, call, ROW, gate.OPENED, None )
        with self.assertRaises( ValueError ): gate.decide( WRITTEN, call, ROW, "waiting", "t-17" )

    def test_every_mode_value_is_produced( self ):
        """Verify every mode value is produced."""
        calls = [ build_call(), build_call( tool="subagent" ), build_call( "git push --force" ), build_call( "printenv" ) ]
        self.assertEqual( { gate.decide( WRITTEN, call, ROW ).mode for call in calls }, { "allow", "enforce", "ask", "observe" } )


class TheRecord( unittest.TestCase ):
    """The tests of the record."""

    def build( self, call, row=ROW, state=gate.NO_STORE, ticket=None, **more ):
        """Run build."""
        decision = gate.decide( WRITTEN, call, row, state, ticket )
        return gate.build_record( decision, "g-0a1b2c3d4e5f", row[ "role" ], call[ "tool" ], "run_command", call[ "arguments" ], **more )

    def test_an_allow_with_no_rule( self ):
        """Verify an allow with no rule."""
        call = build_call()
        kind, fields, durable = self.build( call, step=19, conversation_id="c-1" )
        self.assertEqual( ( kind, durable ), ( "gate.allow", False ) )
        self.assertEqual( fields, { "rule": None, "role": "implementer", "tool": "shell", "engine_tool": "run_command", "call_id": "g-0a1b2c3d4e5f",
                                    "args_sha256": gate.digest_arguments( call[ "arguments" ] ), "mode": "allow", "step": 19, "conversation_id": "c-1", "from_subagent": False } )

    def test_each_kind_its_fields_and_whether_it_is_synced( self ):
        """Verify each kind its fields and whether it is synced."""
        always = { "rule", "role", "tool", "engine_tool", "call_id", "args_sha256", "mode", "from_subagent" }
        cases  = [ ( build_call( tool="subagent" ), gate.NO_STORE, None, "gate.deny", True, always | { "reason" } ),
                   ( build_call( "printenv" ), gate.NO_STORE, None, "gate.would_deny", False, always | { "reason" } ),
                   ( build_call( "git push --force" ), gate.OPENED, "t-17", "gate.ask", True, always | { "reason", "ticket" } ),
                   ( build_call( "git push --force" ), gate.PENDING, "t-17", "gate.deny", True, always | { "reason", "ticket" } ),
                   ( build_call( "git push --force" ), gate.APPROVED, "t-17", "gate.allow", False, always | { "ticket" } ),
                   ( build_call( "git push --force" ), gate.NO_STORE, None, "gate.deny", True, always | { "reason" } ) ]
        for call, state, ticket, kind, durable, names in cases:
            found_kind, fields, found_durable = self.build( call, state=state, ticket=ticket )
            self.assertEqual( ( found_kind, found_durable, set( fields ) ), ( kind, durable, names ), ( kind, state ) )

    def test_one_record_for_each_call( self ):
        """Verify one record for each call."""
        self.assertEqual( len( self.build( build_call( "printenv && git push --force" ) ) ), 3 )    # one ( kind, fields, durable ), never a list


class TheRecordOfAKeptLine( unittest.TestCase ):
    """The tests of the record of a kept line."""

    def test_the_kept_time_is_carried_as_decided_at( self ):
        """Verify the kept time is carried as decided at."""
        self.assertEqual( gate.build_unreachable_record( { "decision": "deny", "waited_ms": 30000, "at": "2026-12-10T16:05:11-05:00" } ),
                          { "decision": "deny", "waited_ms": 30000, "decided_at": "2026-12-10T16:05:11-05:00" } )

    def test_a_line_with_no_time_gives_an_empty_decided_at_and_the_field_is_always_present( self ):
        """Verify a line with no time gives an empty decided at and the field is always present."""
        for line in ( { "decision": "allow", "waited_ms": 0, "at": None }, { "decision": "allow", "waited_ms": 0 }, { "decision": "allow", "waited_ms": 0, "at": " " } ):
            self.assertEqual( gate.build_unreachable_record( line ), { "decision": "allow", "waited_ms": 0, "decided_at": None } )


class TheTextsAPersonaReads( unittest.TestCase ):
    """The tests of the texts a persona reads."""

    def test_each_of_the_four_reasons_says_what_may_not_be_done_and_what_to_do_instead( self ):
        """Verify each of the four reasons says what may not be done and what to do instead."""
        self.assertEqual( set( gate.REASONS ), { "database", "liveness", "no_subagents", "engine_login" } )
        for rule, reason in gate.REASONS.items():
            self.assertIn( "may not", reason, rule )
            self.assertTrue( "ask your manager" in reason, rule )

    def test_the_contract_sentence_says_the_turn_is_finished_first( self ):
        """Verify the contract sentence says the turn is finished first."""
        self.assertIn( "refused until this turn ends", gate.CONTRACT_SENTENCE )
        self.assertNotIn( "is being restarted", gate.CONTRACT_SENTENCE )

    def test_an_unknown_tool_with_no_entry_points_to_the_list_and_the_manager( self ):
        """Verify an unknown tool with no entry points to the list and the manager."""
        self.assertEqual( gate.build_unknown_tool_reason( "code_search" ),
            "the tool code_search is not one a persona may use on this engine; use the tools on your list, or ask your manager" )

    def test_an_entry_points_to_the_plain_channel_until_the_persona_has_lupins_tool( self ):
        """Verify an entry points to the plain channel until the persona has lupins tool."""
        entry = { "lupin_tool": "ask_multiple_choice", "plain": gate.PLAIN_CHANNEL }
        self.assertEqual( gate.build_unknown_tool_reason( "ask_question", entry ),
            "the tool ask_question is not one a persona may use on this engine; end your turn with the question in your reply; the operator hears it" )
        self.assertEqual( gate.build_unknown_tool_reason( "ask_question", entry, tool_list=( "ask_multiple_choice", ) ),
            "the tool ask_question is not one a persona may use on this engine; use Lupin's ask_multiple_choice instead" )

    def test_an_entry_with_no_tool_of_lupins_keeps_its_plain_words_whatever_the_list( self ):
        """Verify an entry with no tool of lupins keeps its plain words whatever the list."""
        entry = { "lupin_tool": None, "plain": "ask your manager for another persona" }
        self.assertTrue( gate.build_unknown_tool_reason( "swarm", entry, tool_list=( "spawn_sessions", ) ).endswith( "; ask your manager for another persona" ) )


class TheIdentifiersOfACall( unittest.TestCase ):
    """The tests of the identifiers of a call."""

    def build( self, **identifiers ):
        """Run build."""
        decision = gate.Decision( True, None, gate.ALLOW, None )
        return gate.build_record( decision, "g-0123456789ab", "implementer", "shell", "run_command", { "command": "ls" }, **identifiers )[ 1 ]

    def test_the_engines_identifier_is_kept_beside_the_gates( self ):
        """Verify the engines identifier is kept beside the gates."""
        fields = self.build( engine_call_id="toolu_01", conversation_id="c-1", root_conversation_id="c-1" )
        self.assertEqual( ( fields[ "call_id" ], fields[ "engine_call_id" ], fields[ "root_conversation_id" ] ), ( "g-0123456789ab", "toolu_01", "c-1" ) )
        self.assertIs( fields[ "from_subagent" ], False )

    def test_a_conversation_that_differs_from_its_root_is_a_subagents( self ):
        """Verify a conversation that differs from its root is a subagents."""
        self.assertIs( self.build( conversation_id="c-2", root_conversation_id="c-1" )[ "from_subagent" ], True )

    def test_a_parent_conversation_is_a_subagents( self ):
        """Verify a parent conversation is a subagents."""
        fields = self.build( conversation_id="c-2", parent_conversation_id="c-1" )
        self.assertIs( fields[ "from_subagent" ], True ); self.assertEqual( fields[ "parent_conversation_id" ], "c-1" )

    def test_a_call_with_no_identifier_of_the_engines_carries_none( self ):
        """Verify a call with no identifier of the engines carries none."""
        fields = self.build()
        for name in ( "engine_call_id", "root_conversation_id", "parent_conversation_id" ): self.assertNotIn( name, fields )
        self.assertIs( fields[ "from_subagent" ], False )


class OneCanonicalFormForTheKernel( unittest.TestCase ):
    """The tests of the shared digest helper and of the caller's word on a record."""

    def test_the_gate_holds_no_canonical_json_of_its_own( self ):
        """
        Verify `gate.py` calls the helper beside `compute_settings_digest`.

        Does not dump sorted JSON itself.
        """
        source = ( Path( gate.__file__ ) ).read_text( encoding="utf-8" )
        self.assertNotIn( "sort_keys", source )
        settings_source = ( Path( gate.__file__ ).parent / "settings_digest.py" ).read_text( encoding="utf-8" )
        self.assertIn( "sort_keys", settings_source )

    def test_the_digest_of_a_fixed_call_is_a_fixed_value_and_the_settings_digest_is_unchanged( self ):
        """
        Verify a fixed call's digest.

        The settings digest of the existing test's pairs keep their values.
        """
        self.assertEqual( gate.digest_arguments( { "command": "ls -l", "cwd": "/w" } ), hashlib.sha256( b'{"command":"ls -l","cwd":"/w"}' ).hexdigest() )
        self.assertEqual( gate.digest_arguments( { "name": "caf\u00e9" } ), hashlib.sha256( '{"name":"caf\u00e9"}'.encode( "utf-8" ) ).hexdigest() )
        self.assertEqual( compute_settings_digest( {} ), "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" )

    def test_every_word_identify_caller_can_return_is_in_the_identities( self ):
        """Verify the identities `identify_caller` returns are those of `caller_word.IDENTITIES`."""
        from uhw_kernel import caller_word
        witnessed = control_api.identify_caller( 41, "cli/1 api=1", cgroup_text="0::/user.slice/lupin-persona-a1b2c3d4.scope\n" )
        asserted  = control_api.identify_caller( None, "cli/1 api=1", "a1b2c3d4", host_can_scope=False )
        declared  = control_api.identify_caller( None, "cli/1 api=1", None, host_can_scope=True )
        for caller in ( witnessed, asserted, declared ): self.assertIn( caller.identity, caller_word.IDENTITIES )
        self.assertEqual( { witnessed.identity, asserted.identity, declared.identity }, set( caller_word.IDENTITIES ) )


if __name__ == "__main__":
    unittest.main()
