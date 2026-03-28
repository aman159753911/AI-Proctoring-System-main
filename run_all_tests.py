"""
TEST RUNNER - Executes Deep Testing, Failure Testing, and Red Team Testing
Generates comprehensive report of all test results
"""

import unittest
import sys
import json
import time
from datetime import datetime
from io import StringIO


def run_all_tests():
    """Execute all test suites and generate comprehensive report"""
    
    print("=" * 80)
    print("AI PROCTORING SYSTEM - COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    print(f"Test Execution Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Test suite results
    results = {
        "deep_testing": None,
        "failure_testing": None,
        "redteam_testing": None,
        "summary": {}
    }
    
    # Run Deep Testing
    print("-" * 80)
    print("1. DEEP TESTING SUITE")
    print("-" * 80)
    print("Tests comprehensive functionality, integration, and edge cases")
    print()
    
    try:
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName('tests_deep')
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        results["deep_testing"] = {
            "tests_run": result.testsRun,
            "successes": result.testsRun - len(result.failures) - len(result.errors),
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "success_rate": ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        if result.failures:
            print("\nFailed Tests:")
            for test, traceback in result.failures:
                print(f"  ✗ {test}: {traceback.split('AssertionError:')[-1].strip()[:100]}")
        
        if result.errors:
            print("\nErrors:")
            for test, traceback in result.errors:
                print(f"  ✗ {test}: {str(traceback)[:100]}")
    
    except Exception as e:
        print(f"Error running deep testing: {e}")
        results["deep_testing"] = {"error": str(e)}
    
    print()
    
    # Run Failure Testing
    print("-" * 80)
    print("2. FAILURE TESTING SUITE")
    print("-" * 80)
    print("Tests error handling, resilience, and edge cases")
    print()
    
    try:
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName('tests_failure')
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        results["failure_testing"] = {
            "tests_run": result.testsRun,
            "successes": result.testsRun - len(result.failures) - len(result.errors),
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "success_rate": ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        if result.failures:
            print("\nFailed Tests:")
            for test, traceback in result.failures:
                print(f"  ✗ {test}: {traceback.split('AssertionError:')[-1].strip()[:100]}")
        
        if result.errors:
            print("\nErrors:")
            for test, traceback in result.errors:
                print(f"  ✗ {test}: {str(traceback)[:100]}")
    
    except Exception as e:
        print(f"Error running failure testing: {e}")
        results["failure_testing"] = {"error": str(e)}
    
    print()
    
    # Run Red Team Testing
    print("-" * 80)
    print("3. RED TEAM TESTING SUITE")
    print("-" * 80)
    print("Tests security, vulnerabilities, and adversarial scenarios")
    print()
    
    try:
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName('tests_redteam')
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        results["redteam_testing"] = {
            "tests_run": result.testsRun,
            "successes": result.testsRun - len(result.failures) - len(result.errors),
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "success_rate": ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        if result.failures:
            print("\nFailed Security Tests:")
            for test, traceback in result.failures:
                print(f"  ✗ {test}: {traceback.split('AssertionError:')[-1].strip()[:100]}")
        
        if result.errors:
            print("\nSecurity Test Errors:")
            for test, traceback in result.errors:
                print(f"  ✗ {test}: {str(traceback)[:100]}")
    
    except Exception as e:
        print(f"Error running red team testing: {e}")
        results["redteam_testing"] = {"error": str(e)}
    
    # Generate Summary Report
    print()
    print("=" * 80)
    print("COMPREHENSIVE TEST SUMMARY REPORT")
    print("=" * 80)
    
    total_tests = 0
    total_passed = 0
    total_failed = 0
    total_errors = 0
    
    for test_type, result in results.items():
        if test_type != "summary" and result and "error" not in result:
            total_tests += result["tests_run"]
            total_passed += result["successes"]
            total_failed += result["failures"]
            total_errors += result["errors"]
    
    print()
    print("TEST SUITE RESULTS:")
    print("-" * 80)
    
    for test_type, result in results.items():
        if test_type == "summary":
            continue
        
        if result is None:
            print(f"{test_type.upper():.<40} SKIPPED")
        elif "error" in result:
            print(f"{test_type.upper():.<40} ERROR: {result['error']}")
        else:
            success_rate = result["success_rate"]
            status_icon = "✓" if result["failures"] == 0 and result["errors"] == 0 else "✗"
            print(f"{status_icon} {test_type.upper():.<35} {result['successes']}/{result['tests_run']} ({success_rate:.1f}%)")
            
            if result["failures"] > 0:
                print(f"   └─ Failures: {result['failures']}")
            if result["errors"] > 0:
                print(f"   └─ Errors: {result['errors']}")
    
    print()
    print("-" * 80)
    print("OVERALL STATISTICS:")
    print("-" * 80)
    print(f"Total Tests Executed:  {total_tests}")
    print(f"Tests Passed:          {total_passed}")
    print(f"Tests Failed:          {total_failed}")
    print(f"Tests Errored:         {total_errors}")
    
    if total_tests > 0:
        overall_rate = (total_passed / total_tests) * 100
        print(f"Overall Success Rate:  {overall_rate:.1f}%")
    
    print()
    print("=" * 80)
    print("KEY FINDINGS:")
    print("=" * 80)
    
    findings = []
    
    # Analyze results
    if results["deep_testing"] and "error" not in results["deep_testing"]:
        if results["deep_testing"]["success_rate"] < 100:
            findings.append(f"Deep Testing: Some functionality tests failed ({results['deep_testing']['failures']} failures)")
        else:
            findings.append("Deep Testing: All functionality tests PASSED ✓")
    
    if results["failure_testing"] and "error" not in results["failure_testing"]:
        if results["failure_testing"]["success_rate"] < 100:
            findings.append(f"Failure Testing: Error handling needs improvement ({results['failure_testing']['failures']} failures)")
        else:
            findings.append("Failure Testing: Error handling is ROBUST ✓")
    
    if results["redteam_testing"] and "error" not in results["redteam_testing"]:
        if results["redteam_testing"]["success_rate"] < 100:
            findings.append(f"Red Team Testing: SECURITY VULNERABILITIES DETECTED ({results['redteam_testing']['failures']} potential issues)")
        else:
            findings.append("Red Team Testing: No critical vulnerabilities found ✓")
    
    for finding in findings:
        print(f"  • {finding}")
    
    print()
    print("=" * 80)
    print(f"Test Execution Complete: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Save detailed report to JSON
    report_filename = f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    try:
        with open(report_filename, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\nDetailed report saved to: {report_filename}")
    except Exception as e:
        print(f"Could not save detailed report: {e}")
    
    return results


if __name__ == "__main__":
    results = run_all_tests()
    
    # Exit with error code if tests failed
    total_failed = 0
    for test_type in ["deep_testing", "failure_testing", "redteam_testing"]:
        if results[test_type] and "error" not in results[test_type]:
            total_failed += results[test_type]["failures"] + results[test_type]["errors"]
    
    sys.exit(1 if total_failed > 0 else 0)
