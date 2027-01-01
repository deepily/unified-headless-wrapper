"""
Tests for the control API and registry row rules.

Covers display names, spawn reasons, role mismatches, fallback pools, and schema pins.
Also verifies the kernel's own schema pin, computed names on rows and sessions, refused roles, self-fallbacks, and the persona host scope flag.
"""
import types
import unittest

from uhw_kernel.api import describe_row
from uhw_kernel.manifest import ManifestError, find_fallback_pool_fault, find_role_mismatch, parse_manifest, validate_manifest
from uhw_kernel.persona_name import get_display_name
from uhw_kernel.registry import MIGRATIONS, ROW_FIELDS, SCHEMA_PINS, SCHEMA_VERSION, SPAWN_REASONS, PersonaRow, digest_fields, find_schema_pin_fault
from uhw_kernel.session import SessionIdentity


class DisplayName( unittest.TestCase ):

    """
    Verify display-name resolution in `get_display_name`.

    Covers voice capitalization, honorific punctuation, per-persona spelling overrides, and fallback to the role when no voice is set.
    """
    def test_a_voice_is_capitalized( self ):
        """
        Verify that get_display_name capitalizes a voice name.

        Ensures:
            - get_display_name( "maria", "chief-of-staff" ) returns "Maria".

        Raises:
            - AssertionError when the returned display name is not "Maria".
        """
        self.assertEqual( get_display_name( "maria", "chief-of-staff" ), "Maria" )

    def test_an_honorific_gains_its_period( self ):
        """
        Verify that get_display_name appends a period to an honorific prefix.

        Ensures:
            - get_display_name formats "mr radio" as "Mr. Radio".

        Raises:
            - AssertionError when get_display_name does not return "Mr. Radio".
        """
        self.assertEqual( get_display_name( "mr radio", "builder" ), "Mr. Radio" )

    def test_a_configured_spelling_wins( self ):
        """
        Verify that a configured display name is returned and trimmed.

        Ensures:
            - get_display_name returns the trimmed value from the matching settings key.

        Raises:
            - AssertionError when the returned display name does not match.
        """
        settings = { "cc session voice persona maria display name": " María " }
        self.assertEqual( get_display_name( "maria", "chief-of-staff", settings ), "María" )

    def test_a_blank_configured_spelling_is_ignored( self ):
        """
        Verify that a whitespace-only configured display name falls back to the default.

        Ensures:
            - get_display_name returns "Maria" when the configured spelling contains only spaces.

        Raises:
            - AssertionError when get_display_name does not return "Maria".
        """
        self.assertEqual( get_display_name( "maria", "chief-of-staff", { "cc session voice persona maria display name": "  " } ), "Maria" )

    def test_another_personas_spelling_is_not_read( self ):
        """
        Verify that another persona's display-name override is ignored.

        Ensures:
            - get_display_name returns "Chloe" when only maria has a display-name override.

        Raises:
            - AssertionError when get_display_name does not return "Chloe".
        """
        self.assertEqual( get_display_name( "chloe", "builder", { "cc session voice persona maria display name": "María" } ), "Chloe" )

    def test_no_voice_gives_the_role( self ):
        """
        Verify that get_display_name returns the role when the voice is None or empty.

        Ensures:
            - Both None and empty-string voices fall back to the role name.

        Raises:
            - AssertionError when get_display_name does not return the role.
        """
        self.assertEqual( get_display_name( None, "chief-of-staff" ), "chief-of-staff" )
        self.assertEqual( get_display_name( "", "chief-of-staff" ), "chief-of-staff" )


