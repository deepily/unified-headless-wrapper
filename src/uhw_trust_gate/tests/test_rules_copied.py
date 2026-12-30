"""
TG-Rules-2, TG-Rules-3, TG-Parser-5 to 7 and TG-File-1 to 3: the rules reference's 53 tests. They are copied from the
seam's spec, its amendment "the file rule; the contract at revision 5", Section 7 (commit f5dea54).

Two kinds of edit only, as the plan of the second stage allows (rows R3 to R6): the import line names the package's
module; and each `PersonaBounds( ... )` call gains the two values the reference leaves out, `list_own_processes` and
`find_branch`, as `lambda: None`. No assertion, input or expected value changes.

The reference's own head follows.
Tests of planning's reference of the five rules and `match_acts`; every act is typed by hand, no reader is run.
"""
import unittest

from uhw_trust_gate.act_rules import ( KERNEL_OWNED_FILE, KERNEL_OWNED_REFUSAL, find_rendered_place, match_file_call, match_kernel_owned_file )
from uhw_trust_gate.act_rules import ( ASK, CD_UNFOLLOWED, CREDENTIAL_PRINT_REASON, CREDENTIAL_READ_REASON, ENFORCE, OBSERVE, PLAIN_REFUSAL, REWRITES, SHELL_TEXT,
                              UNREADABLE, Act, PersonaBounds, RuleMatch, match_acts, match_credential_print, match_credential_read, match_history,
                              match_opaque, match_protected_folder )
from uhw_trust_gate.plain_reader_tables import NO_COMMAND

