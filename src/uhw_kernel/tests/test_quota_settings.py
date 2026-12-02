"""
Quota-12: quota_settings.py alone, the four keys required and bounded (sign-in and quota spec, amendment of
2026-11-23, rows 122 and 22). The tests that join it to the admission's re-read are in test_configuration_reread.py.
"""
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.quota_settings import QUOTA_KEYS, RESERVE, RESERVE_MODE, RESERVE_ROLES, SPAWN_FLOOR, QuotaSettings, load_quota_settings

ROLES = ( "chief_of_staff", "manager", "implementer", "reviewer" )

QUOTA = { SPAWN_FLOOR: "0.15", RESERVE: "0.25", RESERVE_MODE: "observe", RESERVE_ROLES: "chief_of_staff, manager" }

def change( pairs, **changes ):
    """
    Ensures:
        - returns a copy of pairs with each named key replaced, or removed when its new value is None
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class TheFourQuotaKeysAreRequiredAndBounded( unittest.TestCase ):

    def test_the_ruled_values_load( self ):
        self.assertEqual( load_quota_settings( QUOTA, ROLES ), QuotaSettings( 0.15, 0.25, "observe", ( "chief_of_staff", "manager" ) ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        for key in QUOTA_KEYS:
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ key: None } ), ROLES )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ), ( key, "missing: the key is required" ) )

    def test_a_misspelled_key_shows_as_its_right_name_missing( self ):
        pairs = change( QUOTA, **{ SPAWN_FLOOR: None, "kernel engine quota spawn flor": "0.15" } )
        with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( pairs, ROLES )
        self.assertEqual( caught.exception.key, SPAWN_FLOOR )

    def test_the_floor_and_the_reserve_are_above_zero_and_below_one( self ):
        for key in ( SPAWN_FLOOR, RESERVE ):
            for bad in ( "0", "1", "-0.1", "1.5", "nan", "inf", "fifteen percent", "" ):
                with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ key: bad } ), ROLES )
                self.assertEqual( caught.exception.key, key, bad )
            for good in ( "0.01", "0.5", "0.99" ):
                load_quota_settings( change( QUOTA, **{ key: good } ), ROLES )

    def test_no_order_is_required_between_the_floor_and_the_reserve( self ):
        settings = load_quota_settings( change( QUOTA, **{ SPAWN_FLOOR: "0.4", RESERVE: "0.1" } ), ROLES )
        self.assertEqual( ( settings.spawn_floor, settings.reserve ), ( 0.4, 0.1 ) )

    def test_the_mode_is_one_of_three_words( self ):
        for good in ( "observe", "enforce", "off", " Enforce " ):
            self.assertEqual( load_quota_settings( change( QUOTA, **{ RESERVE_MODE: good } ), ROLES ).reserve_mode, good.strip().lower() )
        for bad in ( "enforced", "on", "", "true" ):
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_MODE: bad } ), ROLES )
            self.assertEqual( caught.exception.key, RESERVE_MODE, bad )

    def test_the_roles_are_at_least_one_and_each_is_known( self ):
        self.assertEqual( load_quota_settings( change( QUOTA, **{ RESERVE_ROLES: "manager" } ), ROLES ).reserved_roles, ( "manager", ) )
        for bad in ( "", "  ", "manager,", "manager, janitor", "Manager" ):
            with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_ROLES: bad } ), ROLES )
            self.assertEqual( caught.exception.key, RESERVE_ROLES, bad )

    def test_the_record_is_frozen( self ):
        with self.assertRaises( Exception ): load_quota_settings( QUOTA, ROLES ).reserve = 0.5

    def test_a_refused_mode_is_worded_in_the_one_form_for_a_list_of_legal_words( self ):
        with self.assertRaises( ConfigurationError ) as caught: load_quota_settings( change( QUOTA, **{ RESERVE_MODE: "Enforced" } ), ROLES )
        self.assertEqual( caught.exception.reason, "not one of the following values [observe, enforce, off]: 'enforced'" )

if __name__ == "__main__":
    unittest.main()
