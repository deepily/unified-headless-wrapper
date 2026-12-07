"""Tests for credential_invariants.py, each under a temporary home folder."""
import os
import shutil
import tempfile
import unittest

from uhw_kernel.credential_invariants import KernelRefused, check_credential_invariants, check_sign_in, list_credential_paths

LOGINS = "[environments]\ndefault = testing\n\n[testing]\napi_url = http://localhost:7999\n\n[lupin]\nemail = Service.Login@lupin.deepily.ai\npassword = x\n\n[plan]\nemail = service.login@plan.deepily.ai\npassword = y\n"

class TestTheStartsCredentialChecks( unittest.TestCase ):

    """
    Verify startup credential path listing and invariant checks.

    Uses a temporary home directory with .lupin credentials to test path ordering, permission checks, approver filtering, and config validation.
    """
    def setUp( self ):
        """
        Create a temporary .lupin directory with fixture config and API key files.

        Ensures:
            - `self.home` points to a temporary directory scheduled for cleanup.
            - `self.folder` is the `.lupin` subdirectory with mode 0o750.
            - `self.config` and `self.key` exist in `self.folder` with mode 0o640.

        Raises:
            - OSError when creating the temporary directory or fixture files fails.
        """
        self.home = tempfile.mkdtemp( prefix="row177-" )
        self.addCleanup( shutil.rmtree, self.home, True )
        self.folder = os.path.join( self.home, ".lupin" )
        os.mkdir( self.folder, 0o750 )
        self.config, self.key = os.path.join( self.folder, "config" ), os.path.join( self.folder, "notification-api.key" )
        self.write( self.config, LOGINS, 0o640 )
        self.write( self.key, "the-key\n", 0o640 )

    def write( self, path, text, mode ):
        """
        Write text to a file and set its permission mode.

        Requires:
            - path is a writable file path in an existing directory.
            - text is a string.
            - mode is a valid integer permission bitmask.

        Ensures:
            - The file at path contains text.
            - The file at path has permissions set to mode.

        Raises:
            - OSError when opening, writing, or changing permissions on path fails.
        """
        with open( path, "w" ) as handle: handle.write( text )
        os.chmod( path, mode )

    def check( self, approvers=( "owner@example.org", ) ):
        """
        Run credential invariant checks for the test home directory and key.

        Requires:
            - `self.home` and `self.key` are set on the test instance.

        Ensures:
            - Returns the result of `check_credential_invariants` for `self.home`, `self.key`, and `approvers`.

        Raises:
            - Propagates any exception raised by `check_credential_invariants`.
        """
        return check_credential_invariants( self.home, self.key, approvers )

    def test_a_host_in_order_passes( self ):
        """
        Verify that `self.check()` returns `None` when the host is in order.

        Ensures:
            - `self.check()` returns `None`.

        Raises:
            - AssertionError when `self.check()` returns a non-`None` value.
        """
        self.assertIsNone( self.check() )

    def test_the_three_paths_in_order( self ):
        """
        Verify that list_credential_paths returns the folder, config, and key paths in order.

        Requires:
            - self.home, self.folder, self.config, and self.key are set on the test case.

        Ensures:
            - The assertion passes when the returned tuple matches the expected path order.

        Raises:
            - AssertionError when the returned tuple differs from the expected paths.
        """
        self.assertEqual( list_credential_paths( self.home, self.key ), ( self.folder, self.config, self.key ) )

    def test_an_owner_section_refuses_the_start( self ):
        """
        Verify that an [owner] section in the config causes startup refusal.

        Ensures:
            - `self.check()` raises `KernelRefused` with the `[owner]` removal message.

        Raises:
            - nothing
        """
        self.write( self.config, LOGINS + "\n[owner]\nemail = owner@example.org\npassword = z\n", 0o640 )
        with self.assertRaisesRegex( KernelRefused, r"^\[owner\] section in ~/\.lupin/config: remove it$" ): self.check()

    def test_a_service_login_on_the_approver_map_refuses_the_start_whatever_its_capitals( self ):
        """
        Verify a service login on the approver map triggers KernelRefused regardless of case.

        Ensures:
            - KernelRefused is raised with the lowercased service login in the error message.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( KernelRefused, r"^service login on the approver map: \['service\.login@lupin\.deepily\.ai'\]$" ):
            self.check( approvers={ "service.login@LUPIN.deepily.ai": "ada", "owner@example.org": "owner" } )

    def test_each_of_the_three_paths_open_to_other_accounts_refuses_the_start( self ):
        """
        Verify that making any credential path readable by other accounts refuses startup.

        Requires:
            - The test fixture provides `self.folder`, `self.config`, `self.key`, and `self.check`.

        Ensures:
            - Opening `self.folder` (0o755), `self.config` (0o644), or `self.key` (0o664) raises `KernelRefused` with the expected message.
            - Restoring closed permissions (0o750 for the directory, 0o640 for files) allows `self.check()` to return `None`.

        Raises:
            - nothing
        """
        for path, loose, closed in ( ( self.folder, 0o755, 0o750 ), ( self.config, 0o644, 0o640 ), ( self.key, 0o664, 0o640 ) ):
            os.chmod( path, loose )
            with self.assertRaises( KernelRefused ) as caught: self.check()
            self.assertEqual( str( caught.exception ), f"{path} is readable by other accounts: files 640, directories 750" )
            os.chmod( path, closed )
        self.assertIsNone( self.check() )

    def test_the_owner_file_is_not_among_them( self ):
        """
        Verify that kernel-owner-address with mode 0o664 passes self.check().

        Ensures:
            - kernel-owner-address is written with mode 0o664 and self.check() returns None.

        Raises:
            - AssertionError when self.check() does not return None.
        """
        self.write( os.path.join( self.folder, "kernel-owner-address" ), "owner@example.org\n", 0o664 )
        self.assertIsNone( self.check() )

    def test_a_key_file_kept_elsewhere_is_the_third_path( self ):
        """
        Verify that a world-readable key file at the alternate path triggers KernelRefused.

        Ensures:
            - check_credential_invariants raises KernelRefused when fleet.key has mode 0o644.

        Raises:
            - nothing
        """
        elsewhere = os.path.join( self.home, "fleet.key" )
        self.write( elsewhere, "the-key\n", 0o644 )
        with self.assertRaisesRegex( KernelRefused, "fleet.key is readable by other accounts" ): check_credential_invariants( self.home, elsewhere, () )

    def test_the_owner_section_is_looked_for_before_the_approver_map_and_the_modes( self ):
        """
        Verify that an [owner] section triggers refusal before approver map and mode checks.

        Writes a 0o644 config with an [owner] section and calls self.check with an approver tuple.

        Ensures:
            - KernelRefused is raised with a message starting with "[owner] section".

        Raises:
            - nothing
        """
        self.write( self.config, LOGINS + "\n[owner]\nemail = o@example.org\n", 0o644 )
        with self.assertRaisesRegex( KernelRefused, r"^\[owner\] section" ): self.check( approvers=( "service.login@plan.deepily.ai", ) )

    def test_a_home_with_no_service_login_file_passes_the_first_two_checks( self ):
        """
        Verify that removing the config file allows the check to return None.

        Requires:
            - `self.config` points to an existing file that can be removed.

        Ensures:
            - `self.config` is removed and `self.check()` returns `None`.

        Raises:
            - OSError when `self.config` cannot be removed.
            - AssertionError when `self.check()` does not return `None`.
        """
        os.remove( self.config )
        self.assertIsNone( self.check() )

class TestTheSignInClauses( unittest.TestCase ):
    """
    Tests sign-in credential checks against temporary config files.

    Covers the named section requirement and the rule that the account cannot belong to the owner or an approver.
    """

    def setUp( self ):
        """
        Create a temporary home directory with a fixture Lupin config file.

        Registers cleanup to remove the temporary directory after each test.

        Ensures:
            - `self.home` points to a temporary directory containing a `.lupin` subdirectory with mode `0o750`.
            - `self.config` points to a config file populated with a placeholder password.

        Raises:
            - OSError when creating the temporary directory or config file fails.
        """
        self.home = tempfile.mkdtemp( prefix="row210-" )
        self.addCleanup( shutil.rmtree, self.home, True )
        os.mkdir( os.path.join( self.home, ".lupin" ), 0o750 )
        self.config = os.path.join( self.home, ".lupin", "config" )
        with open( self.config, "w" ) as handle: handle.write( LOGINS.replace( "password = x", "password = made-up-word" ) )

    def check( self, section="lupin", owner="owner@example.org", approvers=() ):
        """
        Run check_sign_in against self.home with the given parameters.

        Ensures:
            - returns the result of check_sign_in(self.home, section, owner, approvers)

        Raises:
            - nothing directly; propagates exceptions from check_sign_in
        """
        return check_sign_in( self.home, section, owner, approvers )

    def test_a_service_account_passes( self ):
        """
        Verify that a service account passes the credential check.

        Ensures:
            - `self.check()` returns `None`.

        Raises:
            - AssertionError when `self.check()` does not return `None`.
        """
        self.assertIsNone( self.check() )

    def test_a_section_that_is_not_there_is_named( self ):
        """
        Verify that requesting a missing section raises KernelRefused naming that section.

        Ensures:
            - Calling `self.check(section="absent")` raises `KernelRefused` matching `no section [absent]`.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( KernelRefused, r"no section \[absent\]" ): self.check( section="absent" )

    def test_a_section_without_a_password_is_refused( self ):
        """
        Verify that a config section without a password raises KernelRefused.

        Requires:
            - self.config is a writable path to the credential config file.

        Ensures:
            - A section with only an email is appended and rejected with the expected message.

        Raises:
            - nothing
        """
        with open( self.config, "a" ) as handle: handle.write( "\n[half]\nemail = half@example.org\n" )
        with self.assertRaisesRegex( KernelRefused, "both an email and a password" ): self.check( section="half" )

    def test_a_home_with_no_file_refuses_for_the_missing_section( self ):
        """
        Verify that a missing config file causes the check to raise KernelRefused.

        Requires:
            - self.config points to an existing file that can be removed.

        Ensures:
            - self.config is removed and self.check() raises KernelRefused for a missing section or unreadable file.

        Raises:
            - nothing
        """
        os.remove( self.config )
        with self.assertRaisesRegex( KernelRefused, r"no section \[lupin\]|cannot be read" ): self.check()

    def test_the_owners_address_is_refused_whatever_its_capitals( self ):
        """
        Verify that the owner address is refused regardless of letter case.

        Ensures:
            - `self.check` raises `KernelRefused` matching "owner's own account" for a mixed-case owner address.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( KernelRefused, "owner's own account" ): self.check( owner="SERVICE.LOGIN@lupin.deepily.ai" )

    def test_an_address_on_the_approver_map_is_refused( self ):
        """
        Verify that an email address in the approver map raises KernelRefused.

        Ensures:
            - Passing an address key in approvers raises KernelRefused matching "approver map".

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( KernelRefused, "approver map" ): self.check( approvers={ "service.login@Lupin.deepily.ai": "ada" } )

    def test_no_refusal_holds_the_password( self ):
        """
        Verify KernelRefused messages omit the password across refusal cases.

        Checks absent sections, owner mismatches, and approver mismatches through self.check.

        Ensures:
            - Each refusal case raises KernelRefused without leaking the test password.

        Raises:
            - AssertionError when a case does not raise KernelRefused or leaks the password.
        """
        cases = ( dict( section="absent" ), dict( owner="service.login@lupin.deepily.ai" ), dict( approvers=[ "service.login@lupin.deepily.ai" ] ) )
        for case in cases:
            with self.assertRaises( KernelRefused ) as caught: self.check( **case )
            self.assertNotIn( "made-up-word", str( caught.exception ) )

if __name__ == "__main__":
    unittest.main()
