"""
Locate the kernel's own folders for the tests, from this one file.

Every test that needs a fixture, a fake, the package or a sibling folder asks here instead of climbing from its own file. This is the only test file that reads `__file__`; the folder names are not repeated, so the package's rename at the relocation changes nothing here. The package is this file's grandparent folder.
"""
from pathlib import Path


def get_tests_root():
    """
    Locate the folder of the kernel's tests, with its fixtures and fakes.

    Ensures:
        - returns this file's folder as a resolved Path
    """
    return Path( __file__ ).resolve().parent


def get_package_root():
    """
    Locate the kernel package folder.

    Ensures:
        - returns the folder holding `tests/` as a Path
    """
    return get_tests_root().parent


def get_source_root():
    """
    Locate the folder the package is imported from.

    Ensures:
        - returns the folder holding the package as a Path
    """
    return get_package_root().parent


def get_project_root():
    """
    Locate the checkout that holds `src/`.

    Ensures:
        - returns the folder above the source root as a Path
    """
    return get_source_root().parent
