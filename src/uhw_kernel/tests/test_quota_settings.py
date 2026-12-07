"""
Tests load_quota_settings in isolation, verifying the four required and bounded keys.

Tests joining it to admission re-reads live in src/uhw_kernel/tests/test_configuration_reread.py.
"""
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.quota_settings import QUOTA_KEYS, RESERVE, RESERVE_MODE, RESERVE_ROLES, SPAWN_FLOOR, QuotaSettings, load_quota_settings

ROLES = ( "chief_of_staff", "manager", "implementer", "reviewer" )

QUOTA = { SPAWN_FLOOR: "0.15", RESERVE: "0.25", RESERVE_MODE: "observe", RESERVE_ROLES: "chief_of_staff, manager" }

def change( pairs, **changes ):
    """
    Return a copy of pairs with named keys updated or removed.

    Ensures:
        - returns a copy of pairs with each named key replaced, or removed when its new value is None

    Raises:
        - nothing
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class TheFourQuotaKeysAreRequiredAndBounded( unittest.TestCase ):

    """
    Tests loading, validation, and immutability of the four quota configuration keys.

    Verifies that load_quota_settings requires all four keys and rejects invalid bounds, modes, or unknown roles with ConfigurationError. Also checks that the returned QuotaSettings record is frozen.
    """
    def test_the_ruled_values_load( self ):
        """
        Verify that load_quota_settings returns the expected QuotaSettings values.

        Ensures:
            - load_quota_settings produces QuotaSettings with 0.15, 0.25, "observe", and the two roles.

        Raises:
            - AssertionError when the loaded settings do not match the expected values.
        """
        self.assertEqual( load_quota_settings( QUOTA, ROLES ), QuotaSettings( 0.15, 0.25, "observe", ( "chief_of_staff", "manager" ) ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        """
        Verify that omitting any quota key raises ConfigurationError naming that key.

        Ensures:
            - Every quota key set to None causes load_quota_settings to raise ConfigurationError with that key and the missing-key reason.

        Raises:
            - AssertionError when a missing quota key is accepted or reports a different key or reason.
        """
        for key in QUOTA_KEYS:
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ key: None } ), ROLES )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ), ( key, "missing: the key is required" ) )

    def test_a_misspelled_key_shows_as_its_right_name_missing( self ):
        """
        Verify a misspelled quota key raises ConfigurationError naming the expected key.

        Ensures:
            - load_quota_settings raises ConfigurationError when a required key is misspelled.
            - The raised error reports the expected key name as missing.

        Raises:
            - nothing
        """
        pairs = change( QUOTA, **{ SPAWN_FLOOR: None, "kernel engine quota spawn flor": "0.15" } )
        with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( pairs, ROLES )
        self.assertEqual( caught.exception.key, SPAWN_FLOOR )

    def test_the_floor_and_the_reserve_are_above_zero_and_below_one( self ):
        """
        Verify that spawn floor and reserve settings must be strictly between zero and one.

        Ensures:
            - Out-of-range, non-finite, and non-numeric values raise ConfigurationError naming the offending key.
            - Values strictly between zero and one load without error.

        Raises:
            - nothing
        """
        for key in ( SPAWN_FLOOR, RESERVE ):
            for bad in ( "0", "1", "-0.1", "1.5", "nan", "inf", "fifteen percent", "" ):
                with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ key: bad } ), ROLES )
                self.assertEqual( caught.exception.key, key, bad )
            for good in ( "0.01", "0.5", "0.99" ):
                load_quota_settings( change( QUOTA, **{ key: good } ), ROLES )

    def test_no_order_is_required_between_the_floor_and_the_reserve( self ):
        """
        Verify that quota settings accept a spawn floor greater than the reserve.

        Ensures:
            - Loading quota settings with spawn_floor=0.4 and reserve=0.1 succeeds and preserves both values.

        Raises:
            - AssertionError when the loaded spawn_floor or reserve differs from the configured values.
        """
        settings = load_quota_settings( change( QUOTA, **{ SPAWN_FLOOR: "0.4", RESERVE: "0.1" } ), ROLES )
        self.assertEqual( ( settings.spawn_floor, settings.reserve ), ( 0.4, 0.1 ) )

    def test_the_mode_is_one_of_three_words( self ):
        """
        Verify that reserve_mode accepts only observe, enforce, or off.

        Ensures:
            - Valid modes are normalized by stripping whitespace and lowercasing.
            - Invalid mode values raise ConfigurationError referencing the reserve_mode key.

        Raises:
            - nothing
        """
        for good in ( "observe", "enforce", "off", " Enforce " ):
            self.assertEqual( load_quota_settings( change( QUOTA, **{ RESERVE_MODE: good } ), ROLES ).reserve_mode, good.strip().lower() )
        for bad in ( "enforced", "on", "", "true" ):
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_MODE: bad } ), ROLES )
            self.assertEqual( caught.exception.key, RESERVE_MODE, bad )

    def test_the_roles_are_at_least_one_and_each_is_known( self ):
        """
        Verify that reserved roles require at least one known role.

        Ensures:
            - A valid single known role parses into a one-element tuple.
            - Empty, blank, trailing-comma, unknown, or wrong-case role strings raise ConfigurationError.
            - Each ConfigurationError reports the reserve-roles setting key.

        Raises:
            - nothing
        """
        self.assertEqual( load_quota_settings( change( QUOTA, **{ RESERVE_ROLES: "manager" } ), ROLES ).reserved_roles, ( "manager", ) )
        for bad in ( "", "  ", "manager,", "manager, janitor", "Manager" ):
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_ROLES: bad } ), ROLES )
            self.assertEqual( caught.exception.key, RESERVE_ROLES, bad )

    def test_the_record_is_frozen( self ):
        """
        Verify that assigning to a field on the loaded quota settings raises an exception.

        Ensures:
            - Assigning to `reserve` on the record returned by `load_quota_settings` raises an exception.

        Raises:
            - nothing
        """
        with self.assertRaises( Exception ): load_quota_settings( QUOTA, ROLES ).reserve = 0.5

    def test_a_refused_mode_is_worded_in_the_one_form_for_a_list_of_legal_words( self ):
        """
        Verify that an invalid reserve mode error lists the legal values and lowercased input.

        Ensures:
            - `load_quota_settings` raises `ConfigurationError` when the reserve mode is `"Enforced"`.
            - The exception reason lists the legal modes and the lowercased value `'enforced'`.

        Raises:
            - nothing
        """
        with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_MODE: "Enforced" } ), ROLES )
        self.assertEqual( caught.exception.reason, "not one of the following values [observe, enforce, off]: 'enforced'" )

if __name__ == "__main__":
    unittest.main()