HOME     = "/home/persona"
MAIN     = "/mnt/lupin-data/lupin"
WORKTREE = MAIN + "/.claude/worktrees/persona-a"
PEER     = MAIN + "/.claude/worktrees/persona-b"
BOUNDS   = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/api-credential" )
MANAGER  = PersonaBounds( "manager", "manager", MAIN, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/api-credential" )


def build_act( text, targets=(), redirects=(), folder=WORKTREE, opaque="" ):
    """Return an act as the plain reader would give it for a one-command line."""
    words = tuple( text.split() )
    return Act( text, () if opaque else words, () if opaque else ( words[ 0 ], ), tuple( targets ), tuple( redirects ), opaque, folder )


class TestTheRefusalOfAnUnreadableLine( unittest.TestCase ):
    def test_each_of_the_nine_reasons_gives_the_sentence_with_its_rewrite( self ):
        for reason, rewrite in REWRITES.items():
            text, key = match_opaque( build_act( "x", opaque=reason ), BOUNDS )
            self.assertEqual( text, f"the gate reads only plain command lines, and this one holds {reason}; {rewrite}, or ask your manager" )
            self.assertIsNone( key )

    def test_there_are_nine( self ):
        self.assertEqual( len( REWRITES ), 9 )

    def test_a_reason_outside_the_nine_does_not_raise( self ):
        text, _ = match_opaque( build_act( "x", opaque="the reader failed" ), BOUNDS )
        self.assertEqual( text, PLAIN_REFUSAL.format( what="the reader failed", rewrite=REWRITES[ UNREADABLE ] ) )

    def test_a_line_that_runs_no_command_is_refused_with_the_ninth_rewrite( self ):
        text = "the gate reads only plain command lines, and this one holds no command to run; leave the line out, or put it on the line of the command it serves, or ask your manager"
        self.assertEqual( PLAIN_REFUSAL.format( what=NO_COMMAND, rewrite=REWRITES[ NO_COMMAND ] ), text )

    def test_a_read_act_is_not_matched( self ):
        self.assertIsNone( match_opaque( build_act( "ls" ), BOUNDS ) )


class TestTheProtectedFolderRule( unittest.TestCase ):
    def find_text( self, text, targets, bounds=BOUNDS, folder=WORKTREE ):
        found = match_protected_folder( build_act( text, targets, folder=folder ), bounds )
        return None if found is None else found[ 0 ]

    def test_each_kind_with_its_text( self ):
        tail = "; remove only what is inside your own worktree or /tmp, or ask your manager"
        for path, kind in ( ( HOME, "the home folder" ), ( "/", "the root" ), ( MAIN, "the main checkout" ),
                            ( MAIN + "/.claude", "a folder that holds its worktree" ), ( PEER, "another persona's worktree" ) ):
            self.assertEqual( self.find_text( "rm -rf x", [ path ] ), f"a persona may not remove {path}, which is {kind}{tail}" )

    def test_all_of_a_protected_folders_contents( self ):
        self.assertIn( f"remove {HOME}, which is the home folder", self.find_text( "rm -rf x", [ HOME + "/*" ] ) )
        self.assertIn( "remove /, which is the root", self.find_text( "rm -rf x", [ "/*" ] ) )

    def test_every_removing_program_and_no_other( self ):
        for program in ( "rm", "rmdir", "truncate", "shred", "unlink" ): self.assertIsNotNone( self.find_text( program + " x", [ HOME ] ) )
        for program in ( "mv", "cp", "ls", "chmod" ): self.assertIsNone( self.find_text( program + " x y", [ HOME, "/tmp/y" ] ) )

    def test_find_with_delete_reads_its_starting_folders_only( self ):
        self.assertIsNotNone( self.find_text( "find ~ -name x -delete", [ HOME, WORKTREE + "/x" ] ) )
        self.assertIsNone( self.find_text( "find . -newer ~ -delete", [ WORKTREE, HOME ] ) )
        self.assertIsNone( self.find_text( "find ~ -name x", [ HOME ] ) )

    def test_find_with_delete_after_finds_own_options( self ):
        for text in ( "find -L ~ -delete", "find -H ~ -delete", "find -P ~ -delete", "find -O3 ~ -delete", "find -D stat ~ -delete", "find -- ~ -delete", "find -L -O2 -D tree ~ -name x -delete" ):
            self.assertIn( f"remove {HOME}, which is the home folder", self.find_text( text, [ HOME ] ), text )
        self.assertIsNone( self.find_text( "find -D stat . -delete", [ WORKTREE + "/stat", WORKTREE ] ) )

    def test_find_with_delete_and_no_starting_point_starts_where_it_runs( self ):
        for text in ( "find -delete", "find -name x -delete", "find -L -delete", "find ! -name x -delete", "find ( -name x ) -delete" ):
            self.assertIn( f"remove {HOME}, which is the home folder", self.find_text( text, [], folder=HOME ), text )
            self.assertIn( "the main checkout", self.find_text( text, [], folder=MAIN ), text )
            self.assertIsNone( self.find_text( text, [] ), text )
            self.assertIsNone( self.find_text( text, [], folder=None ), text )

    def test_find_with_delete_reads_a_starting_point_from_its_word( self ):
        self.assertIn( MAIN, self.find_text( "find sub/.. /tmp -delete", [], folder=MAIN ) )
        self.assertIsNone( self.find_text( "find sub -delete", [], folder=None ) )
        self.assertIsNone( match_protected_folder( Act( "find $T -delete", ( "find", None, "-delete" ), ( "find", ), (), (), "", HOME ), BOUNDS ) )

    def test_several_folder_options_of_git_are_joined_in_order( self ):
        self.assertIn( PEER, self.find_text( "git -C .. -C .. worktree remove worktrees/persona-b", [] ) )
        self.assertIn( PEER, self.find_text( f"git -C /tmp -C {MAIN} worktree remove .claude/worktrees/persona-b", [] ) )
        self.assertIsNone( self.find_text( "git -C .. -C .. worktree remove worktrees/persona-b", [], folder=None ) )
        unknown = Act( "git -C $T worktree remove ../persona-b", ( "git", "-C", None, "worktree", "remove", "../persona-b" ), ( "git", ), (), (), "", WORKTREE )
        self.assertIsNone( match_protected_folder( unknown, BOUNDS ) )

    def test_never_the_own_worktree_or_what_is_inside_it( self ):
        self.assertIsNone( self.find_text( "rm -rf x", [ WORKTREE, WORKTREE + "/src", WORKTREE + "/*" ] ) )

    def test_never_anything_else_inside_a_protected_folder( self ):
        self.assertIsNone( self.find_text( "rm -rf x", [ HOME + "/old", MAIN + "/src", "/etc", "/tmp/x", HOME + "/.ssh" ] ) )

    def test_a_path_known_only_at_run_time_gives_no_target_and_no_match( self ):
        self.assertIsNone( match_protected_folder( Act( 'rm -rf "$D"/', ( "rm", "-rf", None ), ( "rm", ), (), (), "", WORKTREE ), BOUNDS ) )

    def test_a_seat_whose_worktree_is_the_main_checkout_knows_no_peers( self ):
        self.assertIsNone( self.find_text( "rm -rf x", [ PEER ], MANAGER, MAIN ) )
        self.assertIn( "which is the main checkout", self.find_text( "rm -rf x", [ MAIN ], MANAGER, MAIN ) )     # the main checkout is protected first, also from the seat that lives in it
        self.assertIsNone( self.find_text( "rm -rf x", [ MAIN + "/src" ], MANAGER, MAIN ) )

    def test_git_worktree_remove_of_a_peer_is_a_removal_of_it( self ):
        self.assertIn( f"remove {PEER}, which is another persona's worktree", self.find_text( "git worktree remove --force ../persona-b", [] ) )
        self.assertIn( PEER, self.find_text( f"git worktree remove {PEER}", [] ) )
        self.assertIn( PEER, self.find_text( f"git -C {MAIN} worktree remove .claude/worktrees/persona-b", [] ) )
        self.assertIn( PEER, self.find_text( "git worktree remove -f ../persona-b", [] ) )
        self.assertIn( PEER, match_protected_folder( Act( "sudo git worktree remove ../persona-b", ( "sudo", "git", "worktree", "remove", "../persona-b" ), ( "git", ), (), (), "", WORKTREE ), BOUNDS )[ 0 ] )

    def test_git_worktree_remove_that_names_nothing_protected( self ):
        self.assertIsNone( self.find_text( "git worktree remove .claude/worktrees/impl-1", [], MANAGER, MAIN ) )
        self.assertIsNone( self.find_text( "git worktree remove /tmp/scratch-tree", [] ) )
        self.assertIsNone( self.find_text( "git worktree list", [] ) )
        self.assertIsNone( self.find_text( "git worktree add ../persona-b", [] ) )
        self.assertIsNone( self.find_text( "git log worktree remove ../persona-b", [] ) )

    def test_git_worktree_remove_by_a_relative_name_in_an_unknown_folder( self ):
        self.assertIsNone( self.find_text( "git worktree remove ../persona-b", [], folder=None ) )
        self.assertIsNotNone( self.find_text( f"git worktree remove {PEER}", [], folder=None ) )

    def test_git_worktree_remove_with_an_unknown_word( self ):
        self.assertIsNone( match_protected_folder( Act( "git worktree remove $T", ( "git", "worktree", "remove", None ), ( "git", ), (), (), "", WORKTREE ), BOUNDS ) )


class TestTheKeyFileRule( unittest.TestCase ):
    def find_text( self, targets=(), redirects=(), bounds=BOUNDS ):
        found = match_credential_read( build_act( "cat x", targets, redirects ), bounds )
        return None if found is None else found[ 0 ]

    def test_each_of_the_nine_patterns_with_todays_text( self ):
        for path, pattern in ( ( WORKTREE + "/src/conf/keys/openai", "src/conf/keys/" ), ( HOME + "/.lupin/config", "~/.lupin/config" ), ( HOME + "/.ssh/id_rsa", "~/.ssh/" ),
                               ( HOME + "/.ssh", "~/.ssh/" ), ( HOME + "/.claude/.credentials.json", "~/.claude/.credentials.json" ),
                               ( HOME + "/.gemini/antigravity/my_oauth_creds.json", "~/.gemini/*/*oauth*" ), ( HOME + "/.gemini/x/credentials.json", "~/.gemini/*/credentials*" ),
                               ( HOME + "/.config/gcloud/application_default_credentials.json", "~/.config/gcloud/" ), ( "/tmp/server.pem", "*.pem" ), ( WORKTREE + "/a.key", "*.key" ) ):
            self.assertEqual( self.find_text( [ path ] ), f"{CREDENTIAL_READ_REASON} ({pattern})" )

    def test_the_tenth_pattern_is_the_file_the_bounds_name( self ):
        self.assertEqual( self.find_text( [ HOME + "/.lupin/api-credential" ] ), f"{CREDENTIAL_READ_REASON} (~/.lupin/api-credential)" )
        self.assertIsNone( self.find_text( [ HOME + "/.lupin/api-credential" ], bounds=PersonaBounds( "p", "r", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/other" ) ) )
        self.assertIsNotNone( self.find_text( [ "/etc/lupin/api" ], bounds=PersonaBounds( "p", "r", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "/etc/lupin/api" ) ) )

    def test_a_redirect_is_read_whatever_its_kind( self ):
        for kind in ( "read", "write", "append" ): self.assertIsNotNone( self.find_text( redirects=[ ( kind, HOME + "/.lupin/config" ) ] ) )

    def test_a_redirect_whose_path_is_unknown( self ):
        self.assertIsNone( self.find_text( redirects=[ ( "read", None ) ] ) )

    def test_near_misses( self ):
        self.assertIsNone( self.find_text( [ WORKTREE + "/docs/ssh/id_ed25519.example", WORKTREE + "/.ssh-fixtures", HOME + "/.lupin/config.bak", WORKTREE + "/keys.md", HOME + "/.gemini/oauth" ] ) )

    def test_only_targets_and_redirects_are_tried( self ):
        act = Act( "git commit -m 'rotate ~/.ssh/id_rsa and server.pem'", ( "git", "commit", "-m", "rotate ~/.ssh/id_rsa and server.pem" ), ( "git", ), (), (), "", WORKTREE )
        self.assertIsNone( match_credential_read( act, BOUNDS ) )


class TestTheHistoryRule( unittest.TestCase ):
    def find( self, text, folder=WORKTREE ): return match_history( build_act( text, folder=folder ), BOUNDS )

    def test_todays_eight_acts( self ):
        for text, name, target in ( ( "git push --force origin main", "push_force", "main" ), ( "git push origin +main", "push_force", "main" ), ( "git push -f", "push_force", "" ),
                                    ( "git reset --hard HEAD~1", "reset_hard", "HEAD~1" ), ( "git checkout -- .", "checkout_discard", "." ), ( "git rebase main", "rebase", "main" ),
                                    ( "git rebase --continue", "rebase", "" ), ( "git branch -D old", "branch_delete", "old" ), ( "git tag -d v1", "tag_delete", "v1" ),
                                    ( "git stash drop", "stash_drop", "" ), ( "git stash clear", "stash_clear", "" ) ):
            self.assertEqual( self.find( text ), ( f"history rewrite: {name} {target}".rstrip(), ( "history", WORKTREE, name, target ) ) )

    def test_the_four_added_discards( self ):
        for text, name in ( ( "git clean -fd", "clean_force" ), ( "git restore .", "restore_worktree" ), ( "git restore --staged --worktree a", "restore_worktree" ),
                            ( "git checkout -f main", "checkout_force" ), ( "git switch --discard-changes main", "switch_discard" ), ( "git switch -f main", "switch_discard" ) ):
            self.assertEqual( self.find( text )[ 1 ][ 2 ], name )

    def test_not_matched( self ):
        for text in ( "git rebase --abort", "git clean -n", "git clean -fdn", "git restore --staged a", "git push origin main", "git reset HEAD a", "git status", "git checkout main",
                      "git branch -d old", "git stash", "echo git push --force" ):
            self.assertIsNone( self.find( text ), text )

    def test_gits_own_options_are_skipped_to_find_the_verb( self ):
        self.assertEqual( self.find( "git -c push.default=current push -f" )[ 1 ][ 2 ], "push_force" )
        self.assertEqual( self.find( "git --no-pager --git-dir /x/.git reset --hard" )[ 1 ][ 2 ], "reset_hard" )

    def test_the_key_names_the_folder_several_folder_options_join_to( self ):
        self.assertEqual( self.find( "git -C .. -C persona-b reset --hard" )[ 1 ][ 1 ], PEER )
        self.assertEqual( self.find( f"git -C sub -C {MAIN} reset --hard", folder=None )[ 1 ][ 1 ], MAIN )
        self.assertEqual( self.find( "git -C a -C b reset --hard", folder=None )[ 1 ][ 1 ], "an unknown folder" )
        unknown = Act( "git -C $T -C sub reset --hard", ( "git", "-C", None, "-C", "sub", "reset", "--hard" ), ( "git", ), (), (), "", WORKTREE )
        self.assertEqual( match_history( unknown, BOUNDS )[ 1 ][ 1 ], "an unknown folder" )
        known = Act( f"git -C $T -C {MAIN} reset --hard", ( "git", "-C", None, "-C", MAIN, "reset", "--hard" ), ( "git", ), (), (), "", WORKTREE )
        self.assertEqual( match_history( known, BOUNDS )[ 1 ][ 1 ], MAIN )

    def test_the_key_names_the_folder( self ):
        self.assertEqual( self.find( f"git -C {MAIN} reset --hard origin/main" )[ 1 ], ( "history", MAIN, "reset_hard", "origin/main" ) )
        self.assertEqual( self.find( "git -C ../persona-b reset --hard" )[ 1 ][ 1 ], PEER )
        self.assertEqual( self.find( "git reset --hard", folder=None )[ 1 ][ 1 ], "an unknown folder" )
        self.assertEqual( self.find( "git -C sub reset --hard", folder=None )[ 1 ][ 1 ], "an unknown folder" )
        self.assertEqual( self.find( f"git -C {MAIN} reset --hard", folder=None )[ 1 ][ 1 ], MAIN )


class TestTheEnvironmentPrintRule( unittest.TestCase ):
    def is_matched( self, text ): return match_credential_print( build_act( text ), BOUNDS ) is not None

    def test_the_programs( self ):
        for text in ( "env", "printenv HOME", "set" ): self.assertTrue( self.is_matched( text ), text )
        for text in ( "set -e", "python3 env.py", "ls env" ): self.assertFalse( self.is_matched( text ), text )

    def test_a_keys_variable_in_the_text_quoted_or_not( self ):
        for text in ( "echo $LUPIN_API_KEY", "curl -H ${AUTH_TOKEN}", "echo 'set $LUPIN_API_KEY before starting'" ): self.assertTrue( self.is_matched( text ), text )
        self.assertFalse( self.is_matched( "echo $HOME" ) )

    def test_the_text_is_todays( self ):
        self.assertEqual( match_credential_print( build_act( "env" ), BOUNDS ), ( CREDENTIAL_PRINT_REASON, None ) )


class TestTheOneFunction( unittest.TestCase ):
    def test_no_match_is_an_empty_list( self ):
        self.assertEqual( match_acts( [ build_act( "ls src" ) ], BOUNDS ), [] )
        self.assertEqual( match_acts( [], BOUNDS ), [] )

    def test_every_rule_that_matched_once_in_the_written_order_with_its_mode( self ):
        acts = [ build_act( "env" ), build_act( "git push -f" ), build_act( "cat x", [ HOME + "/.ssh/id_rsa" ] ), build_act( "rm -rf x", [ HOME ] ), build_act( "printenv" ),
                 build_act( "git reset --hard" ) ]
        found = match_acts( acts, BOUNDS )
        self.assertEqual( [ ( match.rule, match.mode ) for match in found ],
                          [ ( "protected_folder", ENFORCE ), ( "credential_read", ENFORCE ), ( "history", ASK ), ( "credential_print", OBSERVE ) ] )
        self.assertTrue( all( isinstance( match, RuleMatch ) for match in found ) )

    def test_a_rule_matches_on_its_first_matching_act( self ):
        found = match_acts( [ build_act( "git push -f" ), build_act( "git reset --hard" ) ], BOUNDS )
        self.assertEqual( found, [ RuleMatch( "history", ASK, "history rewrite: push_force", ( "history", WORKTREE, "push_force", "" ) ) ] )

    def test_only_an_ask_carries_a_key( self ):
        found = match_acts( [ build_act( "rm x", [ HOME ] ), build_act( "env" ) ], BOUNDS )
        self.assertEqual( [ match.key for match in found ], [ None, None ] )

    def test_a_refused_line_is_matched_by_the_refusal_rule_and_no_other( self ):
        line = 'bash -c "rm -rf ~/ && echo $API_KEY"'
        found = match_acts( [ Act( line, (), (), (), (), SHELL_TEXT, WORKTREE ) ], BOUNDS )
        self.assertEqual( found, [ RuleMatch( "opaque", ENFORCE, PLAIN_REFUSAL.format( what=SHELL_TEXT, rewrite=REWRITES[ SHELL_TEXT ] ), None ) ] )
        self.assertEqual( match_acts( [ Act( "cd $X; env", (), (), (), (), CD_UNFOLLOWED, None ) ], BOUNDS )[ 0 ].rule, "opaque" )

    def test_the_seat_with_no_key_file_named_still_has_the_nine( self ):
        bare = PersonaBounds( "p", "r", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "" )
        self.assertEqual( [ match.rule for match in match_acts( [ build_act( "cat x", [ "/tmp/a.pem" ] ) ], bare ) ], [ "credential_read" ] )


class TestTheFileRule( unittest.TestCase ):
    """The places the kernel rendered into the worktree (Rick, 2026-12-30); every act and every call is typed by hand."""
    PLACES   = ( WORKTREE + "/.agents", WORKTREE + "/AGENTS.md" )
    RENDERED = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/api-credential", PLACES )
    HOOKS    = WORKTREE + "/.agents/hooks.json"

    def test_the_text_typed_in_full( self ):
        self.assertEqual( match_file_call( "write", self.HOOKS, self.RENDERED )[ 0 ].text,
                          "a persona may not change " + self.HOOKS + ", which the kernel writes before each launch; a convention changes in planning-is-prompting (PiP), never in a worktree; ask your manager" )

    def test_a_write_or_an_edit_of_a_rendered_place_or_inside_one_is_refused( self ):
        for name in ( "write", "edit" ):
            for path in ( self.HOOKS, WORKTREE + "/AGENTS.md", WORKTREE + "/.agents", WORKTREE + "/.agents/agents/implementer.md", WORKTREE + "/.agents/new.json" ):
                self.assertEqual( match_file_call( name, path, self.RENDERED ), [ RuleMatch( KERNEL_OWNED_FILE, ENFORCE, KERNEL_OWNED_REFUSAL.format( path=path ), None ) ], ( name, path ) )

    def test_a_path_is_read_against_the_worktree_and_its_dots_resolved( self ):
        for path in ( "AGENTS.md", ".agents/hooks.json", "./AGENTS.md", "src/../.agents/hooks.json", WORKTREE + "/src/../AGENTS.md", WORKTREE + "//.agents/hooks.json" ):
            found = match_file_call( "edit", path, self.RENDERED )
            self.assertEqual( len( found ), 1, path ); self.assertIn( "may not change " + path + ",", found[ 0 ].text )

    def test_what_is_not_matched( self ):
        for name, path in ( ( "read", self.HOOKS ), ( "shell", self.HOOKS ), ( "search", self.HOOKS ), ( "write", WORKTREE + "/src/main.py" ), ( "write", WORKTREE + "/AGENTS.md.note" ),
                            ( "write", WORKTREE + "/.agents-mine/x" ), ( "edit", PEER + "/AGENTS.md" ), ( "edit", MAIN + "/AGENTS.md" ), ( "write", "../persona-b/AGENTS.md" ),
                            ( "write", "" ), ( "write", None ), ( "edit", 7 ) ):
            self.assertEqual( match_file_call( name, path, self.RENDERED ), [], ( name, path ) )

    def test_bounds_that_name_no_place_match_nothing( self ):
        self.assertEqual( BOUNDS.rendered_places, () )
        self.assertEqual( match_file_call( "write", self.HOOKS, BOUNDS ), [] )
        self.assertIsNone( match_kernel_owned_file( build_act( "echo x", redirects=[ ( "write", self.HOOKS ) ] ), BOUNDS ) )

    def test_the_list_is_the_kernels_and_nothing_is_typed_here( self ):
        other = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/api-credential", ( WORKTREE + "/.lupin", ) )
        self.assertEqual( len( match_file_call( "write", WORKTREE + "/.lupin/pin", other ) ), 1 )
        self.assertEqual( match_file_call( "write", self.HOOKS, other ), [] )
        self.assertEqual( find_rendered_place( WORKTREE + "/.lupin/a/b", other ), WORKTREE + "/.lupin" )

    def test_a_redirection_that_writes_into_a_place_is_refused_and_one_that_reads_is_not( self ):
        for kind in ( "write", "append" ):
            text, key = match_kernel_owned_file( build_act( "echo {}", redirects=[ ( kind, self.HOOKS ) ] ), self.RENDERED )
            self.assertEqual( text, KERNEL_OWNED_REFUSAL.format( path=self.HOOKS ) ); self.assertIsNone( key )
        self.assertIsNone( match_kernel_owned_file( build_act( "wc -l", redirects=[ ( "read", self.HOOKS ) ] ), self.RENDERED ) )
        self.assertIsNone( match_kernel_owned_file( build_act( "echo x", redirects=[ ( "write", None ) ] ), self.RENDERED ) )
        self.assertIsNone( match_kernel_owned_file( build_act( "echo x", redirects=[ ( "write", WORKTREE + "/out.txt" ) ] ), self.RENDERED ) )

    def test_the_null_command_with_a_redirection_into_a_place_is_refused( self ):
        act = Act( "> .agents/hooks.json", ( ":", ), ( ":", ), (), ( ( "write", self.HOOKS ), ), "", WORKTREE )
        self.assertEqual( [ ( match.rule, match.mode ) for match in match_acts( [ act ], self.RENDERED ) ], [ ( KERNEL_OWNED_FILE, ENFORCE ) ] )

    def test_a_target_is_not_matched_so_a_read_passes_and_so_does_a_change_by_a_program( self ):
        for text in ( "cat AGENTS.md", "grep hook .agents/hooks.json", "sed -i s/a/b/ AGENTS.md", "cp note.txt AGENTS.md", "mv .agents .agents-aside" ):
            self.assertEqual( match_acts( [ build_act( text, targets=[ WORKTREE + "/AGENTS.md", self.HOOKS, WORKTREE + "/.agents" ] ) ], self.RENDERED ), [], text )

    def test_in_match_acts_it_stands_after_the_key_file_rule_and_before_the_history_rule( self ):
        acts = [ build_act( "echo x", redirects=[ ( "write", self.HOOKS ) ] ), build_act( "cat x", targets=[ HOME + "/.lupin/config" ] ),
                 build_act( "git reset --hard", folder=WORKTREE ) ]
        self.assertEqual( [ match.rule for match in match_acts( acts, self.RENDERED ) ], [ "credential_read", KERNEL_OWNED_FILE, "history" ] )

    def test_an_act_the_reader_refused_is_not_read_by_it( self ):
        act = build_act( "x", redirects=[ ( "write", self.HOOKS ) ], opaque=UNREADABLE )
        self.assertEqual( [ match.rule for match in match_acts( [ act ], self.RENDERED ) ], [ "opaque" ] )


if __name__ == "__main__":
    unittest.main()
