"""
Acceptance tests for the one table of built-in tools, in `builtin_tools.py`.

The reference module's 15 tests, with the module under test being the kernel's `builtin_tools`.
They fail on the base because the table (`TOOLS`, `ROWS`, `ARGUMENT_KEYS`, `find_instead_entry`, `get_neutral_name`) is not there yet.
"""
import unittest

from uhw_kernel import builtin_tools as table
from uhw_kernel.engines import jetski_family

SEVEN = ( "ask_question", "send_message", "schedule", "define_subagent", "manage_subagents", "swarm", "run_workflow" )


class OneTable( unittest.TestCase ):
    """The tests of one table."""

    def test_each_tool_is_named_once( self ):
        """Verify each tool is named once."""
        names = [ tool.name for tool in table.TOOLS ]
        self.assertEqual( len( names ), len( set( names ) ) )
        self.assertEqual( len( names ), 26 )

    def test_the_eight_constants_keep_their_values( self ):
        """Verify the eight constants keep their values."""
        self.assertEqual( table.GRANTABLE, { "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" } )
        self.assertEqual( table.CORE, { "run_command", "read_file", "write_file", "edit_file" } )
        self.assertEqual( table.ARRIVES_UNGRANTED, { "manage_task" } )
        self.assertEqual( table.COMPANION_OF, { "manage_task": "run_command" } )
        self.assertEqual( table.RETIRED_ALIAS, { "view_file": "read_file", "write_to_file": "write_file", "replace_file_content": "edit_file" } )
        self.assertEqual( table.RETIRED_NO_OP, { "notebook_edit", "grep_search", "find_by_name", "list_dir", "read_url_content", "code_search" } )
        self.assertEqual( table.UNGRANTED_BY_POLICY, { "generate_image": frozenset( { "agy", "jetski" } ), "skill_search": frozenset( { "jetski" } ) } )
        self.assertEqual( table.TOOL_SERVER_CALL, "call_mcp_tool" )

    def test_every_row_is_whole_for_its_standing( self ):
        """Verify every row is whole for its standing."""
        for tool in table.TOOLS:
            known = tool.standing in ( table.CURRENT, table.ARRIVES, table.TOOL_SERVER )
            self.assertEqual( tool.neutral is not None, known, tool.name )
            self.assertEqual( tool.current is not None, tool.standing == table.RETIRED_ALIAS_STANDING, tool.name )
            self.assertEqual( tool.companion is not None, tool.standing == table.ARRIVES, tool.name )
            self.assertEqual( tool.instead is not None, tool.standing == table.ENGINE_ONLY, tool.name )
            if tool.current: self.assertEqual( table.ROWS[ tool.current ].standing, table.CURRENT, tool.name )
            if tool.neutral: self.assertIn( tool.neutral, table.ARGUMENT_KEYS, tool.name )

    def test_every_neutral_name_with_keys_belongs_to_a_row( self ):
        """Verify every neutral name with keys belongs to a row."""
        self.assertEqual( set( table.ARGUMENT_KEYS ), { tool.neutral for tool in table.TOOLS if tool.neutral } )


