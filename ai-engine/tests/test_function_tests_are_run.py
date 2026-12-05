"""Every test written here is a test CI runs.

CI runs `python -m unittest discover` without pytest installed. A test file of module-level
functions that does not hand them to that runner, or that imports pytest, is a file whose tests
pass locally and never run where the release is checked."""
import glob
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class EveryTestRunsInCI(unittest.TestCase):
    def files(self):
        return [(os.path.basename(path), open(path, encoding='utf-8').read()) for path in sorted(glob.glob(os.path.join(HERE, 'test_*.py')))]

    def test_module_level_test_functions_are_handed_to_unittest(self):
        loose = [name for name, text in self.files()
                 if re.search(r'(?m)^def test_', text) and not re.search(r'(?m)^load_tests = function_tests\.loader\(globals\(\)\)', text)]
        self.assertEqual(loose, [])

    def test_no_test_needs_pytest(self):
        needy = [name for name, text in self.files() if re.search(r'(?m)^\s*(?:import pytest|from pytest\b)', text)]
        self.assertEqual(needy, [])

    def test_the_hook_runs_the_functions_of_its_own_module_only(self):
        import function_tests
        ran = []
        namespace = {'__name__': 'sample', 'helper': lambda: ran.append('helper'), 'other': unittest.TestCase}

        def test_one():
            ran.append('one')
        test_one.__module__ = 'sample'

        def test_borrowed():
            ran.append('borrowed')
        test_borrowed.__module__ = 'elsewhere'
        namespace.update(test_one=test_one, test_borrowed=test_borrowed)
        suite = function_tests.loader(namespace)(None, unittest.TestSuite(), None)
        result = unittest.TestResult()
        suite.run(result)
        self.assertEqual((ran, result.testsRun, result.wasSuccessful()), (['one'], 1, True))
        with function_tests.raises(ValueError):
            int('x')


if __name__ == '__main__':
    unittest.main()
