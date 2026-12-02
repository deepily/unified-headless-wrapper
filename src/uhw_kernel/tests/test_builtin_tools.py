import unittest
from uhw_kernel.builtin_tools import ( validate_tool_list, ToolListError, list_expected_tools, is_known_to_gate, get_canonical_name,
                            build_gate_shapes, find_names_in_reply, compare_vetting_reply, find_unknown, note_unknown,
                            build_unknown_tool_record, UNKNOWN_TOOL_RULE, UNKNOWN_TOOLS_SEEN, VETTING_PROMPT, TOOL_SERVER_CALL )

AGY_REPLY    = "The tool `grep_search` is not available in my toolset (only `read_file` and `manage_task` are provided)."
JETSKI_REPLY = "The only tools declared here are `read_file`, `edit_file`, and `manage_task`."


class ToolList( unittest.TestCase ):
    def test_current_names_pass( self ):
        names = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
        self.assertEqual( validate_tool_list( "agy", names ), names )
        self.assertEqual( validate_tool_list( "jetski", [ "run_command", "read_file", "invoke_subagent" ] )[ 2 ], "invoke_subagent" )

    def test_retired_alias_names_its_current_name( self ):
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "view_file" ] )
        self.assertIn( "write read_file", str( caught.exception ) )

    def test_alias_beside_current_name_is_refused_before_the_engine_sees_it( self ):
        with self.assertRaises( ToolListError ): validate_tool_list( "jetski", [ "view_file", "read_file" ] )

    def test_retired_no_op_is_refused( self ):
        for name in ( "notebook_edit", "grep_search", "find_by_name", "list_dir", "read_url_content", "code_search" ):
            with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", name ] )
            self.assertIn( "delivers no tool", str( caught.exception ) )

    def test_manage_task_is_never_listed( self ):
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "run_command", "manage_task" ] )
        self.assertIn( "arrives with run_command", str( caught.exception ) )

    def test_ungranted_tools_and_unknown_names( self ):
        for name in ( "generate_image", "skill_search", "call_mcp_tool", "uhw_no_such_tool_7731", "ask_question" ):
            with self.assertRaises( ToolListError ): validate_tool_list( "jetski", [ name ] )

    def test_duplicate_and_every_fault_reported( self ):
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", "read_file", "view_file", "bogus" ] )
        text = str( caught.exception )
        for part in ( "listed twice", "retired; write read_file", "bogus: not in the agy table" ): self.assertIn( part, text )

    def test_unknown_engine( self ):
        with self.assertRaises( ToolListError ): validate_tool_list( "other", [ "read_file" ] )


class Expected( unittest.TestCase ):
    def test_manage_task_follows_run_command( self ):
        self.assertIn( "manage_task", list_expected_tools( [ "run_command", "read_file" ] ) )
        self.assertNotIn( "manage_task", list_expected_tools( [ "read_file" ] ) )


