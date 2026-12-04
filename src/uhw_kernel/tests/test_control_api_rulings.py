"""
The rulings of 2026-12-04 on the control API and the registry's row (row 199 of "Outstanding actions"): the reference module's eighteen
tests (control API contract spec, the amendment of that date), with the imports moved to where the build keeps each piece, and the
build's own tests of the same rulings: the schema pin on the kernel's own row, the computed name on the row of record and in a session's
lines, the refused role, the fallback that is the model itself, and the scope flag wired to the persona host (row 230).
"""
import types
import unittest

from uhw_kernel.api import describe_row
from uhw_kernel.manifest import ManifestError, find_fallback_pool_fault, find_role_mismatch, parse_manifest, validate_manifest
from uhw_kernel.persona_name import get_display_name
from uhw_kernel.registry import ROW_FIELDS, SCHEMA_PINS, SCHEMA_VERSION, SPAWN_REASONS, PersonaRow, digest_fields, find_schema_pin_fault
from uhw_kernel.session import SessionIdentity


class DisplayName( unittest.TestCase ):

    def test_a_voice_is_capitalized( self ):
        self.assertEqual( get_display_name( "maria", "chief-of-staff" ), "Maria" )

    def test_an_honorific_gains_its_period( self ):
        self.assertEqual( get_display_name( "mr radio", "builder" ), "Mr. Radio" )

    def test_a_configured_spelling_wins( self ):
        settings = { "cc session voice persona maria display name": " María " }
        self.assertEqual( get_display_name( "maria", "chief-of-staff", settings ), "María" )

    def test_a_blank_configured_spelling_is_ignored( self ):
        self.assertEqual( get_display_name( "maria", "chief-of-staff", { "cc session voice persona maria display name": "  " } ), "Maria" )

    def test_another_personas_spelling_is_not_read( self ):
        self.assertEqual( get_display_name( "chloe", "builder", { "cc session voice persona maria display name": "María" } ), "Chloe" )

    def test_no_voice_gives_the_role( self ):
        self.assertEqual( get_display_name( None, "chief-of-staff" ), "chief-of-staff" )
        self.assertEqual( get_display_name( "", "chief-of-staff" ), "chief-of-staff" )


class SpawnReasons( unittest.TestCase ):

    def test_five_words_and_the_withdrawn_one_is_gone( self ):
        self.assertEqual( len( SPAWN_REASONS ), 5 )
        self.assertEqual( len( set( SPAWN_REASONS ) ), 5 )
        self.assertNotIn( "voice_chain_exhausted", SPAWN_REASONS )


class RoleMismatch( unittest.TestCase ):

    def test_the_same_role_passes( self ):
        self.assertIsNone( find_role_mismatch( "builder", "builder" ) )

    def test_a_different_role_is_named( self ):
        self.assertEqual( find_role_mismatch( "builder", "chief-of-staff" ),
                          { "field": "role", "rule": "manifest_role", "value": "builder", "manifest_role": "chief-of-staff" } )


class FallbackPool( unittest.TestCase ):

    POOLS = { "fable": "third_party_models", "opus": "third_party_models", "flash": "gemini_flash" }

    def test_no_fallback_passes( self ):
        self.assertIsNone( find_fallback_pool_fault( "fable", None, self.POOLS.get ) )

    def test_another_pool_passes( self ):
        self.assertIsNone( find_fallback_pool_fault( "fable", "flash", self.POOLS.get ) )

    def test_the_same_pool_is_refused_by_name( self ):
        self.assertEqual( find_fallback_pool_fault( "fable", "opus", self.POOLS.get ),
                          { "field": "fallback_model", "rule": "different_pool", "value": "opus", "pool": "third_party_models" } )

    def test_an_unplaced_model_passes( self ):
        self.assertIsNone( find_fallback_pool_fault( "fable", "unlisted", self.POOLS.get ) )
        self.assertIsNone( find_fallback_pool_fault( "unlisted", "opus", self.POOLS.get ) )


class SchemaPin( unittest.TestCase ):

    FIELDS = ( "persona_id", "role", "state" )

    def test_the_digest_ignores_order( self ):
        self.assertEqual( digest_fields( self.FIELDS ), digest_fields( reversed( self.FIELDS ) ) )

    def test_a_pinned_number_passes( self ):
        self.assertIsNone( find_schema_pin_fault( 1, self.FIELDS, { 1: digest_fields( self.FIELDS ) }, set() ) )

    def test_a_field_added_without_a_new_number_fails( self ):
        fault = find_schema_pin_fault( 1, self.FIELDS + ( "last_turn_at", ), { 1: digest_fields( self.FIELDS ) }, set() )
        self.assertIn( "raise it to 2", fault )

    def test_a_new_number_without_its_pin_fails( self ):
        self.assertIn( "has no pin", find_schema_pin_fault( 2, self.FIELDS, { 1: digest_fields( self.FIELDS ) }, { 1 } ) )

    def test_a_new_number_without_its_migration_fails( self ):
        wider = self.FIELDS + ( "last_turn_at", )
        pins  = { 1: digest_fields( self.FIELDS ), 2: digest_fields( wider ) }
        self.assertIn( "No migration carries a registry from schema 1", find_schema_pin_fault( 2, wider, pins, set() ) )
        self.assertIsNone( find_schema_pin_fault( 2, wider, pins, { 1 } ) )


# ---------------------------------------------------------------------------------------------------- the build's own tests

def build_row( **changes ):
    """Ensures: a stored row of the registry, with `changes` applied."""
    return PersonaRow( "a1b2c3d4", "chief-of-staff", "agy", "fable-5.2-high", "uhw", "agy@uhw.deepily.ai#a1b2c3d4", "/w", **changes )


def test_the_kernels_own_schema_number_is_pinned_to_the_fields_its_row_stores():
    assert find_schema_pin_fault( SCHEMA_VERSION, ROW_FIELDS, SCHEMA_PINS, set() ) is None
    assert "name" not in ROW_FIELDS and "last_turn_at" in ROW_FIELDS


def test_the_row_of_record_shows_a_name_computed_when_read_and_the_row_stores_none():
    row = build_row( voice_persona="mr radio" )
    assert describe_row( row )[ "name" ] == "Mr. Radio"
    assert describe_row( row, settings={ "cc session voice persona mr radio display name": "Señor Radio" } )[ "name" ] == "Señor Radio"
    assert describe_row( build_row() )[ "name" ] == "chief-of-staff"
    assert not hasattr( row, "name" )


def test_a_sessions_lines_read_the_settings_in_force_when_each_line_is_written():
    settings = {}
    identity = SessionIdentity( persona_id="a1b2c3d4", role="chief-of-staff", manager_id=None, engine="agy", model_requested="m",
                                voice_persona="maria", read_settings=lambda: settings )
    assert identity.name == "Maria"
    settings[ "cc session voice persona maria display name" ] = "María"
    assert identity.name == "María"


def test_a_fallback_model_that_is_the_model_itself_is_a_fault_of_validation_and_another_passes():
    text = "role: implementer\nengine: agy\nmodel: fable-5.2-high\nmode: auto\nworkspace: /w\ninstructions: |\n  Work.\nbrief: |\n  Brief.\nfallback_model: {fallback}\n"
    try:
        validate_manifest( parse_manifest( text.format( fallback="fable-5.2-high" ) ) )
        raise AssertionError( "a fallback equal to the model was accepted" )
    except ManifestError as error:
        assert str( error ) == "fallback_model: 'fable-5.2-high' is the model itself", error
    validate_manifest( parse_manifest( text.format( fallback="gemini-flash" ) ) )                # another model passes: the pool waits for admission