class TheThreeDisagreementsSettled( unittest.TestCase ):
    """The tests of the three disagreements settled."""

    def test_read_url_content_is_retired_and_no_tool_is_a_fetch( self ):
        """Verify read url content is retired and no tool is a fetch."""
        self.assertFalse( table.is_known_to_gate( "agy", "read_url_content" ) )
        self.assertEqual( table.map_tool_call( "read_url_content", { "Url": "u" } ), { "tool": "other", "arguments": { "name": "read_url_content", "args": { "Url": "u" } } } )
        self.assertNotIn( "fetch", table.ARGUMENT_KEYS )

    def test_search_web_is_a_search( self ):
        """Verify search web is a search."""
        self.assertTrue( table.is_known_to_gate( "agy", "search_web" ) )
        self.assertEqual( table.map_tool_call( "search_web", { "query": "q" } ), { "tool": "search", "arguments": { "query": "q" } } )

    def test_manage_task_keeps_its_task_shapes( self ):
        """Verify manage task keeps its task shapes."""
        self.assertEqual( table.map_tool_call( "manage_task", { "Action": "kill", "TaskId": "t1" } ), { "tool": "task", "arguments": { "action": "kill", "task_id": "t1", "input": None } } )
        self.assertEqual( table.build_gate_shapes( "agy", "manage_task", { "Action": "kill", "TaskId": "t1" } ),
                          ( "shapes", [ { "shape": "task", "action": "kill", "task_id": "t1" }, { "shape": "task_kill", "task_id": "t1" } ] ) )
        self.assertEqual( table.build_gate_shapes( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": "rm -rf /" } )[ 1 ][ 1 ],
                          { "shape": "shell_input", "task_id": "t1", "command": "rm -rf /" } )
        for action in ( "list", "status" ): self.assertEqual( len( table.build_gate_shapes( "agy", "manage_task", { "Action": action } )[ 1 ] ), 1 )
        self.assertEqual( table.build_gate_shapes( "agy", "manage_task", { "Action": "pause" } ), ( "deny", "manage_task action not in the agy table: pause" ) )


class TwoQuestionsOneAnswer( unittest.TestCase ):
    """The tests of two questions one answer."""

    def test_the_two_functions_agree_on_every_row( self ):
        """Verify the two functions agree on every row."""
        for tool in table.TOOLS:
            known  = table.is_known_to_gate( "agy", tool.name )
            mapped = table.map_tool_call( tool.name, {} )[ "tool" ]
            verdict, _ = table.build_gate_shapes( "agy", tool.name, { "Action": "list" } )
            self.assertEqual( mapped != "other", known, tool.name )
            self.assertEqual( verdict == "shapes", known, tool.name )

    def test_a_name_in_no_row_is_unknown_to_both( self ):
        """Verify a name in no row is unknown to both."""
        self.assertFalse( table.is_known_to_gate( "agy", "teleport" ) )
        self.assertEqual( table.map_tool_call( "teleport", {} )[ "tool" ], "other" )
        self.assertEqual( table.build_gate_shapes( "jetski", "teleport", {} ), ( "deny", "built-in tool not in the jetski table: teleport" ) )

    def test_a_retired_alias_is_judged_under_its_current_name_with_its_own_spellings( self ):
        """Verify a retired alias is judged under its current name with its own spellings."""
        self.assertEqual( table.get_canonical_name( "write_to_file" ), "write_file" )
        self.assertEqual( table.build_gate_shapes( "agy", "write_to_file", { "TargetFile": "/f", "CodeContent": "x" } ),
                          ( "shapes", [ { "shape": "write", "tool": "write_file", "arguments": { "path": "/f", "content": "x" } } ] ) )
        self.assertEqual( table.map_tool_call( "view_file", { "AbsolutePath": "/a" } ), { "tool": "read", "arguments": { "path": "/a" } } )
        self.assertEqual( table.map_tool_call( "replace_file_content", { "TargetFile": "/f", "TargetContent": "a", "ReplacementContent": "b" } )[ "arguments" ], { "path": "/f", "old": "a", "new": "b" } )

    def test_the_shell_takes_the_workspace_when_the_call_names_no_folder( self ):
        """Verify the shell takes the workspace when the call names no folder."""
        self.assertEqual( table.map_tool_call( "run_command", { "CommandLine": "ls" }, workspace="/w" ), { "tool": "shell", "arguments": { "command": "ls", "cwd": "/w" } } )
        self.assertEqual( table.map_tool_call( "run_command", { "CommandLine": "ls", "Cwd": "/c" } )[ "arguments" ][ "cwd" ], "/c" )
        self.assertEqual( table.build_gate_shapes( "agy", "run_command", { "CommandLine": "ls" }, "/w" )[ 1 ][ 0 ], { "shape": "shell", "tool": "run_command", "arguments": { "command": "ls", "cwd": "/w" } } )

    def test_the_subagent_and_the_tool_server_call( self ):
        """Verify the subagent and the tool server call."""
        self.assertEqual( table.map_tool_call( "invoke_subagent", { "Prompt": "p", "Role": "r", "TypeName": "t" } )[ "arguments" ], { "prompt": "p", "role": "r", "type": "t", "model": None, "workspace": None } )
        self.assertEqual( table.map_tool_call( "call_mcp_tool", { "ServerName": "s", "ToolName": "t", "Arguments": { "k": 1 } } ), { "tool": "mcp", "arguments": { "server": "s", "tool": "t", "arguments": { "k": 1 } } } )


class WhatARefusedToolPointsTo( unittest.TestCase ):
    """The tests of what a refused tool points to."""

    def test_each_of_the_seven_is_refused_and_has_an_entry( self ):
        """Verify each of the seven is refused and has an entry."""
        for name in SEVEN:
            self.assertFalse( table.is_known_to_gate( "agy", name ), name )
            entry = table.find_instead_entry( name )
            self.assertEqual( set( entry ), { "lupin_tool", "plain" }, name )
            self.assertTrue( entry[ "plain" ], name )

    def test_two_have_a_tool_of_lupins_and_five_have_none( self ):
        """Verify two have a tool of lupins and five have none."""
        with_tool = { name: table.find_instead_entry( name )[ "lupin_tool" ] for name in SEVEN if table.find_instead_entry( name )[ "lupin_tool" ] }
        self.assertEqual( with_tool, { "ask_question": "ask_multiple_choice", "send_message": "dm_send" } )

    def test_a_tool_refused_for_another_reason_has_no_entry( self ):
        """Verify a tool refused for another reason has no entry."""
        for name in ( "code_search", "generate_image", "teleport", "run_command", "invoke_subagent" ): self.assertIsNone( table.find_instead_entry( name ), name )


INVENTORY = ( "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent", "manage_task", "call_mcp_tool",
              "view_file", "write_to_file", "replace_file_content", "notebook_edit", "grep_search", "find_by_name", "list_dir",
              "read_url_content", "code_search", "generate_image", "skill_search", *SEVEN )


class TheAdapterReadsTheTable( unittest.TestCase ):
    """The tests of the adapter's one-line delegation ."""

    def test_every_tool_the_engine_names_has_exactly_one_row( self ):
        """
        Verify every tool of the engine's inventory has exactly one row.

        The table holds no other.
        """
        rows = [ tool.name for tool in table.TOOLS ]
        for name in INVENTORY: self.assertEqual( rows.count( name ), 1, name )
        self.assertEqual( sorted( rows ), sorted( INVENTORY ) )

    def test_the_adapter_holds_no_list_of_its_own( self ):
        """Verify `TOOL_NAMES` and `ARGUMENT_KEYS` are gone from the adapter."""
        self.assertFalse( hasattr( jetski_family, "TOOL_NAMES" ) )
        self.assertFalse( hasattr( jetski_family, "ARGUMENT_KEYS" ) )

    def test_the_adapters_function_answers_as_the_tables_for_every_name_and_key( self ):
        """
        Verify `map_tool_call` of the adapter equals the table's for every row.

        With the engine's own keys.
        """
        arguments = { "CommandLine": "ls", "Cwd": "/c", "Path": "/p", "AbsolutePath": "/a", "TargetFile": "/t", "Content": "x", "Target": "a", "Replacement": "b",
                      "query": "q", "ServerName": "s", "ToolName": "t", "Arguments": {}, "Prompt": "p", "Action": "list", "TaskId": "t1", "Input": "i" }
        for name in INVENTORY + ( "teleport", ):
            self.assertEqual( jetski_family.map_tool_call( name, arguments, "/w" ), table.map_tool_call( name, arguments, "/w" ), name )

    def test_the_adapter_judges_a_search_and_a_retired_fetch_as_the_table_does( self ):
        """
        Verify the adapter gives `search_web` the neutral name `search`.

        `read_url_content` the name `other`.
        """
        self.assertEqual( jetski_family.map_tool_call( "search_web", { "query": "q" } ), { "tool": "search", "arguments": { "query": "q" } } )
        self.assertEqual( jetski_family.map_tool_call( "read_url_content", { "Url": "u" } )[ "tool" ], "other" )

    def test_the_first_shape_of_a_tool_is_neutral_name_current_name_and_neutral_keys( self ):
        """
        Verify the first shape of `run_command` is `{ shape, tool, arguments }`.

        Not the old `builtin` shape.
        """
        verdict, shapes = table.build_gate_shapes( "agy", "run_command", { "CommandLine": "ls" }, "/w" )
        self.assertEqual( verdict, "shapes" )
        self.assertEqual( shapes, [ { "shape": "shell", "tool": "run_command", "arguments": { "command": "ls", "cwd": "/w" } } ] )

    def test_unknown_and_note_functions_still_work_on_the_table( self ):
        """
        Verify `find_unknown` names an unlisted tool.

        An action of `manage_task` outside the four, and `note_unknown` still answers once.
        """
        self.assertEqual( table.find_unknown( "agy", "teleport", {} ), ( "teleport", "" ) )
        self.assertEqual( table.find_unknown( "agy", "read_url_content", {} ), ( "read_url_content", "" ) )
        self.assertEqual( table.find_unknown( "agy", "manage_task", { "Action": "pause" } ), ( "manage_task", "pause" ) )
        self.assertIsNone( table.find_unknown( "agy", "manage_task", { "Action": "kill" } ) )
        entry = {}
        self.assertTrue( table.note_unknown( entry, "swarm" ) )
        self.assertFalse( table.note_unknown( entry, "swarm" ) )


if __name__ == "__main__":
    unittest.main()