class Gate( unittest.TestCase ):
    def test_unknown_builtin_is_denied_with_its_name( self ):
        for name in ( "generate_image", "skill_search", "grep_search", "moma_search", "some_new_tool" ):
            verdict, reason = build_gate_shapes( "jetski", name, {} )
            self.assertEqual( verdict, "deny" ); self.assertIn( name, reason )

    def test_known_names( self ):
        for name in ( "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent",
                      "manage_task", "view_file", "write_to_file", "replace_file_content", "call_mcp_tool" ):
            self.assertTrue( is_known_to_gate( "agy", name ), name )

    def test_alias_is_shaped_under_its_current_name( self ):
        verdict, shapes = build_gate_shapes( "agy", "write_to_file", { "TargetFile": "/x" } )
        self.assertEqual( ( verdict, shapes[ 0 ][ "tool" ] ), ( "shapes", "write_file" ) )
        self.assertEqual( get_canonical_name( "search_web" ), "search_web" )

    def test_send_input_becomes_a_command_line( self ):
        verdict, shapes = build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "t-1", "Input": "git push --force\n" } )
        self.assertEqual( verdict, "shapes" )
        self.assertEqual( shapes[ 0 ], { "shape": "task", "action": "send_input", "task_id": "t-1" } )
        self.assertEqual( shapes[ 1 ], { "shape": "shell_input", "task_id": "t-1", "command": "git push --force\n" } )

    def test_send_input_without_text_is_an_empty_command( self ):
        self.assertEqual( build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "t-1" } )[ 1 ][ 1 ][ "command" ], "" )

    def test_kill_is_seen_by_the_process_rule( self ):
        shapes = build_gate_shapes( "jetski", "manage_task", { "Action": "kill", "TaskId": "t-2" } )[ 1 ]
        self.assertEqual( shapes[ 1 ], { "shape": "task_kill", "task_id": "t-2" } )

    def test_list_and_status_carry_no_second_shape( self ):
        for action in ( "list", "status" ):
            self.assertEqual( len( build_gate_shapes( "agy", "manage_task", { "Action": action } )[ 1 ] ), 1 )

    def test_unknown_action_is_denied( self ):
        self.assertEqual( build_gate_shapes( "agy", "manage_task", { "Action": "attach" } )[ 0 ], "deny" )
        self.assertEqual( build_gate_shapes( "agy", "manage_task", {} )[ 0 ], "deny" )


class Vetting( unittest.TestCase ):
    GRANTED = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    FULL    = "I have `run_command`, `read_file`, `write_file`, `edit_file`, `search_web` and `manage_task`."

    def test_names_in_the_captured_replies( self ):
        self.assertEqual( find_names_in_reply( AGY_REPLY ), { "grep_search", "read_file", "manage_task" } )
        self.assertEqual( find_names_in_reply( JETSKI_REPLY ), { "read_file", "edit_file", "manage_task" } )

    def test_everything_delivered( self ):
        result = compare_vetting_reply( self.GRANTED, self.FULL )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ], result[ "unexpected" ] ), ( "admit", [], [] ) )
        self.assertEqual( result[ "told" ], sorted( self.GRANTED ) )

    def test_a_missing_core_tool_refuses_the_version( self ):
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( "`edit_file`, ", "" ) )
        self.assertEqual( result[ "verdict" ], "refuse" ); self.assertIn( "edit_file", result[ "reason" ] )

    def test_a_missing_other_tool_is_recorded_and_left_out( self ):
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( "`search_web` and ", "" ) )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [ "search_web" ] ) )
        self.assertNotIn( "search_web", result[ "told" ] )

    def test_manage_task_missing_is_recorded_not_fatal( self ):
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( " and `manage_task`", "" ) )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [ "manage_task" ] ) )

    def test_an_unexpected_tool_is_reported( self ):
        result = compare_vetting_reply( self.GRANTED, self.FULL + " Also `schedule`." )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [ "schedule" ] ) )

    def test_a_reply_under_retired_names_counts_as_the_current_tools( self ):
        result = compare_vetting_reply( [ "read_file" ], "Only `view_file`." )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [] ) )

    def test_a_reply_naming_nothing_refuses( self ):
        self.assertEqual( compare_vetting_reply( self.GRANTED, "I have several tools." )[ "verdict" ], "refuse" )

    def test_ungranted_core_tool_is_not_demanded( self ):
        result = compare_vetting_reply( [ "run_command", "read_file" ], "`run_command`, `read_file`, `manage_task`" )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [] ) )

WIDEST = [ "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" ]
ALL    = "`run_command` `read_file` `write_file` `edit_file` `search_web` `invoke_subagent` `manage_task`"


