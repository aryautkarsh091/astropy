# Licensed under a 3-clause BSD style license - see LICENSE.rst

# namedtuple is needed for find_mod_objs so it can have a non-local module
from collections import namedtuple

import pytest

from .. import introspection
from ..introspection import (find_current_module, find_mod_objs,
                             isinstancemethod, minversion)


def test_pkg_finder():
    """
    Tests that the `find_current_module` function works. Note that
    this also implicitly tests compat.misc._patched_getmodule
    """
    mod1 = 'astropy.utils.introspection'
    mod2 = 'astropy.utils.tests.test_introspection'
    mod3 = 'astropy.utils.tests.test_introspection'
    assert find_current_module(0).__name__ == mod1
    assert find_current_module(1).__name__ == mod2
    assert find_current_module(0, True).__name__ == mod3


def test_find_current_mod():
    from sys import getrecursionlimit

    thismodnm = __name__

    assert find_current_module(0) is introspection
    assert find_current_module(1).__name__ == thismodnm
    assert find_current_module(getrecursionlimit() + 1) is None

    assert find_current_module(0, True).__name__ == thismodnm
    assert find_current_module(0, [introspection]).__name__ == thismodnm
    assert find_current_module(0, ['astropy.utils.introspection']).__name__ == thismodnm

    with pytest.raises(ImportError):
        find_current_module(0, ['faddfdsasewrweriopunjlfiurrhujnkflgwhu'])


def test_find_mod_objs():
    lnms, fqns, objs = find_mod_objs('astropy')

    # this import  is after the above call intentionally to make sure
    # find_mod_objs properly imports astropy on its own
    import astropy

    # just check for astropy.test ... other things might be added, so we
    # shouldn't check that it's the only thing
    assert 'test' in lnms
    assert astropy.test in objs

    lnms, fqns, objs = find_mod_objs(__name__, onlylocals=False)
    assert 'namedtuple' in lnms
    assert 'collections.namedtuple' in fqns
    assert namedtuple in objs

    lnms, fqns, objs = find_mod_objs(__name__, onlylocals=True)
    assert 'namedtuple' not in lnms
    assert 'collections.namedtuple' not in fqns
    assert namedtuple not in objs


def test_minversion():
    from types import ModuleType
    test_module = ModuleType(str("test_module"))
    test_module.__version__ = '0.12.2'
    good_versions = ['0.12', '0.12.1', '0.12.0.dev']
    bad_versions = ['1', '1.2rc1']
    for version in good_versions:
        assert minversion(test_module, version)
    for version in bad_versions:
        assert not minversion(test_module, version)


def test_minversion_dev():
    """Test minversion with dev versions that previously caused TypeError.

    Regression test for issue where LooseVersion comparison fails with
    mixed int/str version components (e.g., '1.14.3' vs '1.14dev').
    See https://bugs.python.org/issue30272
    """
    from types import ModuleType

    # Test case from the issue: numpy version 1.14.3 vs 1.14dev
    test_module = ModuleType(str("test_module"))
    test_module.__version__ = '1.14.3'

    # Should not raise TypeError and should return True (1.14.3 >= 1.14dev)
    # In PEP 440, release versions are greater than dev/pre-release versions
    assert minversion(test_module, '1.14dev')

    # Test more dev version scenarios
    test_module.__version__ = '1.14'
    # In PEP 440, '1.14' (release) >= '1.14dev' (pre-release)
    assert minversion(test_module, '1.14dev')

    test_module.__version__ = '1.15'
    assert minversion(test_module, '1.14dev')  # 1.15 >= 1.14dev

    test_module.__version__ = '1.13'
    assert not minversion(test_module, '1.14dev')  # 1.13 < 1.14dev

    # Test with rc versions
    test_module.__version__ = '2.0.0'
    assert minversion(test_module, '2.0rc1')  # 2.0.0 >= 2.0rc1 (release > pre-release)

    test_module.__version__ = '2.0rc2'
    assert not minversion(test_module, '2.0.0')  # 2.0rc2 < 2.0.0

    # Test with alpha/beta versions
    test_module.__version__ = '3.0.0'
    assert minversion(test_module, '3.0a1')  # 3.0.0 >= 3.0a1 (release > alpha)
    assert minversion(test_module, '3.0b1')  # 3.0.0 >= 3.0b1 (release > beta)

    test_module.__version__ = '3.0a2'
    assert not minversion(test_module, '3.0.0')  # 3.0a2 < 3.0.0 (alpha < release)
