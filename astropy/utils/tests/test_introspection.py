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


def test_minversion_with_dev_version():
    """Test minversion with development/pre-release version strings.

    This tests the fix for the LooseVersion bug where comparing versions
    like '1.14.3' with '1.14dev' raises a TypeError.
    See: https://bugs.python.org/issue30272
    """
    from types import ModuleType
    test_module = ModuleType(str("test_module"))

    # Test the original failing case from the issue
    test_module.__version__ = '1.14.3'
    assert minversion(test_module, '1.14dev')

    # Test release version vs pre-release version
    test_module.__version__ = '1.14'
    assert minversion(test_module, '1.14dev')

    # Test pre-release version vs release version
    test_module.__version__ = '1.14dev'
    assert not minversion(test_module, '1.14')

    # Test earlier version vs pre-release
    test_module.__version__ = '1.13.9'
    assert not minversion(test_module, '1.14dev')

    # Test with rc (release candidate) versions
    test_module.__version__ = '1.0'
    assert minversion(test_module, '1.0rc1')

    test_module.__version__ = '1.0rc2'
    assert minversion(test_module, '1.0rc1')

    # Test with alpha/beta versions
    test_module.__version__ = '1.0beta'
    assert minversion(test_module, '1.0alpha')

    # Test with complex version strings
    test_module.__version__ = '2.0.1'
    assert minversion(test_module, '2.0.0dev')

    test_module.__version__ = '2.0.0'
    assert minversion(test_module, '2.0dev')
