import os
import subprocess
import json
import datetime


PROJECT_ROOT = os.getcwd()

# --- CORRECTED DOCKER COMPOSE FILE PATH ---
DOCKER_COMPOSE_FILE = os.path.join(PROJECT_ROOT, "deploysmart_ai", "docker-compose.dev.yml")
# --- END CORRECTION ---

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
    
    print("\n🧪 Running backend (Python) unit tests...")

    test_cmd = "pytest --json-report --json-report-file=unit_test_report.json"
    result = subprocess.run(test_cmd, cwd=PROJECT_ROOT, shell=True, capture_output=True, text=True, check=False)

    if result.returncode != 0:
        print(f"⚠️ Some backend unit tests failed. Exit code: {result.returncode}")
    else:
        print("✅ All backend unit tests passed.")

    report_file = os.path.join(PROJECT_ROOT, "unit_test_report.json")
    if os.path.exists(report_file):
        try:
            with open(report_file, "r", encoding="utf-8") as f:
                report = json.load(f)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=4)
            print(f"📝 Saved backend unit test results to {output_file}")
            os.remove(report_file)
        except Exception as e:
            print(f"⚠️ Failed to process backend test report JSON: {e}")
    else:
        print("⚠️ No backend test report generated. Make sure pytest-json-report plugin is installed.")

    return result.returncode == 0

# --- MODIFIED FUNCTION ---
def run_frontend_unit_tests(SONAR_PASSWORD=None):
    """
    Runs frontend (React) unit tests using Vitest inside the running Docker container.
    Saves structured results for analysis.
    Returns True if all tests pass, False otherwise.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    host_output_file = os.path.join(FRONTEND_TEST_RESULTS_FOLDER, f"frontend_test_results_{timestamp}.json")
    container_output_file = os.path.join("/app/test_results", f"frontend_test_results_{timestamp}.json")
    
    print("\n🧪 Running frontend (Vitest) unit tests inside the Docker container...")

    frontend_folder = os.path.join(PROJECT_ROOT, "deploysmart_ai")

    if not os.path.exists(DOCKER_COMPOSE_FILE):
        print(f"❌ Docker compose file not found at: {DOCKER_COMPOSE_FILE}")
        return False
        
    vitest_command_inside_container = f"npx vitest run --reporter=json --outputFile='{container_output_file}'"

    docker_exec_command = [
        "docker-compose",
        "-f", DOCKER_COMPOSE_FILE,
        "exec",
        "-T",
        "frontend",
        "sh", "-c",
        vitest_command_inside_container
    ]

    print(f"🔩 Executing command: {' '.join(docker_exec_command)}")
    
    # Create a copy of the current environment and add the password secret
    custom_env = os.environ.copy()
    if SONAR_PASSWORD:
        custom_env["SONAR_ADMIN_PASSWORD_SECRET"] = SONAR_PASSWORD

    result = subprocess.run(
        docker_exec_command, 
        cwd=frontend_folder, 
        capture_output=True, 
        text=True, 
        check=False,
        env=custom_env # Pass the custom environment to the subprocess
    )

    if result.stdout:
        print("\n📤 STDOUT:\n" + result.stdout)
    if result.stderr:
        print("\n📥 STDERR:\n" + result.stderr)

    if result.returncode == 0:
        print("✅ All frontend unit tests passed.")
    else:
        print(f"⚠️ Some frontend unit tests failed. Exit code: {result.returncode}")

    if os.path.exists(host_output_file) and os.path.getsize(host_output_file) > 0:
        print(f"📝 Saved frontend unit test results to {host_output_file}")
    else:
        print(f"⚠️ Vitest did not generate the expected output file on the host: {host_output_file}")
        fallback_log = os.path.join(FRONTEND_TEST_RESULTS_FOLDER, f"vitest_debug_{timestamp}.log")
        with open(fallback_log, "w", encoding="utf-8") as f:
            f.write("DOCKER EXEC STDOUT:\n" + result.stdout + "\n\nDOCKER EXEC STDERR:\n" + result.stderr)
        print(f"📄 Debug output saved to {fallback_log}")

    return result.returncode == 0