"""
Unit tests for built-in tool validation, gate shaping, and vetting.

Covers uhw_kernel.builtin_tools across tool list validation, expected tool lists, and gate shape construction. Also verifies vetting reply comparison and unknown-tool detection, recording, and deduplication.
"""
import unittest
from uhw_kernel.builtin_tools import ( validate_tool_list, ToolListError, list_expected_tools, is_known_to_gate, get_canonical_name,
                            build_gate_shapes, find_names_in_reply, compare_vetting_reply, find_unknown, note_unknown,
                            build_unknown_tool_record, UNKNOWN_TOOL_RULE, UNKNOWN_TOOLS_SEEN, VETTING_PROMPT, TOOL_SERVER_CALL )

AGY_REPLY    = "The tool `grep_search` is not available in my toolset (only `read_file` and `manage_task` are provided)."
JETSKI_REPLY = "The only tools declared here are `read_file`, `edit_file`, and `manage_task`."


class ToolList( unittest.TestCase ):
    """
    Tests validate_tool_list against valid, retired, duplicate, and unknown tool names.

    Covers engine tables for agy and jetski, retired aliases and no-ops, implicit tools, ungranted names, multi-fault reporting, and unknown engines.
    """
    def test_current_names_pass( self ):
        """
        Verify that current built-in tool names pass validation for agy and jetski.

        Ensures:
            - Returns None when validate_tool_list returns the agy list unchanged and keeps 'invoke_subagent' at index 2 for jetski.

        Raises:
            - AssertionError when validate_tool_list alters the agy list or the jetski element at index 2.
            - Propagates any exception raised by validate_tool_list if validation rejects a tool list.
        """
        names = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
        self.assertEqual( validate_tool_list( "agy", names ), names )
        self.assertEqual( validate_tool_list( "jetski", [ "run_command", "read_file", "invoke_subagent" ] )[ 2 ], "invoke_subagent" )

    def test_retired_alias_names_its_current_name( self ):
        """
        Verify that passing a retired tool alias suggests its current name.

        Ensures:
            - `validate_tool_list` raises `ToolListError` for `"view_file"` under `"agy"`.
            - The error message contains `"write read_file"`.

        Raises:
            - `AssertionError` when `ToolListError` is not raised or omits `"write read_file"`.
        """
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "view_file" ] )
        self.assertIn( "write read_file", str( caught.exception ) )

    def test_alias_beside_current_name_is_refused_before_the_engine_sees_it( self ):
        """
        Verify that mixing an alias with its current tool name raises ToolListError.

        Ensures:
            - Passing "view_file" and "read_file" together to validate_tool_list raises ToolListError.

        Raises:
            - nothing
        """
        with self.assertRaises( ToolListError ): validate_tool_list( "jetski", [ "view_file", "read_file" ] )

    def test_retired_no_op_is_refused( self ):
        """
        Verify that retired no-op tool names are rejected by validate_tool_list.

        Ensures:
            - Each retired no-op name raises ToolListError for the agy runtime.
            - The error message states that the name delivers no tool.

        Raises:
            - nothing
        """
        for name in ( "notebook_edit", "grep_search", "find_by_name", "list_dir", "read_url_content", "code_search" ):
            with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", name ] )
            self.assertIn( "delivers no tool", str( caught.exception ) )

    def test_manage_task_is_never_listed( self ):
        """
        Verify that listing `manage_task` in a tool list raises `ToolListError`.

        Ensures:
            - `validate_tool_list` rejects `manage_task` and explains it arrives with `run_command`.

        Raises:
            - nothing
        """
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "run_command", "manage_task" ] )
        self.assertIn( "arrives with run_command", str( caught.exception ) )

    def test_ungranted_tools_and_unknown_names( self ):
        """
        Verify that validate_tool_list rejects ungranted and unknown tool names for jetski.

        Ensures:
            - ToolListError is raised for each tested ungranted or unknown tool name.

        Raises:
            - AssertionError when validate_tool_list does not raise ToolListError.
        """
        for name in ( "generate_image", "skill_search", "call_mcp_tool", "uhw_no_such_tool_7731", "ask_question" ):
            with self.assertRaises( ToolListError ): validate_tool_list( "jetski", [ name ] )

    def test_duplicate_and_every_fault_reported( self ):
        """
        Verify validate_tool_list reports duplicate, retired, and unknown tool faults together.

        Ensures:
            - validate_tool_list raises ToolListError for the combined fault list.
            - The error text names the duplicate, retired, and unknown tool faults.

        Raises:
            - AssertionError when ToolListError is not raised or a fault message is missing.
        """
        with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", "read_file", "view_file", "bogus" ] )
        text = str( caught.exception )
        for part in ( "listed twice", "retired; write read_file", "bogus: not in the agy table" ): self.assertIn( part, text )

    def test_unknown_engine( self ):
        """
        Verify that validate_tool_list rejects an unknown engine name.

        Ensures:
            - validate_tool_list raises ToolListError when given an unrecognized engine name.

        Raises:
            - nothing
        """
        with self.assertRaises( ToolListError ): validate_tool_list( "other", [ "read_file" ] )


