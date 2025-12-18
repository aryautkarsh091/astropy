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
    """Test minversion with dev/rc version strings (issue #7647)."""
    from types import ModuleType

    # Test case from the issue: comparing '1.14.3' with '1.14dev'
    test_module = ModuleType(str("test_module"))
    test_module.__version__ = '1.14.3'

    # '1.14.3' should be >= '1.14dev'
    assert minversion(test_module, '1.14dev')

    # Test the case that doesn't fail with LooseVersion
    test_module.__version__ = '1.14'
    assert not minversion(test_module, '1.14dev')

    # Additional edge cases with dev versions
    test_module.__version__ = '1.14.0'
    assert minversion(test_module, '1.14dev')

    test_module.__version__ = '1.15.0'
    assert minversion(test_module, '1.14dev')

    # Test with rc versions
    test_module.__version__ = '1.14.3'
    assert minversion(test_module, '1.14rc1')

    test_module.__version__ = '1.14rc2'
    assert minversion(test_module, '1.14rc1')

    # Test version where installed is dev and required is stable
    test_module.__version__ = '1.14dev'
    assert not minversion(test_module, '1.14.0')

    test_module.__version__ = '1.15dev'
    assert minversion(test_module, '1.14.0')


def test_minversion_non_inclusive():
    """Test minversion with inclusive=False."""
    from types import ModuleType

    test_module = ModuleType(str("test_module"))
    test_module.__version__ = '1.14.3'

    # Should be True for versions strictly less than 1.14.3
    assert minversion(test_module, '1.14.2', inclusive=False)
    assert minversion(test_module, '1.14dev', inclusive=False)
    assert minversion(test_module, '1.14', inclusive=False)

    # Should be False for versions equal to or greater than 1.14.3
    assert not minversion(test_module, '1.14.3', inclusive=False)
    assert not minversion(test_module, '1.14.4', inclusive=False)
    assert not minversion(test_module, '1.15', inclusive=False)
