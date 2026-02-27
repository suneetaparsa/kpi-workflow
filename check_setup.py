#!/usr/bin/env python3
"""
Setup verification script for KPI Workflow.
Checks that all dependencies and configurations are properly set up.
"""

import os
import sys
from pathlib import Path


def check_python_version():
    """Check Python version is 3.9+."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        return False, f"Python 3.9+ required, found {version.major}.{version.minor}"
    return True, f"Python {version.major}.{version.minor}.{version.micro}"


def check_dependencies():
    """Check that all required packages are installed."""
    required = [
        "yaml",
        "pandas",
        "gspread",
        "openai",
        "requests",
        "pydantic",
        "apscheduler",
    ]
    
    missing = []
    installed = []
    
    for package in required:
        try:
            __import__(package)
            installed.append(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        return False, f"Missing packages: {', '.join(missing)}"
    return True, f"All {len(installed)} core packages installed"


def check_config_files():
    """Check that config files exist."""
    base = Path(__file__).parent
    
    required_files = [
        "config/config.yaml",
        "config/thresholds.yaml",
    ]
    
    missing = []
    found = []
    
    for file in required_files:
        path = base / file
        if path.exists():
            found.append(file)
        else:
            missing.append(file)
    
    if missing:
        return False, f"Missing config files: {', '.join(missing)}"
    return True, f"All {len(found)} config files present"


def check_credentials():
    """Check Google credentials file."""
    base = Path(__file__).parent
    creds_path = base / "config" / "credentials.json"
    
    if not creds_path.exists():
        return False, "credentials.json not found (required for Google APIs)"
    
    # Check if it's the template
    with open(creds_path) as f:
        content = f.read()
        if "your-project-id" in content:
            return False, "credentials.json appears to be the template - please replace with real credentials"
    
    return True, "credentials.json present"


def check_environment_variables():
    """Check required environment variables."""
    optional_vars = {
        "OPENAI_API_KEY": "AI analysis",
        "SLACK_WEBHOOK_URL": "Slack notifications",
        "DASHBOARD_SPREADSHEET_ID": "Dashboard updates",
    }
    
    missing = []
    set_vars = []
    
    for var, purpose in optional_vars.items():
        if os.environ.get(var):
            set_vars.append(var)
        else:
            missing.append(f"{var} ({purpose})")
    
    if missing:
        return None, f"Optional vars not set: {', '.join(missing)}"
    return True, f"All {len(set_vars)} optional vars set"


def check_directory_structure():
    """Check that all required directories exist."""
    base = Path(__file__).parent
    
    required_dirs = [
        "src",
        "src/connectors",
        "src/processors",
        "src/alerting",
        "src/analytics",
        "src/dashboard",
        "src/models",
        "src/utils",
        "config",
    ]
    
    missing = []
    
    for dir_path in required_dirs:
        if not (base / dir_path).exists():
            missing.append(dir_path)
    
    if missing:
        return False, f"Missing directories: {', '.join(missing)}"
    return True, "Directory structure OK"


def main():
    """Run all checks."""
    print("\n" + "=" * 60)
    print("KPI Workflow Setup Verification")
    print("=" * 60 + "\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Directory Structure", check_directory_structure),
        ("Config Files", check_config_files),
        ("Google Credentials", check_credentials),
        ("Environment Variables", check_environment_variables),
    ]
    
    all_passed = True
    
    for name, check_func in checks:
        try:
            status, message = check_func()
            
            if status is True:
                icon = "✅"
            elif status is False:
                icon = "❌"
                all_passed = False
            else:  # None = warning
                icon = "⚠️"
            
            print(f"{icon} {name}: {message}")
        except Exception as e:
            print(f"❌ {name}: Error - {e}")
            all_passed = False
    
    print("\n" + "-" * 60)
    
    if all_passed:
        print("✅ All checks passed! Ready to run.")
        print("\nNext steps:")
        print("  1. Run the demo:   python demo.py")
        print("  2. Run workflow:   python main.py")
        print("  3. Start scheduler: python scheduler.py")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        print("\nQuick setup:")
        print("  1. pip install -r requirements.txt")
        print("  2. Copy config/credentials.template.json to config/credentials.json")
        print("  3. Set up your Google Cloud credentials")
        print("  4. Set environment variables (see .env.example)")
    
    print("\n" + "=" * 60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