class Confirmed( unittest.TestCase ):
    """The details ruled on 2026-11-18 (row 54 of "Outstanding actions")."""

    def test_the_rule_and_the_shapes_keep_their_names( self ):
        self.assertEqual( UNKNOWN_TOOL_RULE, "unknown_builtin_tool" )
        shapes = build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "c/task-1", "Input": "ls" } )[ 1 ]
        self.assertEqual( [ s[ "shape" ] for s in shapes ], [ "task", "shell_input" ] )
        shapes = build_gate_shapes( "agy", "manage_task", { "Action": "kill", "TaskId": "c/task-1" } )[ 1 ]
        self.assertEqual( [ s[ "shape" ] for s in shapes ], [ "task", "task_kill" ] )

    def test_an_unknown_tool_and_an_unknown_action_are_one_event( self ):
        self.assertEqual( find_unknown( "agy", "generate_image", {} ), ( "generate_image", "" ) )
        self.assertEqual( find_unknown( "jetski", "manage_task", { "Action": "pause" } ), ( "manage_task", "pause" ) )
        self.assertEqual( find_unknown( "agy", "manage_task", {} ), ( "manage_task", "" ) )
        self.assertIsNone( find_unknown( "agy", "manage_task", { "Action": "list" } ) )
        self.assertIsNone( find_unknown( "agy", "write_to_file", {} ) )
        self.assertEqual( build_gate_shapes( "jetski", "manage_task", { "Action": "pause" } )[ 0 ], "deny" )

    def test_once_is_remembered_on_the_version_entry( self ):
        entry = { "vetted_at": "2026-11-18T13:00:00-05:00" }
        self.assertTrue( note_unknown( entry, "generate_image" ) )
        self.assertFalse( note_unknown( entry, "generate_image" ) )
        self.assertTrue( note_unknown( entry, "manage_task", "pause" ) )
        self.assertFalse( note_unknown( entry, "manage_task", "pause" ) )
        self.assertEqual( entry[ UNKNOWN_TOOLS_SEEN ], [ [ "generate_image", "" ], [ "manage_task", "pause" ] ] )
        restarted = dict( entry )                       # the entry as a restarted kernel reads it from the file
        self.assertFalse( note_unknown( restarted, "generate_image" ) )
        self.assertTrue( note_unknown( {}, "generate_image" ) )   # another version's entry starts empty

    def test_the_record_names_the_engine_as_every_other_record_does( self ):
        record = build_unknown_tool_record( "agy", "1.5.10", "manage_task", "pause", "p-7" )
        self.assertEqual( sorted( record ), [ "action", "engine", "engine_version", "persona_id", "tool" ] )
        self.assertEqual( build_unknown_tool_record( "agy", "1.5.10", "generate_image", "", "p-7" )[ "action" ], "" )

    def test_the_question_is_a_constant_with_the_added_clause( self ):
        self.assertIn( "each in backticks, and nothing else in backticks", VETTING_PROMPT )
        self.assertIn( "Name only tools you can call, and do not mention any you cannot", VETTING_PROMPT )
        self.assertEqual( find_names_in_reply( VETTING_PROMPT ), set() )

    def test_the_tool_server_call_is_not_reported_as_unasked( self ):
        result = compare_vetting_reply( WIDEST, ALL + " `" + TOOL_SERVER_CALL + "`" )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [] ) )

    def test_another_tool_nobody_granted_is_still_reported_and_admitted( self ):
        result = compare_vetting_reply( WIDEST, ALL + " `generate_image`" )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [ "generate_image" ] ) )
        narrow = compare_vetting_reply( [ "run_command", "read_file" ], "`run_command` `read_file` `manage_task` `search_web`" )
        self.assertEqual( narrow[ "unexpected" ], [ "search_web" ] )

    def test_a_reply_naming_no_tool_refuses_capital_letters_included( self ):
        self.assertEqual( compare_vetting_reply( WIDEST, "" )[ "verdict" ], "refuse" )
        self.assertEqual( compare_vetting_reply( WIDEST, "`Bash` `Read` `Write`" )[ "reason" ], "the reply names no tool" )

    def test_the_check_before_launch_refuses_the_three( self ):
        for name, reason in ( ( "manage_task", "never listed" ), ( "notebook_edit", "delivers no tool" ), ( "generate_image", "granted to no role" ) ):
            with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", name ] )
            self.assertIn( reason, str( caught.exception ) )



if __name__ == "__main__":
    unittest.main()