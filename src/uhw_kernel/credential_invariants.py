"""The credential checks the kernel makes at every start, before the first persona is started (D50, credential exposure).

Rulings of 2026-11-06 (D50, part 1, Section 4.4 as amended 2026-11-09) and of 2026-11-30 (row 177 of "Outstanding actions"):
  1  the owner's user id is not kernel configuration; the owner is named by the file `kernel lupin owner file` names,
     which `card_post.read_owner_address` has already read when this runs, so nothing here asks for it again
  2  the paths whose modes are checked are three, fixed here and in no setting: Lupin's credential folder, the
     service-login file, and the file `kernel lupin key file` names
The standard library only. `home` is the home folder of the kernel's account; a test passes a temporary one.
"""
import configparser
import os

CREDENTIAL_FOLDER  = ".lupin"
SERVICE_LOGIN_FILE = "config"
OWNER_SECTION      = "owner"

class KernelRefused( Exception ):
    """The kernel does not start; the text is what is reported."""

def list_credential_paths( home, key_file ):
    """
    Requires: key_file is the key file's full path, as `lupin_connection.load_lupin_connection` returned it
    Ensures : the three paths the start checks, in order: the folder, the service-login file, the key file
    """
    folder = os.path.join( home, CREDENTIAL_FOLDER )
    return ( folder, os.path.join( folder, SERVICE_LOGIN_FILE ), key_file )

def check_credential_invariants( home, key_file, approver_accounts ):
    """
    Requires: approver_accounts is the effective approver map of `GET /api/tasks/approval-settings`, or its accounts
    Ensures : returns nothing when the three checks pass
    Raises  : KernelRefused for an `[owner]` section in the service-login file; for a service login that is also an
              approver account; for one of the three paths that another account can reach
    """
    parser = configparser.ConfigParser( interpolation=None )
    parser.read( os.path.join( home, CREDENTIAL_FOLDER, SERVICE_LOGIN_FILE ) )
    if OWNER_SECTION in parser:
        raise KernelRefused( "[owner] section in ~/.lupin/config: remove it" )
    service = { parser[ section ].get( "email", "" ).lower() for section in parser.sections() if parser[ section ].get( "email" ) }
    clash   = service & { str( account ).lower() for account in approver_accounts }
    if clash:
        raise KernelRefused( f"service login on the approver map: {sorted( clash )}" )
    for path in list_credential_paths( home, key_file ):
        if os.path.exists( path ) and os.stat( path ).st_mode & 0o007:
            raise KernelRefused( f"{path} is readable by other accounts: files 640, directories 750" )
