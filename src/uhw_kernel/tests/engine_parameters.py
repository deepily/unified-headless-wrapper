"""
The engines and models a real-engine test runs against, from the tier's settings.

`UHW_TEST_ENGINES` lists engine names, separated by commas or spaces. For each one, `UHW_TEST_MODEL_<ENGINE>`, the name in capitals, names its model. There is no default in code. A host that sets nothing runs no real-engine clause. A listed engine with no model is an error that names the variable.
"""
import os
import re

ENGINES_VARIABLE      = "UHW_TEST_ENGINES"
MODEL_VARIABLE_PREFIX = "UHW_TEST_MODEL_"


def read_test_engines( environment=None ):
    """
    Read the ( engine, model ) pairs the tier runs on.

    Requires:
        - environment maps variable names to text; None reads this process's own

    Ensures:
        - returns the pairs in the order the engines are listed, each engine once
        - returns an empty list when `UHW_TEST_ENGINES` is absent or blank: nothing is assumed

    Raises:
        - ValueError naming the variable when a listed engine has no model
    """
    environment = os.environ if environment is None else environment
    names       = [ name for name in re.split( r"[,\s]+", environment.get( ENGINES_VARIABLE, "" ).strip().lower() ) if name ]
    pairs       = []
    for name in dict.fromkeys( names ):
        variable = MODEL_VARIABLE_PREFIX + name.upper()
        model    = environment.get( variable, "" ).strip()
        if not model: raise ValueError( f"{variable} is not set: {ENGINES_VARIABLE} lists {name}, which needs a model" )
        pairs.append( ( name, model ) )
    return pairs


NOT_SET_REASON = f"not run: {ENGINES_VARIABLE} is not set, so there is no engine to run on"


def build_parameters( environment=None ):
    """
    Build the parameter list a real-engine test is collected under.

    Requires:
        - environment is as `read_test_engines` takes it

    Ensures:
        - returns `( engine, model )` pairs, one for each engine the settings name
        - returns, when none is named, one parameter marked as skipped with `NOT_SET_REASON`, so the tier reports the test not run and never drops it as an empty set

    Raises:
        - ValueError naming the variable when a listed engine has no model
    """
    import pytest
    pairs = read_test_engines( environment )
    if pairs: return pairs
    return [ pytest.param( None, None, id="unset", marks=pytest.mark.skip( reason=NOT_SET_REASON ) ) ]
