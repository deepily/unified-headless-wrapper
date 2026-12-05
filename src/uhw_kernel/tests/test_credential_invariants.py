"""Tests for credential_invariants.py, each under a temporary home folder."""
import os
import shutil
import tempfile
import unittest

from uhw_kernel.credential_invariants import KernelRefused, check_credential_invariants, check_sign_in, list_credential_paths

LOGINS = "[environments]\ndefault = testing\n\n[testing]\napi_url = http://localhost:7999\n\n[lupin]\nemail = Service.Login@lupin.deepily.ai\npassword = x\n\n[plan]\nemail = service.login@plan.deepily.ai\npassword = y\n"

class TestTheStartsCredentialChecks( unittest.TestCase ):

    def setUp( self ):
        self.home = tempfile.mkdtemp( prefix="row177-" )
        self.addCleanup( shutil.rmtree, self.home, True )
        self.folder = os.path.join( self.home, ".lupin" )
        os.mkdir( self.folder, 0o750 )
        self.config, self.key = os.path.join( self.folder, "config" ), os.path.join( self.folder, "notification-api.key" )
        self.write( self.config, LOGINS, 0o640 )
        self.write( self.key, "the-key\n", 0o640 )

    def write( self, path, text, mode ):
        with open( path, "w" ) as handle: handle.write( text )
        os.chmod( path, mode )

    def check( self, approvers=( "owner@example.org", ) ): return check_credential_invariants( self.home, self.key, approvers )

    def test_a_host_in_order_passes( self ):
        self.assertIsNone( self.check() )

    def test_the_three_paths_in_order( self ):
        self.assertEqual( list_credential_paths( self.home, self.key ), ( self.folder, self.config, self.key ) )

    def test_an_owner_section_refuses_the_start( self ):
        self.write( self.config, LOGINS + "\n[owner]\nemail = owner@example.org\npassword = z\n", 0o640 )
        with self.assertRaisesRegex( KernelRefused, r"^\[owner\] section in ~/\.lupin/config: remove it$" ): self.check()

    def test_a_service_login_on_the_approver_map_refuses_the_start_whatever_its_capitals( self ):
        with self.assertRaisesRegex( KernelRefused, r"^service login on the approver map: \['service\.login@lupin\.deepily\.ai'\]$" ):
            self.check( approvers={ "service.login@LUPIN.deepily.ai": "ada", "owner@example.org": "owner" } )

    def test_each_of_the_three_paths_open_to_other_accounts_refuses_the_start( self ):
        for path, loose, closed in ( ( self.folder, 0o755, 0o750 ), ( self.config, 0o644, 0o640 ), ( self.key, 0o664, 0o640 ) ):
            os.chmod( path, loose )
            with self.assertRaises( KernelRefused ) as caught: self.check()
            self.assertEqual( str( caught.exception ), f"{path} is readable by other accounts: files 640, directories 750" )
            os.chmod( path, closed )
        self.assertIsNone( self.check() )

    def test_the_owner_file_is_not_among_them( self ):
        self.write( os.path.join( self.folder, "kernel-owner-address" ), "owner@example.org\n", 0o664 )
        self.assertIsNone( self.check() )

    def test_a_key_file_kept_elsewhere_is_the_third_path( self ):
        elsewhere = os.path.join( self.home, "fleet.key" )
        self.write( elsewhere, "the-key\n", 0o644 )
        with self.assertRaisesRegex( KernelRefused, "fleet.key is readable by other accounts" ): check_credential_invariants( self.home, elsewhere, () )

    def test_the_owner_section_is_looked_for_before_the_approver_map_and_the_modes( self ):
        self.write( self.config, LOGINS + "\n[owner]\nemail = o@example.org\n", 0o644 )
        with self.assertRaisesRegex( KernelRefused, r"^\[owner\] section" ): self.check( approvers=( "service.login@plan.deepily.ai", ) )

    def test_a_home_with_no_service_login_file_passes_the_first_two_checks( self ):
        os.remove( self.config )
        self.assertIsNone( self.check() )

class TestTheSignInClauses( unittest.TestCase ):
    """Credential-2's two clauses (row 210, part 3): the named section, and the account that is not the owner's or an approver's. On the fakes."""

    def setUp( self ):
        self.home = tempfile.mkdtemp( prefix="row210-" )
        self.addCleanup( shutil.rmtree, self.home, True )
        os.mkdir( os.path.join( self.home, ".lupin" ), 0o750 )
        self.config = os.path.join( self.home, ".lupin", "config" )
        with open( self.config, "w" ) as handle: handle.write( LOGINS.replace( "password = x", "password = made-up-word" ) )

    def check( self, section="lupin", owner="owner@example.org", approvers=() ): return check_sign_in( self.home, section, owner, approvers )

    def test_a_service_account_passes( self ):
        self.assertIsNone( self.check() )

    def test_a_section_that_is_not_there_is_named( self ):
        with self.assertRaisesRegex( KernelRefused, r"no section \[absent\]" ): self.check( section="absent" )

    def test_a_section_without_a_password_is_refused( self ):
        with open( self.config, "a" ) as handle: handle.write( "\n[half]\nemail = half@example.org\n" )
        with self.assertRaisesRegex( KernelRefused, "both an email and a password" ): self.check( section="half" )

    def test_a_home_with_no_file_refuses_for_the_missing_section( self ):
        os.remove( self.config )
        with self.assertRaisesRegex( KernelRefused, r"no section \[lupin\]|cannot be read" ): self.check()

    def test_the_owners_address_is_refused_whatever_its_capitals( self ):
        with self.assertRaisesRegex( KernelRefused, "owner's own account" ): self.check( owner="SERVICE.LOGIN@lupin.deepily.ai" )

    def test_an_address_on_the_approver_map_is_refused( self ):
        with self.assertRaisesRegex( KernelRefused, "approver map" ): self.check( approvers={ "service.login@Lupin.deepily.ai": "ada" } )

    def test_no_refusal_holds_the_password( self ):
        cases = ( dict( section="absent" ), dict( owner="service.login@lupin.deepily.ai" ), dict( approvers=[ "service.login@lupin.deepily.ai" ] ) )
        for case in cases:
            with self.assertRaises( KernelRefused ) as caught: self.check( **case )
            self.assertNotIn( "made-up-word", str( caught.exception ) )

if __name__ == "__main__":
    unittest.main()
