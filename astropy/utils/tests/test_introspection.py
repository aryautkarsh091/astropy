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


def test_minversion_with_dev_prerelease():
    """
    Test minversion with dev and pre-release versions that trigger
    LooseVersion TypeError due to mixed int/str components.
    Regression test for issue #7647.
    """
    from types import ModuleType

    # Test case from the issue: '1.14.3' >= '1.14dev'
    # This should return True because 1.14.3 > 1.14dev (release > pre-release)
    test_module = ModuleType(str("test_module"))
    test_module.__version__ = '1.14.3'
    assert minversion(test_module, '1.14dev')

    # Test that '1.14' >= '1.14dev' works (doesn't trigger TypeError)
    test_module.__version__ = '1.14'
    assert minversion(test_module, '1.14dev')

    # Test that a dev version doesn't satisfy a release requirement
    test_module.__version__ = '1.14dev'
    assert not minversion(test_module, '1.14')
    assert not minversion(test_module, '1.14.0')

    # Test other pre-release tags
    test_module.__version__ = '2.0.0'
    assert minversion(test_module, '2.0rc1')
    assert minversion(test_module, '2.0a1')
    assert minversion(test_module, '2.0b1')

    test_module.__version__ = '2.0rc1'
    assert not minversion(test_module, '2.0')
    assert not minversion(test_module, '2.0.0')

    # Test inclusive=False
    test_module.__version__ = '1.14.3'
    assert minversion(test_module, '1.14dev', inclusive=False)

    # Test pre-release to pre-release comparison
    test_module.__version__ = '1.14rc2'
    assert minversion(test_module, '1.14rc1')
    assert not minversion(test_module, '1.14rc3')

    # Test edge case: same version base, different tags
    test_module.__version__ = '1.14dev'
    assert minversion(test_module, '1.14dev', inclusive=True)
    assert not minversion(test_module, '1.14dev', inclusive=False)


def test_minversion_complex_dev_versions():
    """Test various complex version strings with dev/rc/alpha/beta tags."""
    from types import ModuleType
    test_module = ModuleType(str("test_module"))

    # Test version with multiple components and dev tag
    test_module.__version__ = '3.2.1'
    assert minversion(test_module, '3.2.0dev')
    assert minversion(test_module, '3.2dev')

    # Test that higher dev version still doesn't satisfy release
    test_module.__version__ = '3.2.999dev'
    assert not minversion(test_module, '3.3')
    assert minversion(test_module, '3.2')

    # Test numeric comparisons work correctly
    test_module.__version__ = '1.10.0'
    assert minversion(test_module, '1.9.9')
    assert not minversion(test_module, '1.11.0')
