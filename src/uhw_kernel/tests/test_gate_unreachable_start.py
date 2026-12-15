"""
Tests for the setting `kernel gate unreachable decision` and its record at every start.

Covers the setting's two words and the refusal of a missing or unknown value. Covers the refusal of `allow` on a host class that requires every safeguard, naming both settings. Covers the one `kernel.gate_unreachable_allows` record written at a start that says `allow`.
"""
import importlib.util

import pytest

from uhw_kernel.__main__ import GATE_ALLOWS_KIND, build_gate_allows_record
from uhw_kernel.caller_word import UNREACHABLE_SETTING, find_refused_pair
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.kernel_settings import HOST_CLASS, SETTINGS, read_kernel_settings
from uhw_kernel.log import mapper
from uhw_kernel.session_log import CATALOGUE
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.project_paths import get_package_root
from uhw_kernel.tests.start_support import GATE_NAME, build_start_root
from uhw_kernel.tests.test_documents_start import read_log, start_main
from uhw_kernel.tests.test_kernel_settings import build_pairs, get_refusal

REFUSAL_START = "A production host may not let tools run while the kernel cannot be reached"


def test_the_setting_is_one_of_the_kernels_and_is_a_word_of_deny_or_allow():
    """
    Verify the setting is declared once, as a word with exactly two values.

    Ensures:
        - exactly one setting is named `kernel gate unreachable decision`
        - its kind is word and its values are deny and allow

    Raises:
        - AssertionError when the declaration differs
    """
    declared = [ setting for setting in SETTINGS if setting.name == UNREACHABLE_SETTING ]
    assert len( declared ) == 1 and declared[ 0 ].kind == "word" and sorted( declared[ 0 ].words ) == [ "allow", "deny" ]


@pytest.mark.parametrize( "value", [ "deny", "allow" ] )
def test_each_word_is_read_on_a_test_host( value ):
    """
    Verify both words parse on a test host.

    Requires:
        - value is deny or allow

    Ensures:
        - the setting reads back as the word given

    Raises:
        - AssertionError when the value is changed or refused
    """
    assert read_kernel_settings( build_pairs( **{ GATE_NAME.replace( " ", "_" ): value } ) )[ UNREACHABLE_SETTING ] == value


def test_a_missing_value_refuses_the_start_naming_the_setting():
    """
    Verify a missing setting is refused.

    Ensures:
        - the refusal names `kernel gate unreachable decision` and says the key is required

    Raises:
        - AssertionError when no refusal, or another, is raised
    """
    refusal = get_refusal( build_pairs( kernel_gate_unreachable_decision=None ) )
    assert refusal is not None and refusal.key == UNREACHABLE_SETTING and "missing" in str( refusal )


@pytest.mark.parametrize( "value", [ "maybe", "permit", "", "true" ] )
def test_an_unknown_or_blank_value_refuses_the_start_naming_the_setting( value ):
    """
    Verify an unknown or blank value is refused.

    Requires:
        - value is not deny or allow

    Ensures:
        - the refusal names `kernel gate unreachable decision`

    Raises:
        - AssertionError when the value is accepted or another setting is named
    """
    refusal = get_refusal( build_pairs( kernel_gate_unreachable_decision=value ) )
    assert refusal is not None and refusal.key == UNREACHABLE_SETTING


def test_allow_on_a_production_host_refuses_naming_both_settings_in_rick_s_wording():
    """
    Verify the relation between the two settings, checked after each passes alone.

    Ensures:
        - the refusal names the gate setting and, in its reason, both settings
        - the reason is the sentence Rick chose

    Raises:
        - AssertionError when no refusal is raised or its words differ
    """
    refusal = get_refusal( build_pairs( **{ "kernel_gate_unreachable_decision": "allow", HOST_CLASS.replace( " ", "_" ): "production" } ) )
    assert refusal is not None and refusal.key == UNREACHABLE_SETTING
    assert refusal.reason == ( "A production host may not let tools run while the kernel cannot be reached, and this host is set to do so. "
                               "Set `kernel gate unreachable decision = deny`, or correct `kernel host class` if this is not a production host." )


@pytest.mark.parametrize( "host_class", [ "development", "test" ] )
def test_allow_on_a_development_and_on_a_test_host_starts( host_class ):
    """
    Verify allow stands on a host that does not require every safeguard.

    Requires:
        - host_class is development or test

    Ensures:
        - the settings read and the gate setting is allow

    Raises:
        - ConfigurationError when the pair is refused
    """
    values = read_kernel_settings( { **build_pairs( kernel_gate_unreachable_decision="allow" ), HOST_CLASS: host_class } )
    assert values[ UNREACHABLE_SETTING ] == "allow"