class Expected( unittest.TestCase ):
    """
    Tests expected built-in tool lists returned by list_expected_tools.

    Verifies that manage_task is included only when run_command is present.
    """
    def test_manage_task_follows_run_command( self ):
        """
        Verify manage_task appears in expected tools only when run_command is present.

        Ensures:
            - list_expected_tools includes manage_task when run_command is in the input list.
            - list_expected_tools excludes manage_task when run_command is absent.

        Raises:
            - AssertionError when manage_task presence does not match run_command presence.
        """
        self.assertIn( "manage_task", list_expected_tools( [ "run_command", "read_file" ] ) )
        self.assertNotIn( "manage_task", list_expected_tools( [ "read_file" ] ) )


class Gate( unittest.TestCase ):
    """
    Test builtin tool recognition and gate shape construction.

    Covers unknown tool denial, known names, alias resolution, and manage_task action shaping.
    """
    def test_unknown_builtin_is_denied_with_its_name( self ):
        """
        Verify that unknown built-in tools are denied and named in the reason.

        Ensures:
            - build_gate_shapes returns a "deny" verdict for each tested unknown tool name.
            - The returned reason includes the unknown tool name.

        Raises:
            - AssertionError when any unknown tool is allowed or omitted from the reason.
        """
        for name in ( "generate_image", "skill_search", "grep_search", "moma_search", "some_new_tool" ):
            verdict, reason = build_gate_shapes( "jetski", name, {} )
            self.assertEqual( verdict, "deny" ); self.assertIn( name, reason )

    def test_known_names( self ):
        """
        Verify that built-in tool names for agy are known to the gate.

        Ensures:
            - is_known_to_gate returns True for each listed agy tool name.

        Raises:
            - AssertionError when any listed tool name is not known to the gate.
        """
        for name in ( "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent",
                      "manage_task", "view_file", "write_to_file", "replace_file_content", "call_mcp_tool" ):
            self.assertTrue( is_known_to_gate( "agy", name ), name )

    def test_alias_is_shaped_under_its_current_name( self ):
        """
        Verify that tool aliases resolve to their canonical names during gate shaping.

        Ensures:
            - `build_gate_shapes` maps `write_to_file` to `write_file` with a `shapes` verdict.
            - `get_canonical_name` returns `search_web` unchanged.

        Raises:
            - AssertionError when alias resolution or gate shaping returns an unexpected value.
        """
        verdict, shapes = build_gate_shapes( "agy", "write_to_file", { "TargetFile": "/x" } )
        self.assertEqual( ( verdict, shapes[ 0 ][ "tool" ] ), ( "shapes", "write_file" ) )
        self.assertEqual( get_canonical_name( "search_web" ), "search_web" )

    def test_send_input_becomes_a_command_line( self ):
        """
        Verify manage_task send_input produces task and shell_input gate shapes.

        Ensures:
            - build_gate_shapes returns verdict "shapes" for manage_task send_input.
            - The first shape is a task shape with action "send_input" and task_id "t-1".
            - The second shape is a shell_input shape carrying the input string as command.

        Raises:
            - AssertionError when any returned verdict or shape mismatches the expected value.
        """
        verdict, shapes = build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "t-1", "Input": "git push --force\n" } )
        self.assertEqual( verdict, "shapes" )
        self.assertEqual( shapes[ 0 ], { "shape": "task", "action": "send_input", "task_id": "t-1" } )
        self.assertEqual( shapes[ 1 ], { "shape": "shell_input", "task_id": "t-1", "command": "git push --force\n" } )

    def test_send_input_without_text_is_an_empty_command( self ):
        """
        Verify manage_task send_input without text produces an empty command.

        Ensures:
            - build_gate_shapes sets the command field to an empty string when Input is omitted.

        Raises:
            - AssertionError when the command field is not an empty string.
        """
        self.assertEqual( build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "t-1" } )[ 1 ][ 1 ][ "command" ], "" )

    def test_kill_is_seen_by_the_process_rule( self ):
        """
        Verify that manage_task kill produces a task_kill gate shape with the task ID.

        Ensures:
            - Asserts that `build_gate_shapes` emits `{"shape": "task_kill", "task_id": "t-2"}` as the second shape for a `manage_task` kill action.

        Raises:
            - AssertionError when the second emitted gate shape does not match the expected task_kill mapping.
        """
        shapes = build_gate_shapes( "jetski", "manage_task", { "Action": "kill", "TaskId": "t-2" } )[ 1 ]
        self.assertEqual( shapes[ 1 ], { "shape": "task_kill", "task_id": "t-2" } )

    def test_list_and_status_carry_no_second_shape( self ):
        """
        Verify manage_task list and status actions produce only one gate shape.

        Ensures:
            - Asserts build_gate_shapes returns one shape for both list and status actions.

        Raises:
            - AssertionError when either action yields a shape count other than 1.
        """
        for action in ( "list", "status" ):
            self.assertEqual( len( build_gate_shapes( "agy", "manage_task", { "Action": action } )[ 1 ] ), 1 )

    def test_unknown_action_is_denied( self ):
        """
        Verify manage_task gate shapes deny unknown or missing Action values.

        Ensures:
            - build_gate_shapes returns "deny" for an unknown Action and for an empty payload.

        Raises:
            - AssertionError when either call does not return "deny" as its first element.
        """
        self.assertEqual( build_gate_shapes( "agy", "manage_task", { "Action": "attach" } )[ 0 ], "deny" )
        self.assertEqual( build_gate_shapes( "agy", "manage_task", {} )[ 0 ], "deny" )


