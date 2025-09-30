#!/usr/bin/env python3
"""
SMC Signals - Test runner script.

Usage:
    python run_tests.py [pytest options]
    
Examples:
    python run_tests.py                    # Run all tests
    python run_tests.py -v                 # Verbose output
    python run_tests.py tests/test_smc.py  # Run specific test file
    python run_tests.py -k "test_swing"    # Run tests matching pattern
"""

import sys
import subprocess
from pathlib import Path

def main():
    """Run pytest with appropriate configuration."""
    # Get the project root directory
    project_root = Path(__file__).parent
    
    # Build pytest command
    cmd = [
        sys.executable, "-m", "pytest",
        str(project_root / "tests"),
        "--verbose",
        "--tb=short",
        "--disable-warnings"
    ]
    
    # Add any additional arguments passed to this script
    if len(sys.argv) > 1:
        cmd.extend(sys.argv[1:])
    
    # Run pytest
    print(f"Running tests with command: {' '.join(cmd)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(cmd, cwd=project_root)
        sys.exit(result.returncode)
    except KeyboardInterrupt:
        print("\nTest run interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error running tests: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()