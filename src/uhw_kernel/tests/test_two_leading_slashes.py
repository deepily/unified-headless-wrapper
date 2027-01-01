"""
A path with exactly two leading slashes is judged like the same path with one.

`os.path.normpath` keeps two leading slashes and reduces three or more to one, so each case here runs with one, two and three.
"""
import pytest

from uhw_kernel import credential_rules, gate_rules

HOME, OWN_KEY = "/home/persona", "~/.lupin/fleet-token"      # a key file no `*.key` pattern also matches
SLASHES       = ( "", "/", "//" )                             # put before an absolute path: one, two and three slashes

# ( the path from the home folder, the pattern the read rule names )
HOME_KEY_FILES = ( ( ".lupin/fleet-token", OWN_KEY ), ( ".lupin/config", "~/.lupin/config" ), ( ".ssh/id_rsa", "~/.ssh/" ),
                   ( ".claude/.credentials.json", "~/.claude/.credentials.json" ),
                   ( ".gemini/antigravity-cli/antigravity-oauth-token", "~/.gemini/*/*oauth*" ), ( ".gemini/x/credentials.json", "~/.gemini/*/credentials*" ),
                   ( ".config/gcloud/adc.json", "~/.config/gcloud/" ) )
SIGN_IN_PATHS  = ( ".gemini/antigravity-cli", ".gemini/antigravity-cli/antigravity-oauth-token",
                   ".gemini/antigravity-cli/settings.json", ".gemini/config/config.json" )


def list_spellings( relative ):
    """Return every spelling of one path under the home folder that names it."""
    absolute = f"{HOME}/{relative}"
    return [ slashes + absolute for slashes in SLASHES ] + [ f"{start}/{relative}" for start in ( "~", "~/", "$HOME", "$HOME/", "${HOME}" ) ]


def judge_read( name, arguments, key_file=OWN_KEY ):
    """Return what the credential read rule says of one built-in call."""
    call = gate_rules.build_gate_call( "agy", name, arguments, "/w" )
    return gate_rules.match_credential_read( call, None, key_file, HOME )


def judge_sign_in( name, arguments ):
    """Return what the engine sign-in rule says of one built-in call."""
    return gate_rules.match_engine_login( gate_rules.build_gate_call( "agy", name, arguments, "/w" ), None, HOME )


@pytest.mark.parametrize( "relative, pattern", HOME_KEY_FILES )
def test_a_key_file_is_refused_however_many_slashes_lead( relative, pattern ):
    """Verify the read tool and a command line that reads or writes a key file match its pattern."""
    for path in list_spellings( relative ):
        assert credential_rules.find_pattern_of_path( path, credential_rules.list_key_file_patterns( OWN_KEY ), HOME ) == pattern, path
        assert judge_read( "view_file", { "AbsolutePath": path } ).endswith( f"({pattern})" ), path
        for line in ( f"cat {path}", f"echo x > {path}", f"cp x --to={path}", f"bash -c 'cat {path}'" ):
            found = judge_read( "run_command", { "CommandLine": line } )
            assert found is not None and found.endswith( f"({pattern})" ), line


@pytest.mark.parametrize( "slashes", SLASHES )
@pytest.mark.parametrize( "path, pattern", [ ( "/mnt/lupin/src/conf/keys/fleet", "src/conf/keys/" ), ( "/srv/server.pem", "*.pem" ), ( "/srv/a.key", "*.key" ) ] )
def test_a_pattern_with_no_start_matches_however_many_slashes_lead( slashes, path, pattern ):
    """Verify the patterns that name no start folder match as they did."""
    assert judge_read( "view_file", { "AbsolutePath": slashes + path } ).endswith( f"({pattern})" )


@pytest.mark.parametrize( "written", [ slashes + "/home/persona/.lupin/fleet-token" for slashes in SLASHES ] )
def test_the_named_key_file_matches_however_its_setting_is_written( written ):
    """Verify a setting that leads with more than one slash still names the same file."""
    for path in list_spellings( ".lupin/fleet-token" ):
        assert judge_read( "view_file", { "AbsolutePath": path }, key_file=written ) is not None, path


@pytest.mark.parametrize( "relative", SIGN_IN_PATHS )
def test_a_write_or_edit_of_a_sign_in_place_is_refused_however_many_slashes_lead( relative ):
    """Verify the token folder and both settings files are refused for a write and an edit."""
    for path in list_spellings( relative ):
        assert gate_rules.is_sign_in_path( path, HOME ), path
        assert judge_sign_in( "write_to_file", { "TargetFile": path, "CodeContent": "x" } ) == gate_rules.ENGINE_LOGIN_REASON, path
        assert judge_sign_in( "replace_file_content", { "TargetFile": path, "TargetContent": "a", "ReplacementContent": "b" } ) == gate_rules.ENGINE_LOGIN_REASON, path


@pytest.mark.parametrize( "path", [ "//home/persona/.sshd/x", "//home/persona/.lupin/configuration", "//home/other/.ssh/id_rsa",
                                    "//home/persona/.gemini/antigravity-cli-old/x", "//home/persona/.gemini/config/config.json.bak",
                                    "//srv/home/persona/.ssh/id_rsa", "//", "" ] )
def test_a_path_that_only_looks_like_a_protected_one_still_passes( path ):
    """Verify no verdict changes for a neighbour of a protected path."""
    assert judge_read( "view_file", { "AbsolutePath": path } ) is None
    assert not gate_rules.is_sign_in_path( path, HOME )


@pytest.mark.xfail( strict=True, reason="left and reported: `$HOME` is expanded only as a leading word, which two slashes do not change" )
def test_a_command_line_with_a_slash_before_the_home_variable_is_refused():
    """Record that `/$HOME/...`, which a shell expands to two leading slashes, still passes the read rule."""
    assert judge_read( "run_command", { "CommandLine": "cat /$HOME/.ssh/id_rsa" } ) is not None
