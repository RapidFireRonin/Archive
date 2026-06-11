#!/usr/bin/env python
"""
Test runner script with summary output.
"""
import unittest
import sys
from io import StringIO


def run_tests():
    """Run all tests and display results."""
    print("=" * 70)
    print("Running Todo App Test Suite")
    print("=" * 70)
    print()
    
    # Discover and run tests
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromName('test_todo')
    
    # Run with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print()
    print("=" * 70)
    print("Test Summary")
    print("=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print("=" * 70)
    
    # Return exit code
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_tests())