def test_a_production_host_set_to_deny_starts():
    """
    Verify deny stands on a production host.

    Ensures:
        - the settings read with a production class and deny

    Raises:
        - ConfigurationError when the pair is refused
    """
    assert read_kernel_settings( { **build_pairs(), HOST_CLASS: "production" } )[ UNREACHABLE_SETTING ] == "deny"


def test_the_rule_has_one_home_in_the_caller_word_module():
    """
    Verify check_relations uses `find_refused_pair` rather than a rule of its own.

    Ensures:
        - the refusal's setting and reason are exactly what `find_refused_pair` gives for the pair

    Raises:
        - AssertionError when they differ
    """
    setting, reason = find_refused_pair( True, "allow" )
    with pytest.raises( ConfigurationError ) as caught:
        read_kernel_settings( { **build_pairs( kernel_gate_unreachable_decision="allow" ), HOST_CLASS: "production" } )
    assert ( caught.value.key, caught.value.reason ) == ( setting, reason )


def test_the_shim_names_the_setting_as_the_caller_word_module_does():
    """
    Verify the shim's own copy of the setting's name matches caller_word's.

    Ensures:
        - `UNREACHABLE_SETTING`, read from the shim loaded by its file, equals the one in `caller_word`

    Raises:
        - AssertionError when the two names differ
    """
    spec = importlib.util.spec_from_file_location( "shim_under_test", get_package_root() / "shim" / "jetski_family_hook.py" )
    shim = importlib.util.module_from_spec( spec )
    spec.loader.exec_module( shim )
    assert shim.UNREACHABLE_SETTING == UNREACHABLE_SETTING


def test_the_record_is_built_for_allow_and_not_for_deny():
    """
    Verify the record's builder.

    Ensures:
        - allow gives ( `kernel.gate_unreachable_allows`, { setting, value } )
        - deny gives None

    Raises:
        - AssertionError when the record differs
    """
    assert build_gate_allows_record( { UNREACHABLE_SETTING: "allow" } ) == ( "kernel.gate_unreachable_allows", { "setting": UNREACHABLE_SETTING, "value": "allow" } )
    assert build_gate_allows_record( { UNREACHABLE_SETTING: "deny" } ) is None


def test_the_kind_is_in_the_catalogue_at_notice():
    """
    Verify the kind joins the log's catalogue and the console's table at notice.

    Ensures:
        - the kind is in the catalogue and its console level is notice

    Raises:
        - AssertionError when either differs
    """
    assert GATE_ALLOWS_KIND in CATALOGUE and mapper.LEVELS[ GATE_ALLOWS_KIND ] == mapper.NOTICE


def test_a_start_with_allow_writes_one_record_before_started( tmp_path ):
    """
    Verify the kernel's log at a start whose setting says allow.

    Ensures:
        - the start returns 0
        - exactly one `kernel.gate_unreachable_allows { setting, value }` is written, before `kernel.started`

    Raises:
        - AssertionError when the count, the fields or the order differ
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ GATE_NAME: "allow" } )
        code, served = start_main( root )
    kinds = [ record[ "kind" ] for record in read_log( root[ "home" ] ) ]
    assert code == 0 and kinds.count( GATE_ALLOWS_KIND ) == 1 and kinds.index( GATE_ALLOWS_KIND ) < kinds.index( "kernel.started" )
    record = [ record for record in read_log( root[ "home" ] ) if record[ "kind" ] == GATE_ALLOWS_KIND ][ 0 ]
    assert record[ "data" ] == { "setting": UNREACHABLE_SETTING, "value": "allow" }


def test_a_start_with_deny_writes_none( tmp_path ):
    """
    Verify a start whose setting says deny writes no such record.

    Ensures:
        - the start returns 0 and the log holds no `kernel.gate_unreachable_allows`

    Raises:
        - AssertionError when one is written
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        code, served = start_main( root )
    assert code == 0 and GATE_ALLOWS_KIND not in [ record[ "kind" ] for record in read_log( root[ "home" ] ) ]


def test_a_start_of_a_production_host_set_to_allow_is_refused_with_code_78( tmp_path ):
    """
    Verify the start refuses the pair and writes nothing.

    Ensures:
        - the start returns 78 and serves nothing
        - standard error carries the refusal's words

    Raises:
        - AssertionError when the start proceeds or the words differ
    """
    errors = []
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ GATE_NAME: "allow", "kernel host class": "production" } )
        code, served = start_main( root, errors )
    assert code == 78 and served == [] and REFUSAL_START in "".join( errors )