class Vetting( unittest.TestCase ):
    """
    Tests tool-name extraction and reply comparison for builtin-tool vetting.

    Covers find_names_in_reply on captured replies and compare_vetting_reply across admission and refusal cases. Verifies handling of missing core tools, missing optional tools, unexpected tools, retired names, empty replies, and ungranted tools.
    """
    GRANTED = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    FULL    = "I have `run_command`, `read_file`, `write_file`, `edit_file`, `search_web` and `manage_task`."

    def test_names_in_the_captured_replies( self ):
        """
        Verify find_names_in_reply extracts the expected tool names from both captured replies.

        Ensures:
            - Both captured replies yield their exact expected sets of tool names.

        Raises:
            - AssertionError when either extracted tool-name set differs from the expected set.
        """
        self.assertEqual( find_names_in_reply( AGY_REPLY ), { "grep_search", "read_file", "manage_task" } )
        self.assertEqual( find_names_in_reply( JETSKI_REPLY ), { "read_file", "edit_file", "manage_task" } )

    def test_everything_delivered( self ):
        """
        Verify that `compare_vetting_reply` admits when every granted item is delivered.

        Ensures:
            - The verdict is "admit" with empty `not_delivered` and `unexpected` lists.
            - The `told` list matches the sorted granted items.

        Raises:
            - AssertionError when any assertion fails.
        """
        result = compare_vetting_reply( self.GRANTED, self.FULL )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ], result[ "unexpected" ] ), ( "admit", [], [] ) )
        self.assertEqual( result[ "told" ], sorted( self.GRANTED ) )

    def test_a_missing_core_tool_refuses_the_version( self ):
        """
        Verify that omitting `edit_file` from the vetting reply produces a refuse verdict.

        Ensures:
            - `compare_vetting_reply` returns `"refuse"` as `verdict` and names `"edit_file"` in `reason`.

        Raises:
            - AssertionError when the verdict is not `"refuse"` or `"edit_file"` is absent from `reason`.
        """
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( "`edit_file`, ", "" ) )
        self.assertEqual( result[ "verdict" ], "refuse" ); self.assertIn( "edit_file", result[ "reason" ] )

    def test_a_missing_other_tool_is_recorded_and_left_out( self ):
        """
        Verify omitting search_web from the vetting reply records it as not delivered.

        Ensures:
            - verdict is "admit" when search_web is omitted from the vetting reply
            - search_web appears in not_delivered and is absent from told

        Raises:
            - AssertionError when an assertion fails
        """
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( "`search_web` and ", "" ) )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [ "search_web" ] ) )
        self.assertNotIn( "search_web", result[ "told" ] )

    def test_manage_task_missing_is_recorded_not_fatal( self ):
        """
        Verify omitting manage_task yields an admit verdict and lists it in not_delivered.

        Ensures:
            - compare_vetting_reply returns verdict "admit" when manage_task is absent from the reply.
            - compare_vetting_reply records "manage_task" in the not_delivered list.

        Raises:
            - AssertionError when the returned verdict or not_delivered list does not match.
        """
        result = compare_vetting_reply( self.GRANTED, self.FULL.replace( " and `manage_task`", "" ) )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [ "manage_task" ] ) )

    def test_an_unexpected_tool_is_reported( self ):
        """
        Verify that an extra tool in the vetting reply is reported as unexpected.

        Ensures:
            - `compare_vetting_reply` returns `"admit"` as the verdict.
            - `compare_vetting_reply` returns `["schedule"]` in the `unexpected` field.

        Raises:
            - AssertionError when the returned verdict or unexpected list does not match.
        """
        result = compare_vetting_reply( self.GRANTED, self.FULL + " Also `schedule`." )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [ "schedule" ] ) )

    def test_a_reply_under_retired_names_counts_as_the_current_tools( self ):
        """
        Verify that a vetting reply using retired tool names satisfies current tools.

        Ensures:
            - `compare_vetting_reply` admits `"read_file"` when the reply names `"view_file"` and reports no undelivered tools.

        Raises:
            - AssertionError when the verdict is not `"admit"` or undelivered tools are reported.
        """
        result = compare_vetting_reply( [ "read_file" ], "Only `view_file`." )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [] ) )

    def test_a_reply_naming_nothing_refuses( self ):
        """
        Verify that a vetting reply naming no tools yields a refuse verdict.

        Ensures:
            - `compare_vetting_reply` returns a `"refuse"` verdict for a reply naming no tools.

        Raises:
            - AssertionError when the returned verdict is not `"refuse"`.
        """
        self.assertEqual( compare_vetting_reply( self.GRANTED, "I have several tools." )[ "verdict" ], "refuse" )

    def test_ungranted_core_tool_is_not_demanded( self ):
        """
        Verify that compare_vetting_reply admits a reply listing an extra ungranted tool.

        Ensures:
            - Asserts that verdict is "admit" and not_delivered is empty when manage_task is listed in the reply.

        Raises:
            - AssertionError when the verdict or not_delivered list does not match the expected values.
        """
        result = compare_vetting_reply( [ "run_command", "read_file" ], "`run_command`, `read_file`, `manage_task`" )
        self.assertEqual( ( result[ "verdict" ], result[ "not_delivered" ] ), ( "admit", [] ) )

