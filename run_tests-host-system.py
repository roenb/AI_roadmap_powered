import subprocess
import json
import os
import datetime

PROJECT_ROOT = os.getcwd()

# Test results folders
BACKEND_TEST_RESULTS_FOLDER = os.path.join(PROJECT_ROOT, "test_results", "backend")
FRONTEND_TEST_RESULTS_FOLDER = os.path.join(PROJECT_ROOT, "deploysmart_ai", "test_results")

os.makedirs(BACKEND_TEST_RESULTS_FOLDER, exist_ok=True)
os.makedirs(FRONTEND_TEST_RESULTS_FOLDER, exist_ok=True)

def run_backend_unit_tests():
    """
    Runs backend (Python) unit tests using pytest.
    Saves structured results for analysis.
    Returns True if all tests pass, False otherwise.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(BACKEND_TEST_RESULTS_FOLDER, f"backend_test_results_{timestamp}.json")
    
    print("\\n🧪 Running backend (Python) unit tests...")

    # Run pytest with JSON output if pytest-json-report plugin is available
    test_cmd = "pytest --json-report --json-report-file=unit_test_report.json"
    result = subprocess.run(test_cmd, cwd=PROJECT_ROOT, shell=True, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"⚠️ Some backend unit tests failed. Exit code: {result.returncode}")
    else:
        print(f"✅ All backend unit tests passed.")

    # Capture the report
    report_file = os.path.join(PROJECT_ROOT, "unit_test_report.json")
    if os.path.exists(report_file):
        try:
            with open(report_file, "r", encoding="utf-8") as f:
                report = json.load(f)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=4)
            print(f"📝 Saved backend unit test results to {output_file}")
            os.remove(report_file)  # Optional: Clean up
        except Exception as e:
            print(f"⚠️ Failed to process backend test report JSON: {e}")
    else:
        print("⚠️ No backend test report generated. Make sure pytest-json-report plugin is installed.")

    return result.returncode == 0

def run_frontend_unit_tests():
    """
    Runs frontend (React) unit tests using Vitest reliably.
    Saves structured results for analysis.
    Returns True if all tests pass, False otherwise.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(FRONTEND_TEST_RESULTS_FOLDER, f"frontend_test_results_{timestamp}.json")
    
    print("\\n🧪 Running frontend (Vitest) unit tests...")

    frontend_folder = os.path.join(PROJECT_ROOT, "deploysmart_ai")

    if not os.path.isdir(frontend_folder):
        print(f"❌ Frontend folder does not exist at {frontend_folder}")
        return False

    # Construct the direct path to the vitest executable to avoid npx prompts
    vitest_executable = os.path.join(frontend_folder, 'node_modules', '.bin', 'vitest')
    
    # Check if the executable exists
    if not os.path.exists(vitest_executable):
        print(f"❌ ERROR: Vitest executable not found at {vitest_executable}")
        print("Please run 'npm install' inside the 'frontend' directory.")
        return False

    # Build command using a list of arguments for better cross-platform compatibility
    test_cmd_args = [
        vitest_executable,
        'run',
        '--reporter=json',
        f'--outputFile={output_file}'
    ]
    
    print(f"🔩 Executing command: {' '.join(test_cmd_args)}")
    # Set check=False to handle the result manually based on returncode
    result = subprocess.run(
        test_cmd_args, 
        cwd=frontend_folder, 
        capture_output=True, 
        text=True, 
        check=False
    )

    # Always print stdout and stderr for debugging
    if result.stdout:
        print("\\n📤 STDOUT:\\n" + result.stdout)
    if result.stderr:
        print("\\n📥 STDERR:\\n" + result.stderr)

    # Final status check
    if result.returncode == 0:
        print("✅ All frontend unit tests passed.")
    else:
        print(f"⚠️ Some frontend unit tests failed. Exit code: {result.returncode}")

    # Check if the output file was generated and is valid
    if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
        print(f"📝 Saved frontend unit test results to {output_file}")
    else:
        print(f"⚠️ Vitest did not generate the expected output file: {output_file}")
        fallback_log = os.path.join(FRONTEND_TEST_RESULTS_FOLDER, f"vitest_debug_{timestamp}.log")
        with open(fallback_log, "w", encoding="utf-8") as f:
            f.write("STDOUT:\\n" + result.stdout + "\\n\\nSTDERR:\\n" + result.stderr)
        print(f"📄 Debug output saved to {fallback_log}")

    return result.returncode == 0