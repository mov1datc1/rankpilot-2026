"""Module-level test functions, handed to the runner CI uses.

CI runs `python -m unittest discover`, which collects TestCase classes only: a file of plain
`def test_...` functions is imported and none of them runs, and pytest is not installed there.
A file written that way ends with

    load_tests = function_tests.loader(globals())

so the same functions run under unittest; pytest ignores the hook and collects them itself.
`test_function_tests_are_run.py` keeps every such file wired.
"""
import unittest


def loader(namespace):
    """The unittest `load_tests` hook of a module: its own module-level test functions."""
    def load_tests(loader, tests, pattern):
        for name in sorted(namespace):
            function = namespace[name]
            if name.startswith('test_') and callable(function) and getattr(function, '__module__', None) == namespace['__name__']:
                tests.addTest(unittest.FunctionTestCase(function))
        return tests
    return load_tests


def raises(error):
    """`with raises(Error):` without pytest."""
    return unittest.TestCase().assertRaises(error)