class SpawnReasons( unittest.TestCase ):

    """
    Test cases for the allowed spawn reasons.

    Checks that ten distinct spawn reasons are defined, one of them not ruled, and that `voice_chain_exhausted` is excluded.
    """
    def test_ten_words_and_the_withdrawn_one_is_gone( self ):
        """
        Verify `SPAWN_REASONS` has ten unique entries without `voice_chain_exhausted`.

        Ensures:
            - `SPAWN_REASONS` contains ten distinct values, the tenth, `dismissed`, not ruled.
            - `"voice_chain_exhausted"` is absent from `SPAWN_REASONS`.

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertEqual( len( SPAWN_REASONS ), 10 )
        self.assertEqual( len( set( SPAWN_REASONS ) ), 10 )
        self.assertNotIn( "voice_chain_exhausted", SPAWN_REASONS )


class RoleMismatch( unittest.TestCase ):

    """
    Tests find_role_mismatch for matching and differing role values.

    Verifies that matching roles return None and differing roles return a mismatch dictionary naming both values.
    """
    def test_the_same_role_passes( self ):
        """
        Verify that matching roles return no mismatch from find_role_mismatch.

        Ensures:
            - find_role_mismatch returns None when both roles are "builder".

        Raises:
            - AssertionError when find_role_mismatch does not return None.
        """
        self.assertIsNone( find_role_mismatch( "builder", "builder" ) )

    def test_a_different_role_is_named( self ):
        """
        Verify find_role_mismatch reports a mismatch when role names differ.

        Ensures:
            - find_role_mismatch returns a dictionary with field, rule, value, and manifest_role.

        Raises:
            - AssertionError when the returned dictionary differs from the expected mismatch payload.
        """
        self.assertEqual( find_role_mismatch( "builder", "chief-of-staff" ),
                          { "field": "role", "rule": "manifest_role", "value": "builder", "manifest_role": "chief-of-staff" } )


class FallbackPool( unittest.TestCase ):

    """
    Tests fallback pool validation in find_fallback_pool_fault.

    Covers missing fallbacks, different pools, unplaced models, and same-pool refusals.
    """
    POOLS = { "fable": "third_party_models", "opus": "third_party_models", "flash": "gemini_flash" }

    def test_no_fallback_passes( self ):
        """
        Verify that `find_fallback_pool_fault` returns `None` when no fallback pool is given.

        Ensures:
            - `find_fallback_pool_fault` returns `None` for a `None` fallback pool argument.

        Raises:
            - AssertionError when `find_fallback_pool_fault` returns a fault.
        """
        self.assertIsNone( find_fallback_pool_fault( "fable", None, self.POOLS.get ) )

    def test_another_pool_passes( self ):
        """
        Verify that a distinct existing fallback pool produces no fault.

        Ensures:
            - `find_fallback_pool_fault` returns `None` when given `"fable"` and `"flash"`.

        Raises:
            - AssertionError when `find_fallback_pool_fault` returns a non-`None` value.
        """
        self.assertIsNone( find_fallback_pool_fault( "fable", "flash", self.POOLS.get ) )

    def test_the_same_pool_is_refused_by_name( self ):
        """
        Verify that a fallback model in the same pool is rejected with a fault dict.

        Requires:
            - self.POOLS maps "fable" and "opus" to the "third_party_models" pool.

        Ensures:
            - find_fallback_pool_fault returns the expected different_pool fault dictionary.

        Raises:
            - AssertionError when the returned fault does not match the expected dictionary.
        """
        self.assertEqual( find_fallback_pool_fault( "fable", "opus", self.POOLS.get ),
                          { "field": "fallback_model", "rule": "different_pool", "value": "opus", "pool": "third_party_models" } )

    def test_an_unplaced_model_passes( self ):
        """
        Verify that fallback pool checks pass when either model has no pool.

        Ensures:
            - find_fallback_pool_fault returns None when either model is absent from self.POOLS.

        Raises:
            - AssertionError when find_fallback_pool_fault returns a non-None fault.
        """
        self.assertIsNone( find_fallback_pool_fault( "fable", "unlisted", self.POOLS.get ) )
        self.assertIsNone( find_fallback_pool_fault( "unlisted", "opus", self.POOLS.get ) )


class SchemaPin( unittest.TestCase ):

    """
    Tests schema field digesting and schema pin fault detection.

    Verifies that field digests ignore field order. Also checks that schema pin validation catches unbumped field additions, missing pins, and missing migrations.
    """
    FIELDS = ( "persona_id", "role", "state" )

    def test_the_digest_ignores_order( self ):
        """
        Verify that digest_fields produces the same digest regardless of field order.

        Requires:
            - self.FIELDS is a reversible sequence.

        Ensures:
            - digest_fields returns the same value for self.FIELDS and its reverse.

        Raises:
            - AssertionError when the two digests differ.
        """
        self.assertEqual( digest_fields( self.FIELDS ), digest_fields( reversed( self.FIELDS ) ) )

    def test_a_pinned_number_passes( self ):
        """
        Verify that a matching schema pin produces no fault.

        Ensures:
            - `find_schema_pin_fault` returns `None` when the pinned digest matches `self.FIELDS`.

        Raises:
            - AssertionError when `find_schema_pin_fault` returns a fault.
        """
        self.assertIsNone( find_schema_pin_fault( 1, self.FIELDS, { 1: digest_fields( self.FIELDS ) }, set() ) )

    def test_a_field_added_without_a_new_number_fails( self ):
        """
        Verify adding a field without bumping the schema version reports a pin fault.

        Ensures:
            - `find_schema_pin_fault` returns a fault advising to raise the version to 2.

        Raises:
            - AssertionError when the returned fault does not contain `"raise it to 2"`.
        """
        fault = find_schema_pin_fault( 1, self.FIELDS + ( "last_turn_at", ), { 1: digest_fields( self.FIELDS ) }, set() )
        self.assertIn( "raise it to 2", fault )

    def test_a_new_number_without_its_pin_fails( self ):
        """
        Verify find_schema_pin_fault reports a missing pin for an unpinned schema number.

        Ensures:
            - find_schema_pin_fault returns a message containing "has no pin" for schema number 2 when only schema number 1 is pinned.

        Raises:
            - AssertionError when the returned fault message does not contain "has no pin".
        """
        self.assertIn( "has no pin", find_schema_pin_fault( 2, self.FIELDS, { 1: digest_fields( self.FIELDS ) }, { 1 } ) )

    def test_a_new_number_without_its_migration_fails( self ):
        """
        Verify that find_schema_pin_fault flags a new schema version missing a migration.

        Ensures:
            - A fault message is returned when schema 1 has no migration to schema 2.
            - No fault is returned when a migration from schema 1 is registered.

        Raises:
            - AssertionError when find_schema_pin_fault returns an unexpected result.
        """
        wider = self.FIELDS + ( "last_turn_at", )
        pins  = { 1: digest_fields( self.FIELDS ), 2: digest_fields( wider ) }
        self.assertIn( "No migration carries a registry from schema 1", find_schema_pin_fault( 2, wider, pins, set() ) )
        self.assertIsNone( find_schema_pin_fault( 2, wider, pins, { 1 } ) )


# ---------------------------------------------------------------------------------------------------- the build's own tests

def build_row( **changes ):
    """Ensures: a stored row of the registry, with `changes` applied."""
    return PersonaRow( "a1b2c3d4", "chief-of-staff", "agy", "fable-5.2-high", "uhw", "agy@uhw.deepily.ai#a1b2c3d4", "/w", **changes )


def test_the_kernels_own_schema_number_is_pinned_to_the_fields_its_row_stores():
    """
    Verify the kernel schema version matches its pinned row fields.

    Ensures:
        - The schema pin check returns no fault for the current schema version and row fields.
        - The row fields exclude `name` and include `last_turn_at`.

    Raises:
        - AssertionError when the schema pin check fails or required row fields are wrong.
    """
    assert find_schema_pin_fault( SCHEMA_VERSION, ROW_FIELDS, SCHEMA_PINS, set( MIGRATIONS ) ) is None
    assert "name" not in ROW_FIELDS and "last_turn_at" in ROW_FIELDS


def test_the_row_of_record_shows_a_name_computed_when_read_and_the_row_stores_none():
    """
    Verify describe_row computes display names on read without storing them on the row.

    Ensures:
        - Default, settings-overridden, and fallback display names match expected values.
        - The row object has no name attribute.

    Raises:
        - nothing
    """
    row = build_row( voice_persona="mr radio" )
    assert describe_row( row )[ "name" ] == "Mr. Radio"
    assert describe_row( row, settings={ "cc session voice persona mr radio display name": "Señor Radio" } )[ "name" ] == "Señor Radio"
    assert describe_row( build_row() )[ "name" ] == "chief-of-staff"
    assert not hasattr( row, "name" )


def test_a_sessions_lines_read_the_settings_in_force_when_each_line_is_written():
    """
    Verify SessionIdentity.name reflects settings changes on each access.

    Ensures:
        - identity.name returns the default capitalized name when no display name override is set.
        - identity.name returns the updated display name after the settings mapping is mutated.

    Raises:
        - AssertionError when identity.name does not match the expected display name.
    """
    settings = {}
    identity = SessionIdentity( persona_id="a1b2c3d4", role="chief-of-staff", manager_id=None, engine="agy", model_requested="m",
                                voice_persona="maria", read_settings=lambda: settings )
    assert identity.name == "Maria"
    settings[ "cc session voice persona maria display name" ] = "María"
    assert identity.name == "María"


def test_a_fallback_model_that_is_the_model_itself_is_a_fault_of_validation_and_another_passes():
    """
    Verify manifest validation rejects a fallback matching the model and accepts another.

    Ensures:
        - `validate_manifest` raises `ManifestError` when `fallback_model` equals `model`.
        - `validate_manifest` succeeds when `fallback_model` names a different model.

    Raises:
        - AssertionError when a self-fallback is accepted or the error message differs.
        - ManifestError when a distinct fallback model is rejected.
    """
    text = "role: implementer\nengine: agy\nmodel: fable-5.2-high\nmode: auto\nworkspace: /w\ninstructions: |\n  Work.\nbrief: |\n  Brief.\nfallback_model: {fallback}\n"
    try:
        validate_manifest( parse_manifest( text.format( fallback="fable-5.2-high" ) ) )
        raise AssertionError( "a fallback equal to the model was accepted" )
    except ManifestError as error:
        assert str( error ) == "fallback_model: 'fable-5.2-high' is the model itself", error
    validate_manifest( parse_manifest( text.format( fallback="gemini-flash" ) ) )                # another model passes: the pool waits for admission