WIDEST = [ "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" ]
ALL    = "`run_command` `read_file` `write_file` `edit_file` `search_web` `invoke_subagent` `manage_task`"


class Confirmed( unittest.TestCase ):
    """
    Tests for unknown-tool handling, vetting replies, and pre-launch tool-list validation.
    """

    def test_the_rule_and_the_shapes_keep_their_names( self ):
        """
        Verify the unknown-tool rule and manage_task gate shapes keep their expected names.

        Ensures:
            - The unknown-tool rule equals "unknown_builtin_tool".
            - Sending input to manage_task produces "task" and "shell_input" shapes.
            - Killing a task with manage_task produces "task" and "task_kill" shapes.

        Raises:
            - AssertionError when any rule or shape name does not match.
        """
        self.assertEqual( UNKNOWN_TOOL_RULE, "unknown_builtin_tool" )
        shapes = build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "c/task-1", "Input": "ls" } )[ 1 ]
        self.assertEqual( [ s[ "shape" ] for s in shapes ], [ "task", "shell_input" ] )
        shapes = build_gate_shapes( "agy", "manage_task", { "Action": "kill", "TaskId": "c/task-1" } )[ 1 ]
        self.assertEqual( [ s[ "shape" ] for s in shapes ], [ "task", "task_kill" ] )

    def test_an_unknown_tool_and_an_unknown_action_are_one_event( self ):
        """
        Verify unknown tools and unknown actions are reported and denied.

        Ensures:
            - find_unknown returns (tool, "") for an unknown tool or a missing action.
            - find_unknown returns (tool, action) for a known tool with an unknown action.
            - find_unknown returns None for known tool and action pairs.
            - build_gate_shapes returns "deny" first for an unknown action.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertEqual( find_unknown( "agy", "generate_image", {} ), ( "generate_image", "" ) )
        self.assertEqual( find_unknown( "jetski", "manage_task", { "Action": "pause" } ), ( "manage_task", "pause" ) )
        self.assertEqual( find_unknown( "agy", "manage_task", {} ), ( "manage_task", "" ) )
        self.assertIsNone( find_unknown( "agy", "manage_task", { "Action": "list" } ) )
        self.assertIsNone( find_unknown( "agy", "write_to_file", {} ) )
        self.assertEqual( build_gate_shapes( "jetski", "manage_task", { "Action": "pause" } )[ 0 ], "deny" )

    def test_once_is_remembered_on_the_version_entry( self ):
        """
        Verify that note_unknown records each unknown tool once per version entry.

        Ensures:
            - First call for a tool or action returns True and subsequent calls return False.
            - Recorded tool pairs persist in the entry's seen-tools list across a copied entry.
            - A fresh version entry reports the same tool as unseen.

        Raises:
            - AssertionError when any assertion fails.
        """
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
        """
        Verify build_unknown_tool_record returns the expected keys and empty action value.

        Ensures:
            - The returned record contains action, engine, engine_version, persona_id, and tool keys.
            - An empty action argument is preserved as an empty string in the record.

        Raises:
            - AssertionError when the record keys or empty action value do not match expectations.
        """
        record = build_unknown_tool_record( "agy", "1.5.10", "manage_task", "pause", "p-7" )
        self.assertEqual( sorted( record ), [ "action", "engine", "engine_version", "persona_id", "tool" ] )
        self.assertEqual( build_unknown_tool_record( "agy", "1.5.10", "generate_image", "", "p-7" )[ "action" ], "" )

    def test_the_question_is_a_constant_with_the_added_clause( self ):
        """
        Verify that the vetting prompt contains the required clauses and no backticked names.

        Ensures:
            - The vetting prompt includes the backtick formatting clause.
            - The vetting prompt includes the callable-tools restriction clause.
            - Extracting backticked names from the vetting prompt returns an empty set.

        Raises:
            - AssertionError when any required clause is missing or a backticked name is found.
        """
        self.assertIn( "each in backticks, and nothing else in backticks", VETTING_PROMPT )
        self.assertIn( "Name only tools you can call, and do not mention any you cannot", VETTING_PROMPT )
        self.assertEqual( find_names_in_reply( VETTING_PROMPT ), set() )

    def test_the_tool_server_call_is_not_reported_as_unasked( self ):
        """
        Verify that the tool server call is admitted without being reported as unexpected.

        Ensures:
            - The vetting comparison returns an admit verdict and an empty unexpected list.

        Raises:
            - AssertionError when the verdict is not admit or the unexpected list is non-empty.
        """
        result = compare_vetting_reply( WIDEST, ALL + " `" + TOOL_SERVER_CALL + "`" )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [] ) )

    def test_another_tool_nobody_granted_is_still_reported_and_admitted( self ):
        """
        Verify that an ungranted tool is reported as unexpected while still admitted.

        Ensures:
            - For the wide tool set, `compare_vetting_reply` returns an admit verdict and lists the ungranted tool under `unexpected`.
            - For the narrow tool set, `compare_vetting_reply` lists the ungranted tool under `unexpected`.

        Raises:
            - AssertionError when the verdict or unexpected tool list differs from expected values.
        """
        result = compare_vetting_reply( WIDEST, ALL + " `generate_image`" )
        self.assertEqual( ( result[ "verdict" ], result[ "unexpected" ] ), ( "admit", [ "generate_image" ] ) )
        narrow = compare_vetting_reply( [ "run_command", "read_file" ], "`run_command` `read_file` `manage_task` `search_web`" )
        self.assertEqual( narrow[ "unexpected" ], [ "search_web" ] )

    def test_a_reply_naming_no_tool_refuses_capital_letters_included( self ):
        """
        Verify that a vetting reply naming no matching tool is refused.

        Checks both an empty reply and one containing only capitalized names.

        Ensures:
            - An empty reply produces a refuse verdict.
            - Capitalized tool names produce the no-tool refusal reason.

        Raises:
            - AssertionError when either vetting comparison does not match the expected refusal.
        """
        self.assertEqual( compare_vetting_reply( WIDEST, "" )[ "verdict" ], "refuse" )
        self.assertEqual( compare_vetting_reply( WIDEST, "`Bash` `Read` `Write`" )[ "reason" ], "the reply names no tool" )

    def test_the_check_before_launch_refuses_the_three( self ):
        """
        Verify validate_tool_list rejects manage_task, notebook_edit, and generate_image.

        Ensures:
            - Each of the three tool names causes validate_tool_list for agy to raise ToolListError.
            - Each error message includes the expected refusal reason for that tool.

        Raises:
            - AssertionError when validate_tool_list does not raise ToolListError or omits the expected reason.
        """
        for name, reason in ( ( "manage_task", "never listed" ), ( "notebook_edit", "delivers no tool" ), ( "generate_image", "granted to no role" ) ):
            with self.assertRaises( ToolListError ) as caught: validate_tool_list( "agy", [ "read_file", name ] )
            self.assertIn( reason, str( caught.exception ) )



if __name__ == "__main__":
    unittest.main()