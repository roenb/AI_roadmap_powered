import argparse
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

import subprocess
import json
import os
import datetime
from pathlib import Path
import sys
import re
import jsonschema
from dotenv import load_dotenv
import hashlib
import shutil
import time
import requests
from requests.exceptions import ConnectionError, Timeout
import yaml
from typing import Optional, Union, Tuple
import ast
import tempfile
from inflate_and_clean_patch import clean_trailing_whitespace, normalize_diff_prefixes, normalize_indentation_whitespace, correct_hunk_headers
from fast_diff_match_patch import diff as fast_diff
import difflib
import html
from unidiff import PatchSet
import io
import traceback

from urllib.parse import quote, unquote, urlencode

import patch_ng

try:
    from patch_context_builder import build_patch_context
    from run_tests import run_backend_unit_tests, run_frontend_unit_tests
    from freeze_manager import check_patch_against_freeze
    from fuzzy_checker import run_fuzzy_freeze_validation, check_security_patterns_in_patch
    from llm_issue_context_builder import build_llm_issue_context
except ImportError as e:
    print(f"Error importing local modules: {e}")
    print("Please ensure patch_context_builder.py, run_tests.py, freeze_manager.py, and fuzzy_checker.py are in the same directory or Python path.")
    sys.exit(1)


try:
    from sonarqubeextractor import SonarQubeExtractor
except ImportError as e:
    print(f"❌ Could not import SonarQubeExtractor: {e}")
    sys.exit(1)

try:
    from zapv2 import ZAPv2
except ImportError as e:
    print(f"❌ Could not import zapv2: {e}")
    print("Please install it: pip install zaproxy")
    sys.exit(1)


# Custom Tee class to duplicate output to multiple streams
class Tee(object):
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush() # Crucial for immediate display in terminal
    def flush(self):
        for f in self.files:
            f.flush()

# 🔥 Constants
PROJECT_ROOT = os.getcwd()
# Corrected the frontend folder path as per your script (used only for configuration, not for patch paths)
FRONTEND_FOLDER = os.path.join(PROJECT_ROOT, "deploysmart_ai")


# --- STEP 1: Load the root .env first for global settings ---
dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path, override=False)
    print(f"✅ Loaded environment variables from root .env file at: {dotenv_path}")
else:
    print(f"⚠️ No root .env file found at: {dotenv_path}")

# --- STEP 2: Load the frontend .env.local for specific settings ---
frontend_dotenv_path = os.path.join(FRONTEND_FOLDER, ".env.local")
if os.path.exists(frontend_dotenv_path):
    load_dotenv(frontend_dotenv_path, override=True)
    print(f"✅ Loaded environment variables from frontend .env.local at: {frontend_dotenv_path}")
else:
    print(f"⚠️ No .env.local file found in frontend folder at: {frontend_dotenv_path}")


# 🌐 Global Env-based Toggles and Tokens (defined immediately after .env loading)
ENABLE_SONARQUBE = os.getenv("ENABLE_SONARQUBE", "false").lower() == "true"
ENABLE_ZAP_SCAN = os.getenv("ENABLE_ZAP_SCAN", "false").lower() == "true"
SONAR_TOKEN = os.getenv("SONAR_LOGIN_TOKEN")

# --- ZAP Counter Configuration ---
ZAP_SCAN_COUNTER_FILE = os.path.join(PROJECT_ROOT, "zap_scan_counter.json")
DEFAULT_ZAP_BASELINE_SCAN_THRESHOLD = 1
DEFAULT_ZAP_ACTIVE_SCAN_THRESHOLD = 5

# Global variable to store current counter state
zap_current_counter_state = {
    "baseline_scans_since_last_active": 0,
    "total_baseline_scans_run": 0,
    "total_active_scans_run": 0,
    "metadata": {
        "description": "Stores counters for OWASP ZAP scans to control scan frequency in patch management system.",
        "baseline_threshold_for_active": DEFAULT_ZAP_ACTIVE_SCAN_THRESHOLD,
        "scan_types": ["baseline", "active"]
    }
}

# --- Remaining Constants and Folder Setup ---
PATCHES_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES")
PATCH_REQUESTS_FOLDER = os.path.join(PATCHES_FOLDER, "patch_requests")
PATCH_REQUESTS_IN_PROGRESS_FOLDER = os.path.join(PATCHES_FOLDER, "patch_requests_in_progress")
PATCH_REQUESTS_ARCHIVE_FOLDER = os.path.join(PATCHES_FOLDER, "patch_requests_archive")
PATCH_REQUESTS_ERROR_FOLDER = os.path.join(PATCHES_FOLDER, "patch_requests_error")

PATCH_CONTEXT_FOLDER = os.path.join(PROJECT_ROOT, "patch_context")
PATCH_LOG_FILE = os.path.join(PROJECT_ROOT, "applied_patches.json")
BACKUP_FOLDER = os.path.join(PROJECT_ROOT, "patch_backups")
SOURCE_EXTRACT_FOLDER = os.path.join(PROJECT_ROOT, "extracted_source")
ANALYSIS_FOLDER = os.path.join(PROJECT_ROOT, "eslint_analysis")
EXTRACTED_PATCH_FOLDER = os.path.join(PATCHES_FOLDER, "extracted")

PURE_DIFF_STAGING_FOLDER = os.path.join(PATCHES_FOLDER, "pure_diff_staging")


ERROR_ARTIFACTS_FOLDER = os.path.join(PATCH_REQUESTS_ERROR_FOLDER, "artifacts")
DEBUG_INTERMEDIATE_FILES_FOLDER = os.path.join(PROJECT_ROOT, "debug_intermediate_files") # NEW

# --- Load admin password from file if present ---
SONAR_USERNAME = "admin"
SONAR_PASSWORD = None
SONAR_PASSWORD_PATH = os.path.join(PROJECT_ROOT, "sonarqube_admin_password.txt")
if os.path.exists(SONAR_PASSWORD_PATH):
    with open(SONAR_PASSWORD_PATH, "r") as f:
        SONAR_PASSWORD = f.read().strip()
    if SONAR_PASSWORD:
        print("🔐 Loaded SonarQube admin password from file.")


# Log files for request-level deduplication
REQUEST_ID_LOG = os.path.join(PROJECT_ROOT, 'applied_request_ids.json')
REQUEST_HASH_LOG = os.path.join(PROJECT_ROOT, 'applied_request_hashes.json')
INDIVIDUAL_PATCH_HASH_LOG = os.path.join(PROJECT_ROOT, 'applied_individual_patch_hashes.json')

# 🔥 Ensure essential directories exist
for folder_path in [
    PATCHES_FOLDER, PATCH_REQUESTS_FOLDER, PATCH_REQUESTS_IN_PROGRESS_FOLDER,
    PATCH_REQUESTS_ARCHIVE_FOLDER, PATCH_REQUESTS_ERROR_FOLDER,
    EXTRACTED_PATCH_FOLDER, BACKUP_FOLDER, SOURCE_EXTRACT_FOLDER,
    ANALYSIS_FOLDER, PATCH_CONTEXT_FOLDER,
    ERROR_ARTIFACTS_FOLDER, 
    PURE_DIFF_STAGING_FOLDER 
]:
    os.makedirs(folder_path, exist_ok=True)


# Global variable to store paths to the interim JSON patch files
NEW_PATCHES = [] # This list will hold paths to the JSON .patch files in EXTRACTED_PATCH_FOLDER

# NEW Global variable to store paths to the generated pure .diff files
PURE_DIFF_FILES_TO_APPLY = [] # This list will hold paths to the raw .diff files in PURE_DIFF_STAGING_FOLDER


# --- Configure Comprehensive Terminal Logging (NEW ADDITION) ---
LOGS_DIR = os.path.join(PROJECT_ROOT, "run_logs")
os.makedirs(LOGS_DIR, exist_ok=True)
COMPREHENSIVE_LOG_FILE = os.path.join(LOGS_DIR, f"full_patch_run_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")

# Initialize log_file_handle to None at the top level
log_file_handle = None

# --- START OF THE MAIN EXECUTION BLOCK WITH LOGGING REDIRECTION ---
original_stdout = sys.stdout # Store original stdout
original_stderr = sys.stderr # Store original stderr



def log_code_content_url_encoded(log_path: Path, section_title: str, content: str, original_file_path: str = "N/A"):
    """
    Appends a section to the patch log, with code content URL-encoded as inline HTML.
    Useful for debugging exact characters including whitespace and newlines.
    """
    if not isinstance(content, str):
        content = str(content) # Ensure content is a string for encoding

    # Replace common invisible characters with visible indicators for clarity in logs
    # Note: `·` (middle dot) for space, `→` for tab, `¶` for newline (\n), `§` for carriage return (\r)
    display_content = content.replace(' ', '·') \
                             .replace('\t', '→\t') \
                             .replace('\n', '¶\n') \
                             .replace('\r', '§\r')
    
    encoded_content = quote(display_content, safe='') # URL-encode the content

    html_log_entry = f"""
    <details>
        <summary><b>{section_title}</b> (File: {original_file_path})</summary>
        <p><b>URL Encoded:</b> <code>{encoded_content}</code></p>
        <p><b>Decoded (with visible whitespace & newlines):</b></p>
        <pre style="background-color: #f0f0f0; padding: 10px; border-radius: 5px; overflow-x: auto; white-space: pre-wrap; word-break: break-all;">{display_content}</pre>
    </details>
    """
    append_patch_log(log_path, "", html_log_entry) # Use append_patch_log, but don't add redundant title.


try:
    # Attempt to open the log file and redirect stdout/stderr
    log_file_handle = open(COMPREHENSIVE_LOG_FILE, 'w', encoding='utf-8', buffering=1)
    sys.stdout = Tee(original_stdout, log_file_handle)
    sys.stderr = Tee(original_stderr, log_file_handle)

    # Print initial log messages (now captured by Tee)
    print(f"--- Starting Comprehensive Patch Run Log ---")
    print(f"Log file: {COMPREHENSIVE_LOG_FILE}")
    print(f"Timestamp: {datetime.datetime.now().isoformat()}")
    print("-" * 40)

    def is_patch_already_applied(diff_str: str, file_path: str, patch_hash: str = None) -> bool:
        """
        Detects if a patch is already applied to a file using two methods:
        1. Optional hash-based verification for quick checks.
        2. Patch hunk content matching for robust verification.
        """
        print(f"DEBUG: Entering is_patch_already_applied for {file_path}")
        if not os.path.exists(file_path):
            print(f"ℹ️ Target file does not exist: {file_path}. Patch is not applied.")
            return False

        # Method 1: Hash-based check (optional but fast)
        if patch_hash:
            with open(file_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
                # For now, unused; prefer hunk-level match
                pass

        # Method 2: Hunk-by-hunk content matching (robust)
        try:
            # Normalize diff before parsing
            normalized_diff_str_for_parse = clean_trailing_whitespace(normalize_indentation_whitespace(diff_str))
            normalized_diff_str_for_parse = normalize_diff_prefixes(normalized_diff_str_for_parse)
            normalized_diff_str_for_parse = correct_hunk_headers(normalized_diff_str_for_parse)

            patch_set = PatchSet(io.StringIO(normalized_diff_str_for_parse))
            if not patch_set:
                print("⚠️ PatchSet is empty. No hunks to check.")
                return False

            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                file_lines = f.readlines()

            # Normalize the entire file content once
            file_content_normalized = clean_trailing_whitespace(normalize_indentation_whitespace("".join(file_lines))).strip()

            for patched_file in patch_set:
                for hunk in patched_file:
                    # Reconstruct the content of the hunk's 'new' section (+ and ' ' lines)
                    # unidiff.Line objects have 'value' for content, not 'line'.
                    # Ensure to strip the diff prefix (+, -, ' ') here, as .value includes it.
                    hunk_new_lines_list = []
                    for line_obj in hunk:
                        if line_obj.is_added or line_obj.is_context:
                            hunk_new_lines_list.append(line_obj.value[1:].rstrip('\n'))  # Strip diff prefix
                    hunk_new_content_raw = '\n'.join(hunk_new_lines_list)
                    hunk_new_content_clean = clean_trailing_whitespace(normalize_indentation_whitespace(hunk_new_content_raw)).strip()

                    # Reconstruct the content of the hunk's 'old' section (- and ' ' lines)
                    hunk_old_lines_list = []
                    for line_obj in hunk:
                        if line_obj.is_removed or line_obj.is_context:
                            hunk_old_lines_list.append(line_obj.value[1:].rstrip('\n'))  # Strip diff prefix
                    hunk_old_content_raw = '\n'.join(hunk_old_lines_list)
                    hunk_old_content_clean = clean_trailing_whitespace(normalize_indentation_whitespace(hunk_old_content_raw)).strip()

                    if hunk_new_content_clean in file_content_normalized:
                        if hunk_old_content_clean not in file_content_normalized:
                            print(f"✅ Hunk already applied to {os.path.basename(file_path)}.")
                            continue
                        else:
                            print(f"🔄 Patch hunk contains both old and new content — likely partially applied.")
                            return False
                    else:
                        print(f"🔄 Patch hunk not found in file: {os.path.basename(file_path)}")
                        return False

            print(f"✅ All hunks appear already applied to: {file_path}")
            return True

        except Exception as e:
            print(f"❌ Exception during patch match check: {e}")
            traceback.print_exc()
            return False


    def clean_patch_artifacts(target_dir: str, success: bool):
        """
        Cleans up .orig and .rej files in a directory.
        This is only executed if the patch application was successful.
        """
        print(f"DEBUG: Entering clean_patch_artifacts for directory: {target_dir}, success status: {success}")
        if not success:
            print("ℹ️ Skipping cleanup: Patch application did not succeed.")
            return

        if not os.path.isdir(target_dir):
            print(f"⚠️ Target directory does not exist or is not a directory: {target_dir}")
            return

        files_to_clean = []
        for root, _, files in os.walk(target_dir):
            for filename in files:
                if filename.endswith(('.orig', '.rej')):
                    files_to_clean.append(os.path.join(root, filename))

        if not files_to_clean:
            print("✅ No .orig or .rej files to clean up.")
            return

        print(f"🧹 Cleaning up {len(files_to_clean)} patch artifact files...")
        for file_path in files_to_clean:
            try:
                os.remove(file_path)
                print(f" - Removed: {file_path}")
            except OSError as e:
                print(f"❌ Error removing file {file_path}: {e}")
        print("🧹 Cleanup complete.")
        
    def finalize_patch_safety(diff_path: str):
        import re

        with open(diff_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        sanitized_lines = []
        for i, line in enumerate(lines):
            # Normalize whitespace indentation for all lines (replace tabs with 4 spaces)
            if line.startswith((" ", "+", "-")):
                # Only sanitize diff lines, not hunk headers or file paths
                prefix = line[0]
                content = line[1:]
                content = content.replace("\t", "    ")  # Replace tab with 4 spaces
                sanitized_lines.append(prefix + content)
            elif line.startswith("@@"):
                # Validate and fix malformed hunk header line
                if not re.match(r"^@@ -\d+(,\d+)? \+\d+(,\d+)? @@", line.strip()):
                    print(f"⚠️ Fixing malformed hunk header on line {i + 1}: {line.strip()}")
                    # crude fallback: replace malformed hunk with one that won't break
                    sanitized_lines.append("@@ -1,1 +1,1 @@\n")
                else:
                    sanitized_lines.append(line)
            else:
                sanitized_lines.append(line)

        with open(diff_path, "w", encoding="utf-8") as f:
            f.writelines(sanitized_lines)

        print(f"🛠 Final patch sanitation complete: {diff_path}")

    def sanitize_diff_headers_and_hunks(diff_path, abs_target_path, rel_path_for_header):
        """
        Rewrite diff headers to canonical form and sanitize any hunk offsets that cause patch failure.
        """
        import re

        with open(diff_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        sanitized_lines = []
        for i, line in enumerate(lines):
            # Normalize the diff headers
            if line.startswith('--- '):
                sanitized_lines.append(f"--- a/{rel_path_for_header}\n")
            elif line.startswith('+++ '):
                sanitized_lines.append(f"+++ b/{rel_path_for_header}\n")
            # Fix broken hunk lines (e.g. malformed @@@)
            elif re.match(r'^@@ -\d+,\d+ \+\d+,\d+ @@', line):
                # Re-emit valid hunk line as-is (already correct if regenerated)
                sanitized_lines.append(line)
            elif re.match(r'^@@ -\d+ \+\d+ @@', line):  # malformed compressed hunk?
                print(f"⚠️ Fixing malformed hunk at line {i + 1}")
                line = re.sub(r'@@ -(\d+) \+(\d+) @@', r'@@ -\1,1 +\2,1 @@', line)
                sanitized_lines.append(line)
            else:
                sanitized_lines.append(line)

        with open(diff_path, "w", encoding="utf-8") as f:
            f.writelines(sanitized_lines)


    def normalize_hunk_headers(diff_path: str):
        with open(diff_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        normalized_lines = []
        for line in lines:
            if line.startswith("@@"):
                match = re.match(r"@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@", line)
                if match:
                    old_start, old_count, new_start, new_count = match.groups()
                    old_start = int(old_start)
                    new_start = int(new_start)

                    # If Git puts new_start < old_start, fix by aligning to old_start
                    if new_start < old_start:
                        line = line.replace(f"+{new_start}", f"+{old_start}")
                else:
                    print(f"⚠️ Malformed hunk skipped: {line.strip()}")

            normalized_lines.append(line)

        with open(diff_path, "w", encoding="utf-8") as f:
            f.writelines(normalized_lines)
        print(f"🧽 Hunk headers normalized in: {diff_path}")
        
    def validate_regenerated_patch(diff_path, target_file):
        with open(diff_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for idx, line in enumerate(lines):
            if line.startswith("@@"):
                m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))?", line)
                if not m:
                    raise ValueError(f"Malformed hunk header at line {idx}: {line.strip()}")

                pre_start = int(m.group(1))
                pre_len = int(m.group(2) or 1)

                with open(target_file, "r", encoding="utf-8") as tf:
                    target_lines = tf.readlines()

                if len(target_lines) < pre_start + pre_len - 1:
                    raise ValueError(f"Patch hunk exceeds file bounds: needs {pre_start + pre_len - 1} lines, file only has {len(target_lines)}")

        print(f"✅ Patch validation passed for {diff_path}")
        

    def align_snippet_indentation_to_file(snippet: str, target_file: str) -> str:
        """
        Attempts to align snippet indentation to the target file's style.
        This version focuses on character canonicalization and preserving structure.
        """
        print(f"DEBUG: Entering align_snippet_indentation_to_file for {os.path.basename(target_file)}")
        
        try:
            with open(target_file, 'r', encoding='utf-8', errors='replace') as f:
                file_lines_raw = f.readlines()
            
            # Canonicalize file lines: convert NBSP, tabs, and ensure consistent newlines
            file_lines_canonical = [
                clean_trailing_whitespace(normalize_indentation_whitespace(sanitize_string(line))).rstrip('\n')
                for line in file_lines_raw
            ]
            # Remove empty lines from end to ensure consistent length for matching if relevant
            while file_lines_canonical and not file_lines_canonical[-1].strip():
                file_lines_canonical.pop()
            
        except Exception as e:
            print(f"WARNING: Could not read or canonicalize {target_file} for alignment: {e}")
            return snippet # Return original snippet if target file is unreadable/bad

        # Canonicalize snippet lines: convert NBSP, tabs, and ensure consistent newlines
        snippet_lines_raw = snippet.splitlines()
        snippet_lines_canonical = [
            clean_trailing_whitespace(normalize_indentation_whitespace(sanitize_string(line))).rstrip('\n')
            for line in snippet_lines_raw
        ]
        while snippet_lines_canonical and not snippet_lines_canonical[-1].strip():
            snippet_lines_canonical.pop()
        
        if not snippet_lines_canonical:
            print("[DEBUG] Snippet is empty after canonicalization. Returning original.")
            return snippet

        print(f"[DEBUG] Align: Snippet canonical lines ({len(snippet_lines_canonical)}): {repr(snippet_lines_canonical)}")
        print(f"[DEBUG] Align: File canonical lines ({len(file_lines_canonical)}): {repr(file_lines_canonical)}")

        # Try to find the exact match of the canonical snippet within the canonical file content
        matched_start_index_in_file = -1
        for i in range(len(file_lines_canonical) - len(snippet_lines_canonical) + 1):
            window = file_lines_canonical[i : i + len(snippet_lines_canonical)]
            if window == snippet_lines_canonical:
                matched_start_index_in_file = i
                break

        if matched_start_index_in_file != -1:
            print(f"[DEBUG] Alignment: Found exact canonical match at file line {matched_start_index_in_file + 1}.")
            # If a match is found, rebuild the snippet using the *original* raw lines from the file
            # to preserve its specific indentation, but ensure each line is character-sanitized.
            reconstructed_snippet_lines = []
            for i in range(len(snippet_lines_raw)):
                file_line_idx = matched_start_index_in_file + i
                if file_line_idx < len(file_lines_raw):
                    # Use the original file line, but sanitize it for invisible chars
                    reconstructed_snippet_lines.append(sanitize_string(file_lines_raw[file_line_idx].rstrip('\n')))
                else:
                    # If snippet is longer than matched block (unlikely), use canonical snippet line
                    reconstructed_snippet_lines.append(snippet_lines_canonical[i])
            
            reconstructed_snippet = "\n".join(reconstructed_snippet_lines)
            print("[DEBUG] Matched lines from file used to reconstruct snippet indentation.")
            print(f"[DEBUG] Reconstructed snippet (repr): {repr(reconstructed_snippet)}")
            return reconstructed_snippet
        else:
            print("[DEBUG] Line-by-line alignment failed: No exact canonical match found.")
            print("[DEBUG] Returning original snippet as is.")
            return snippet # Return original snippet if no exact match found

    def is_patch_hunk_misaligned(diff_filepath: str, target_file: str, skip_indent_normalization: bool = False) -> dict:

        """
        Checks if the pre-image hunk in a unified diff (read from diff_filepath) matches the
        actual file content.
        Returns: (bool, dict) -> (is_misaligned, debug_info).
                 True (misaligned) means 'info' will contain 'expected' and 'actual' for debugging.
                 False (aligned or unable to determine) means 'info' will be simpler (e.g., just 'reason').
        """
        log_prefix = "is_patch_hunk_misaligned"
        
        current_check_log_path = None
        try:
            log_id = f"hunk_align_check_{os.path.basename(diff_filepath)}_{datetime.datetime.now().strftime('%H%M%S_%f')}"
            current_check_log_path = start_patch_log(log_id, base_dir="hunk_check_logs")
            print(f"DEBUG: Detailed hunk alignment check log started at: {current_check_log_path}")
        except Exception as e:
            print(f"WARNING: Could not create dedicated log for hunk alignment check: {e}. Logging to terminal only.")

        print(f"DEBUG: Entering {log_prefix} for diff_filepath: {diff_filepath}, target_file: {target_file}")
        
        if current_check_log_path:
            log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Input Diff Filepath", diff_filepath)
            log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Input Target Filepath", target_file)

        # --- Phase 1: Read Diff File and Extract Pre-Image Hunk ---
        diff_lines_raw = []
        if not os.path.exists(diff_filepath) or not os.path.isfile(diff_filepath) or os.path.getsize(diff_filepath) == 0:
            reason = f"Diff file for hunk check is empty or non-existent: {diff_filepath}"
            print(f"DEBUG: {log_prefix}: {reason}")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Pre-Check Result", reason)
            return (False, {"reason": reason}) # Cannot check alignment if no diff to read.

        try:
            with open(diff_filepath, "r", encoding="utf-8", errors='replace') as f:
                diff_lines_raw = f.readlines()
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Raw Diff Content Read", "".join(diff_lines_raw), diff_filepath)
        except Exception as e:
            reason = f"Error reading diff file {diff_filepath}: {e}"
            print(f"ERROR: {log_prefix}: {reason}")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Pre-Check Error", reason)
            return (False, {"reason": reason}) # Cannot check alignment if diff file is unreadable.

        hunk_header_found = False
        start_line = 0
        num_lines = 0
        pre_image_lines_from_diff = [] # Raw lines from diff (context and removed lines)

        for i, line in enumerate(diff_lines_raw):
            if line.startswith("@@ "):
                hunk_header_found = True
                hunk_match = re.match(r"@@ -(\d+),(\d+) \+\d+,\d+ @@", line)
                if not hunk_match:
                    print(f"WARNING: {log_prefix}: Malformed hunk header found: {line.strip()}. Skipping this header.")
                    if current_check_log_path:
                        log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Malformed Hunk Header", line.strip())
                    continue # Try next line for a valid hunk header

                start_line = int(hunk_match.group(1))
                num_lines = int(hunk_match.group(2))
                print(f"DEBUG: {log_prefix}: Found hunk header at line {i+1}. Old start: {start_line}, Old length: {num_lines}")
                if current_check_log_path:
                    log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Hunk Header Found", f"Line: {i+1}, Old Start: {start_line}, Old Length: {num_lines}")

                # Extract pre-image lines (lines starting with ' ' or '-') from the hunk
                for patch_line_idx in range(i + 1, len(diff_lines_raw)):
                    patch_line = diff_lines_raw[patch_line_idx]
                    
                    # Stop if we hit another hunk header or a new file header
                    if patch_line.startswith("@@") or patch_line.startswith("---") or patch_line.startswith("+++") or patch_line.startswith("diff"):
                        break
                    
                    if patch_line.startswith("+"):
                        continue # Skip additions
                    
                    if patch_line.startswith("-") or patch_line.startswith(" "):
                        content_without_prefix = patch_line[1:].rstrip("\n")
                        pre_image_lines_from_diff.append(content_without_prefix)
                    
                    # Heuristic to stop gathering lines: if we have enough lines for the hunk OR
                    # we've reached the end of the diff or another significant diff line.
                    if len(pre_image_lines_from_diff) >= num_lines and \
                       (patch_line_idx + 1 == len(diff_lines_raw) or \
                        diff_lines_raw[patch_line_idx + 1].startswith('@@') or \
                        diff_lines_raw[patch_line_idx + 1].startswith('---') or \
                        diff_lines_raw[patch_line_idx + 1].startswith('+++')):
                        break
                break # Exit the loop once the first valid hunk is processed and its lines extracted
        
        # If no valid hunk header or no pre-image lines were extracted from the diff
        if not hunk_header_found or not pre_image_lines_from_diff:
            reason = "No valid hunk header or extractable pre-image lines found in diff file."
            print(f"DEBUG: {log_prefix}: {reason}")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Pre-Check Result", reason)
            return (False, {"reason": reason}) # Cannot check alignment if diff hunk content is missing.

        if current_check_log_path:
            log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Extracted Raw Pre-Image Lines (from diff)", "\n".join(pre_image_lines_from_diff))
            print(f"DEBUG: {log_prefix}: Extracted {len(pre_image_lines_from_diff)} raw pre-image lines from diff.")


        # --- Phase 2: Read Target File and Extract Corresponding Slice ---
        actual_lines_from_target = []
        if not os.path.exists(target_file) or not os.path.isfile(target_file):
            reason = f"Target file does not exist: {target_file}"
            print(f"DEBUG: {log_prefix}: {reason}")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Target File Status", reason)
            # Cannot compare, but this state is a misalignment for the patch.
            # We'll let the direct 'git apply' handle missing file for clarity,
            # so this check explicitly returns False for non-comparable scenarios.
            return (False, {"reason": reason})

        try:
            with open(target_file, "r", encoding="utf-8", errors='replace') as tf:
                actual_lines_from_target = tf.readlines()
        except Exception as e:
            reason = f"Error reading target file {target_file}: {e}"
            print(f"ERROR: {log_prefix}: {reason}")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Target File Status", reason)
            # Cannot compare, this state will likely cause git apply to fail.
            # Return False here, indicating we couldn't complete the alignment check.
            return (False, {"reason": reason})

        # Calculate the slice from the target file based on hunk header
        start_idx_target = max(0, start_line - 1) # Convert to 0-based index
        end_idx_target = min(len(actual_lines_from_target), start_idx_target + num_lines)
        actual_slice_from_target = [l.rstrip("\n") for l in actual_lines_from_target[start_idx_target:end_idx_target]]

        if current_check_log_path:
            log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Raw Slice from Target File (Lines {start_idx_target+1}-{end_idx_target})", "\n".join(actual_slice_from_target), target_file)
            print(f"DEBUG: {log_prefix}: Read {len(actual_slice_from_target)} lines from target file for comparison slice.")

        # --- Phase 3: Normalize and Compare ---
        # Normalize both content slices for robust whitespace and line ending independent comparison.
        # Bypass this step if skip_indent_normalization is True.
        if skip_indent_normalization:
            pre_image_lines_normalized = pre_image_lines_from_diff
            actual_slice_normalized = actual_slice_from_target
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: (SKIPPED) Normalized Pre-Image Lines (from diff)", "\n".join(pre_image_lines_normalized))
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: (SKIPPED) Normalized Actual Slice (from target file)", "\n".join(actual_slice_normalized))
                print(f"DEBUG: {log_prefix}: Skipped indentation normalization for comparison.")
        else:
            pre_image_lines_normalized = [normalize_indentation_whitespace(line) for line in pre_image_lines_from_diff]
            actual_slice_normalized = [normalize_indentation_whitespace(line) for line in actual_slice_from_target]
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Normalized Pre-Image Lines (from diff)", "\n".join(pre_image_lines_normalized))
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Normalized Actual Slice (from target file)", "\n".join(actual_slice_normalized))
                print(f"DEBUG: {log_prefix}: Performed normalization for comparison.")

        # Final comparison: if normalized slices are different, it's a misalignment.
        if actual_slice_normalized != pre_image_lines_normalized:
            # Mismatch detected. Return True along with comprehensive debug info.
            debug_info = {
                "hunk_start_line": start_line,
                "num_lines_expected_in_hunk": num_lines,
                "num_lines_actual_in_slice": len(actual_slice_from_target),
                "expected_normalized_plain": pre_image_lines_normalized, # Keep the plain version
                "actual_normalized_plain": actual_slice_normalized,     # Keep the plain version
                "expected_normalized_url_encoded": [quote(line, safe='') for line in pre_image_lines_normalized], # ADDED URL ENCODED
                "actual_normalized_url_encoded": [quote(line, safe='') for line in actual_slice_normalized],     # ADDED URL ENCODED
                "reason": "Pre-image hunk content mismatch (after normalization)",
                # Keep detailed_diff_ops if you added it previously, it's also useful
                # "detailed_diff_ops": [(op, repr(text)) for op, text in detailed_changes] 
            }
            print(f"DEBUG: {log_prefix}: Mismatch detected! Hunk starts at line {start_line}. Check URL-encoded content in log.")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Mismatch Detected Details (URL-Encoded)", json.dumps(debug_info, indent=2))

            return (True, debug_info)
        else:
            # No mismatch. Return False indicating alignment.
            print(f"DEBUG: {log_prefix}: Hunk content matched successfully.")
            if current_check_log_path:
                log_code_content_url_encoded(current_check_log_path, f"{log_prefix}: Check Result", "Hunk content matched successfully (no misalignment).")
            return (False, {}) # Returns False, and an empty dict.

    def _extract_hunk_contents_from_diff(diff_string: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Parses a unified diff string to extract the full 'old' (pre-image) and 'new' (post-image)
        content across all hunks. This includes lines removed (-), added (+), and context ( ).

        Returns:
            (old_content_str, new_content_str) — or (None, None) if parsing fails.
        """
        log_prefix = "_extract_hunk_contents_from_diff"
        # Create a dedicated log for this extraction
        log_id = f"extract_hunk_content_{datetime.datetime.now().strftime('%H%M%S_%f')}"
        extract_log_path = start_patch_log(log_id, base_dir="hunk_extract_logs")

        print(f"DEBUG: Entering {log_prefix}. Input diff string length: {len(diff_string) if diff_string else 0}")
        if extract_log_path:
            log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Input Diff String", diff_string)

        old_hunk_lines = []
        new_hunk_lines = []
        in_hunk = False
        
        # Normalize line endings first for consistent parsing
        diff_string = diff_string.replace('\r\n', '\n').replace('\r', '\n')
        if extract_log_path:
            log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Diff String After Newline Normalization", diff_string)


        for line_num, line in enumerate(diff_string.splitlines()):
            if line.startswith('--- ') or line.startswith('+++ '):
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Skipping Diff Header", line.strip())
                continue  # Skip diff headers
            elif line.startswith('@@'):
                in_hunk = True
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Hunk Header Found", line.strip())
                continue  # Skip hunk header
            elif not in_hunk:
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Skipping Line Outside Hunk", f"Line {line_num+1}: {line.strip()}")
                continue  # Skip lines outside hunks

            # Inside a hunk - process content lines
            if line.startswith('-'):
                old_hunk_lines.append(line[1:])
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Added to Old Hunk Lines", line[1:].strip())
            elif line.startswith('+'):
                new_hunk_lines.append(line[1:])
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Added to New Hunk Lines", line[1:].strip())
            elif line.startswith(' '):
                old_hunk_lines.append(line[1:])
                new_hunk_lines.append(line[1:])
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Added to Both Hunk Lines (Context)", line[1:].strip())
            else:
                # Unknown line format in hunk — log and skip
                print(f"WARNING: {log_prefix}: Unknown line format in hunk at line {line_num+1}: {line.strip()}")
                if extract_log_path:
                    log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Unknown Line Format", f"Line {line_num+1}: {line.strip()}")
                continue

        if not old_hunk_lines and not new_hunk_lines:
            print("WARNING: _extract_hunk_contents_from_diff found no hunk content in diff.")
            if extract_log_path:
                log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Result", "No hunk content found.")
            return None, None

        old_content_str = '\n'.join(old_hunk_lines)
        new_content_str = '\n'.join(new_hunk_lines)

        if extract_log_path:
            log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Extracted Old Content String", old_content_str)
            log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Extracted New Content String", new_content_str)
            log_code_content_url_encoded(extract_log_path, f"{log_prefix}: Result", "Extraction successful.")

        print(f"DEBUG: {log_prefix}: Successfully extracted old content length {len(old_content_str)}, new content length {len(new_content_str)}.")
        return old_content_str, new_content_str

    def has_uncommitted_changes(repo_path: str) -> bool:
        """
        Returns True if there are any staged or unstaged changes in the Git repo.
        """
        result = subprocess.run(
            ['git', 'status', '--porcelain'],
            cwd=repo_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return bool(result.stdout.strip())


    def ensure_git_index_lock_clean(repo_path: str) -> bool:
        """
        Checks for a .git/index.lock file and removes it if no active Git operation is in progress.
        Returns True if it was safe to remove or no lock existed.
        """
        lock_path = os.path.join(repo_path, '.git', 'index.lock')
        if os.path.exists(lock_path):
            print(f"⚠️ Detected stale Git index lock at {lock_path}")
            try:
                # Ensure Git is responsive (not mid-op)
                result = subprocess.run(
                    ['git', 'status'],
                    cwd=repo_path,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=True
                )
                os.remove(lock_path)
                print("✅ Removed stale .git/index.lock successfully.")
                return True
            except subprocess.CalledProcessError:
                print("❌ Cannot remove .git/index.lock: Git process is busy.")
                return False
        return True

    def clean_unidiff_prefix_whitespace(diff_content: str) -> str:
        cleaned_lines = []
        for line in diff_content.splitlines():
            if re.match(r'^\s*([-+ ])', line):
                line = line.lstrip()
            cleaned_lines.append(line)
        return '\n'.join(cleaned_lines) + '\n'




    def try_regenerate_patch_if_misaligned(
        file_path: str,
        original_diff_content: str,
        diff_output_path: str,
        old_code_snippet: Optional[str] = None,
        new_code: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Regenerates a patch diff by applying the original changes in memory to the file's current content,
        then uses Git's staging area to compute a new, well-formed diff.
        Optionally falls back to old_code_snippet/new_code replacement if patch_ng fails.
        Returns (True, path_to_generated_diff_file) on success, or (False, error_message) on failure.
        """
        print(f"DEBUG: Entering try_regenerate_patch_if_misaligned for {os.path.basename(file_path)}")
        print(f"DEBUG: Original diff content length for regeneration: {len(original_diff_content) if original_diff_content else 'N/A'}")
        
        # Create a specific log for this regeneration attempt
        patch_applied_log_path = start_patch_log(f"regen_{os.path.basename(file_path)}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')}")
        print(f"DEBUG: Regeneration log started at: {patch_applied_log_path}")

        original_file_backup_content = None # Initialize for finally block cleanup
        rel_path = None # Initialize rel_path for finally block scope
        temp_formatted_file = None # Declare here for finally block cleanup, before the inner try-finally
        temp_original_file_for_diff = None # Declare here for finally block cleanup

        try:
            # ✅ Step 0: Smart shortcut — if diff already matches the file, no regeneration needed
            try:
                if os.path.exists(diff_output_path) and os.path.getsize(diff_output_path) > 0:
                    # When checking a *generated* diff against the file, skip indent normalization
                    misaligned, _ = is_patch_hunk_misaligned(diff_output_path, file_path, skip_indent_normalization=True)
                    if not misaligned:
                        print(f"✅ Diff already matches file. No regeneration needed for {os.path.basename(file_path)}")
                        log_code_content_url_encoded(patch_applied_log_path, "Early Exit - Diff Already Matches", "No regeneration needed.")
                        return True, diff_output_path
            except Exception as e:
                print(f"⚠️ Skipping initial alignment check due to error: {e}. Proceeding with regeneration attempt.")
                log_code_content_url_encoded(patch_applied_log_path, "Warning: Skipping Initial Alignment Check", str(e))


            # Step 1: Read current file content (lines of the file before applying the original patch)
            # And canonicalize it before using as base for in-memory patch.
            with open(file_path, "r", encoding="utf-8", errors='replace') as f:
                raw_current_file_content = f.read()
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Target File Content (Raw, Before In-Memory Patch for Regeneration)",
                raw_current_file_content,
                file_path
            )

            # Canonicalize current file content for consistent patching base
            cleaned_current_file_content = normalize_indentation_whitespace(raw_current_file_content)
            cleaned_current_file_content = clean_trailing_whitespace(cleaned_current_file_content)
            current_file_lines = cleaned_current_file_content.splitlines(keepends=True) # Keepends for patch_ng context
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Target File Content (Canonicalized for In-Memory Patch Base)",
                cleaned_current_file_content,
                file_path
            )

            print(f"DEBUG: Read current file content ({len(current_file_lines)} lines) for diff base and canonicalized it.")

            desired_file_content_str = None
            patch_ng_success = False

            # Attempt to apply original_diff_content using patch_ng first
            if original_diff_content and original_diff_content.strip():
                print(f"DEBUG: Attempting in-memory patch application using patch_ng with original_diff_content.")
                log_code_content_url_encoded(patch_applied_log_path, "In-Memory Patch Attempt", "Using patch_ng.")

                # Ensure diff content is decoded to string if it's bytes
                if isinstance(original_diff_content, bytes):
                    try:
                        original_diff_content = original_diff_content.decode("utf-8", errors="replace")
                    except Exception as decode_err:
                        print(f"ERROR: Failed to decode original_diff_content for patch_ng: {decode_err}")
                        log_code_content_url_encoded(patch_applied_log_path, "Original Diff Decode Error (patch_ng attempt)", str(decode_err))
                        # Fall through to snippet-based fallback if decoding fails
                
                # Log the original diff content (input to this regeneration attempt)
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    f"Original Diff Content (Input to Regeneration Attempt)",
                    original_diff_content,
                    "N/A (from JSON)"
                )

                # Apply normalization pipeline to the original diff content before parsing with patch_ng
                print("DEBUG: Starting patch content cleaning pipeline for patch_ng parsing...")
                cleaned_original_diff_content = normalize_indentation_whitespace(original_diff_content)
                cleaned_original_diff_content = normalize_diff_prefixes(cleaned_original_diff_content)
                cleaned_original_diff_content = clean_trailing_whitespace(cleaned_original_diff_content)
                cleaned_original_diff_content = correct_hunk_headers(cleaned_original_diff_content)
                print(f"DEBUG: Cleaned original diff content length for patch_ng parse: {len(cleaned_original_diff_content)}")
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    "Original Diff Content (Cleaned for patch_ng Parsing)",
                    f"Length: {len(cleaned_original_diff_content)}\nContent:\n{cleaned_original_diff_content}"
                )

                try:
                    original_patch_ng_set = patch_ng.PatchSet(io.BytesIO(cleaned_original_diff_content.encode('utf-8')))
                    if original_patch_ng_set.errors > 0:
                        print(f"❌ ERROR: patch_ng.PatchSet reported {original_patch_ng_set.errors} errors during parsing. Trying fallback.")
                        log_code_content_url_encoded(patch_applied_log_path, "patch_ng Parse Error", f"Errors: {original_patch_ng_set.errors}")
                        # Don't set desired_file_content_str, proceed to fallback
                    elif not original_patch_ng_set.items:
                        print("DEBUG: patch_ng.PatchSet parsed no patch items. Trying fallback.")
                        log_code_content_url_encoded(patch_applied_log_path, "patch_ng Parse Result", "No patch items parsed.")
                        # Don't set desired_file_content_str, proceed to fallback
                    else:
                        print(f"DEBUG: patch_ng.PatchSet parsed: {len(original_patch_ng_set.items)} files/patches.")
                        patch_item_to_apply = original_patch_ng_set.items[0] # Assuming single file patch
                        patched_lines_generator = original_patch_ng_set.patch_stream(
                            io.BytesIO("".join(current_file_lines).encode('utf-8')), # Use cleaned_current_file_content for patch_ng input
                            patch_item_to_apply.hunks
                        )
                        patched_content_bytes = b"".join(patched_lines_generator)
                        desired_file_content_str = patched_content_bytes.decode('utf-8', errors='replace')
                        desired_file_content_str = "\n".join(desired_file_content_str.splitlines()) # Normalize newlines (LF)
                        print(f"DEBUG: Successfully applied original patch in memory using patch_ng.patch_stream.")
                        log_code_content_url_encoded(patch_applied_log_path, "In-Memory Patch Application (patch_ng)", "Success.")
                        patch_ng_success = True
                except Exception as pe:
                    print(f"ERROR: Failed to apply original patch in memory (patch_ng error): {pe}. Trying fallback.")
                    traceback.print_exc(file=sys.stderr)
                    log_code_content_url_encoded(patch_applied_log_path, "In-Memory Patch Application Error (patch_ng)", str(pe) + "\n" + traceback.format_exc())
                    # Fall through to snippet-based fallback if patch_ng application fails

            # Fallback to old_code_snippet / new_code replacement if patch_ng failed or was not attempted
            if not patch_ng_success and old_code_snippet is not None and new_code is not None:
                print(f"DEBUG: Patch_ng application failed or skipped. Attempting old_code_snippet/new_code replacement fallback.")
                log_code_content_url_encoded(patch_applied_log_path, "Fallback Method", "Attempting old_code_snippet/new_code string replacement.")
                
                # Canonicalize the old_code_snippet and new_code for robust matching/replacement
                # These might come from the LLM with inconsistent formatting
                cleaned_old_code_snippet = normalize_indentation_whitespace(old_code_snippet)
                cleaned_old_code_snippet = clean_trailing_whitespace(cleaned_old_code_snippet)
                cleaned_old_code_snippet = cleaned_old_code_snippet.replace('\r\n', '\n').replace('\r', '\n')

                cleaned_new_code = normalize_indentation_whitespace(new_code)
                cleaned_new_code = clean_trailing_whitespace(cleaned_new_code)
                cleaned_new_code = cleaned_new_code.replace('\r\n', '\n').replace('\r', '\n')

                # Log the canonicalized snippets for debugging
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    f"Fallback: Canonicalized Old Code Snippet",
                    cleaned_old_code_snippet,
                    "N/A (from JSON)"
                )
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    f"Fallback: Canonicalized New Code",
                    cleaned_new_code,
                    "N/A (from JSON)"
                )

                if cleaned_old_code_snippet in cleaned_current_file_content:
                    print(f"DEBUG: Found old_code_snippet in cleaned current file content. Performing replacement.")
                    desired_file_content_str = cleaned_current_file_content.replace(cleaned_old_code_snippet, cleaned_new_code, 1)
                    log_code_content_url_encoded(patch_applied_log_path, "Snippet Replacement Result", "Successful string replacement using old_code_snippet.")
                else:
                    # If exact old_code_snippet not found, a fuzzy match could be attempted here.
                    print(f"WARNING: Exact old_code_snippet NOT FOUND in file for replacement. Attempting fuzzy match or treating as full replacement.")
                    log_code_content_url_encoded(patch_applied_log_path, "Snippet Replacement Result", "Exact old_code_snippet not found. Attempting fuzzy match or full replacement as a last resort.")
                    
                    # Fuzzy matching with difflib for small discrepancies
                    matcher = difflib.SequenceMatcher(None, cleaned_current_file_content, cleaned_old_code_snippet)
                    match = matcher.find_longest_match(0, len(cleaned_current_file_content), 0, len(cleaned_old_code_snippet))

                    if match.size > 0.8 * len(cleaned_old_code_snippet) and len(cleaned_old_code_snippet) > 10: # Only fuzzy match for non-trivial snippets
                        start_idx = match.a
                        end_idx = match.a + match.size
                        
                        desired_file_content_str = (
                            cleaned_current_file_content[:start_idx] + 
                            cleaned_new_code + 
                            cleaned_current_file_content[end_idx:]
                        )
                        print(f"DEBUG: Performed fuzzy replacement using difflib. Match size: {match.size}")
                        log_code_content_url_encoded(patch_applied_log_path, "Snippet Replacement Result", f"Successful fuzzy string replacement using old_code_snippet. Match size: {match.size}")
                    else:
                        print(f"ERROR: Neither exact nor fuzzy old_code_snippet match found. Cannot reliably apply snippet replacement. Considering this a failure to derive desired content.")
                        log_code_content_url_encoded(patch_applied_log_path, "Snippet Replacement Result", "Failed: No reliable old_code_snippet match found.")
                        desired_file_content_str = None # Ensure it's None to trigger final error

            if desired_file_content_str is None:
                print(f"ERROR: Failed to derive desired file content using both patch_ng and old_code_snippet/new_code fallback.")
                log_code_content_url_encoded(patch_applied_log_path, "Desired Content Derivation", "Failed to derive desired file content using any method.")
                return False, f"Failed to derive desired file content for regeneration."

            print(f"DEBUG: Desired content length after in-memory derivation: {len(desired_file_content_str)}")
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"In-Memory Patched Content (derived: BEFORE Prettier)",
                desired_file_content_str,
                file_path
            )

            # NEW Step 3.5: Apply language-specific formatting to the in-memory patched content
            file_extension = os.path.splitext(file_path)[1].lower()
            formatted_content_str = desired_file_content_str
            # temp_formatted_file is declared outside the try-finally for this block's cleanup

            try: # Outer try-finally for temp_formatted_file cleanup (moved to the top of the function for consistency)
                if file_extension in [".js", ".jsx", ".ts", ".tsx", ".json", ".css", ".html", ".htm", ".scss", ".less", ".graphql", ".md", ".yml", ".yaml"]:
                    # Prettier handles many web-related languages, JSON, Markdown, YAML
                    print(f"DEBUG: Running Prettier on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running Prettier for {file_extension}.")
                    
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                        tmp_f.write(desired_file_content_str)
                        temp_formatted_file = tmp_f.name

                    is_windows = sys.platform.startswith('win')
                    npx_cmd = 'npx.cmd' if is_windows else 'npx'
                    
                    npx_executable = shutil.which(npx_cmd)
                    if not npx_executable:
                        try:
                            npm_bin_result = subprocess.run(['npm', 'bin'], cwd=FRONTEND_FOLDER, capture_output=True, text=True, check=True, shell=is_windows)
                            npm_bin_dir = npm_bin_result.stdout.strip()
                            npx_executable = os.path.join(npm_bin_dir, npx_cmd) if os.path.exists(os.path.join(npm_bin_dir, npx_cmd)) else None
                        except Exception as e_npm_bin:
                            print(f"WARNING: npm bin lookup failed: {e_npm_bin}. Cannot find npx.")
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Prettier)", f"WARN: npm bin lookup failed: {e_npm_bin}. Cannot find npx.")

                    if not npx_executable:
                        # If npx is not found, we cannot format reliably for JS/TS. This should be a failure to regenerate properly.
                        error_details = "'npx' command for Prettier not found. Please ensure Node.js and Prettier are installed."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Prettier Not Found", error_details)
                        return False, error_details # Explicit return on critical tool absence
                    else:
                        prettier_command = [npx_executable, 'prettier', '--write', temp_formatted_file, '--end-of-line', 'lf']
                        prettier_command.extend(['--tab-width', '4', '--use-tabs', 'false', '--semi', 'true', '--single-quote', 'false'])  

                        prettier_result = subprocess.run(
                            ' '.join(f'"{arg}"' for arg in prettier_command) if is_windows else prettier_command,
                            cwd=FRONTEND_FOLDER,
                            check=False, # We'll check returncode manually
                            capture_output=True,
                            text=True,
                            shell=is_windows
                        )
                        
                        if prettier_result.returncode == 0:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: Prettier formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After Prettier/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Prettier)", "Success.")
                        else:
                            error_details = prettier_result.stderr.strip() if prettier_result.stderr else prettier_result.stdout.strip()
                            # CRITICAL: If Prettier fails, the content is syntactically invalid.
                            # We must NOT proceed with generating a diff from invalid content.
                            print(f"🔴 CRITICAL: Prettier failed to format {file_extension} (Exit Code: {prettier_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Prettier Formatting Failure", f"Failed (Exit Code {prettier_result.returncode}): {error_details}")
                            
                            # Save artifact of the broken content before exiting
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            
                            # Immediately exit this function, indicating failure to regenerate due to syntax
                            return False, f"Prettier reported syntax error after in-memory patch: {error_details}"

                elif file_extension == ".py":
                    print(f"DEBUG: Running Black on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running Black for {file_extension}.")
                    try:
                        with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                            tmp_f.write(desired_file_content_str)
                            temp_formatted_file = tmp_f.name

                        black_command = [sys.executable, '-m', 'black', '--line-length', '120', temp_formatted_file] # Adjust line-length as needed
                        black_result = subprocess.run(
                            black_command,
                            check=False, # We'll check returncode manually
                            capture_output=True,
                            text=True,
                            cwd=PROJECT_ROOT # Or a more specific directory if Black needs it
                        )
                        # Black returns 0 for success, 1 for errors, 123 for "no changes"
                        if black_result.returncode == 0 or black_result.returncode == 123:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: Black formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After Black/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Black)", "Success.")
                        else:
                            error_details = black_result.stderr.strip() if black_result.stderr else black_result.stdout.strip()
                            print(f"🔴 CRITICAL: Black failed to format {file_extension} (Exit Code: {black_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Black Formatting Failure", f"Failed (Exit Code {black_result.returncode}): {error_details}")
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, f"Black reported syntax error after in-memory patch: {error_details}"

                    except FileNotFoundError:
                        error_details = "Black command (python -m black) not found. Install with 'pip install black'."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Black Not Found", error_details)
                        return False, error_details
                    except Exception as e:
                        error_details = f"Error running Black for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Black Execution Error", error_details)
                        save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                        return False, error_details

                elif file_extension == ".java":
                    print(f"DEBUG: Running Google Java Format on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running Google Java Format for {file_extension}.")
                    java_formatter_jar_path = os.path.join(PROJECT_ROOT, "tools", "google-java-format-1.15.0-all-deps.jar") # Adjust version/path
                    
                    if not os.path.exists(java_formatter_jar_path):
                        error_details = f"Google Java Format JAR not found at {java_formatter_jar_path}. Skipping auto-formatting for Java."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Java Formatter Not Found", error_details)
                        return False, error_details
                    else:
                        with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                            tmp_f.write(desired_file_content_str)
                            temp_formatted_file = tmp_f.name

                        try:
                            java_command = ["java", "-jar", java_formatter_jar_path, "--replace", temp_formatted_file]
                            java_result = subprocess.run(
                                java_command,
                                check=False,
                                capture_output=True,
                                text=True,
                                cwd=PROJECT_ROOT
                            )
                            if java_result.returncode == 0:
                                with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                    formatted_content_str = f_read.read()
                                print(f"DEBUG: Google Java Format formatted content length: {len(formatted_content_str)}")
                                log_code_content_url_encoded(
                                    patch_applied_log_path,
                                    f"In-Memory Patched Content (After Google Java Format/Formatting)",
                                    formatted_content_str,
                                    file_path
                                )
                                log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Java)", "Success.")
                            else:
                                error_details = java_result.stderr.strip() if java_result.stderr else java_result.stdout.strip()
                                print(f"🔴 CRITICAL: Google Java Format failed to format {file_extension} (Exit Code: {java_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                                print(f"STDERR: {error_details}")
                                log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Google Java Format Failure", f"Failed (Exit Code {java_result.returncode}): {error_details}")
                                save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                                return False, f"Google Java Format reported syntax error after in-memory patch: {error_details}"
                        except FileNotFoundError:
                            error_details = f"Java command (java) not found. Skipping auto-formatting for {file_extension}."
                            print(f"🔴 CRITICAL: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Java Not Found", error_details)
                            return False, error_details
                        except Exception as e:
                            error_details = f"Error running Google Java Format for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                            print(f"🔴 CRITICAL: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Google Java Format Execution Error", error_details)
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, error_details

                elif file_extension == ".cs": # C#
                    print(f"DEBUG: Running dotnet format on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running dotnet format for {file_extension}.")
                    
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                        tmp_f.write(desired_file_content_str)
                        temp_formatted_file = tmp_f.name

                    try:
                        dotnet_command = ["dotnet", "format", "--include", temp_formatted_file, "--verbosity", "quiet"]
                        dotnet_result = subprocess.run(
                            dotnet_command,
                            check=False,
                            capture_output=True,
                            text=True,
                            cwd=PROJECT_ROOT
                        )
                        if dotnet_result.returncode == 0:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: dotnet format formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After dotnet format/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (C#)", "Success.")
                        else:
                            error_details = dotnet_result.stderr.strip() if dotnet_result.stderr else dotnet_result.stdout.strip()
                            print(f"🔴 CRITICAL: dotnet format failed to format {file_extension} (Exit Code: {dotnet_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL dotnet format Failure", f"Failed (Exit Code {dotnet_result.returncode}): {error_details}")
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, f"dotnet format reported syntax error after in-memory patch: {error_details}"
                    except FileNotFoundError:
                        error_details = f"'dotnet' command not found. Skipping auto-formatting for {file_extension}. Ensure .NET SDK is installed."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL dotnet not found", error_details)
                        return False, error_details
                    except Exception as e:
                        error_details = f"Error running dotnet format for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL dotnet format Execution Error", error_details)
                        save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                        return False, error_details

                elif file_extension in [".c", ".cpp", ".h", ".hpp", ".cxx"]: # C, C++
                    print(f"DEBUG: Running clang-format on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running clang-format for {file_extension}.")
                    
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                        tmp_f.write(desired_file_content_str)
                        temp_formatted_file = tmp_f.name

                    try:
                        clang_format_command = ["clang-format", "-style=file", "-i", temp_formatted_file] # -i writes back to file
                        clang_result = subprocess.run(
                            clang_format_command,
                            check=False,
                            capture_output=True,
                            text=True,
                            cwd=PROJECT_ROOT
                        )
                        if clang_result.returncode == 0:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: clang-format formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After clang-format/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (C/C++)", "Success.")
                        else:
                            error_details = clang_result.stderr.strip() if clang_result.stderr else clang_result.stdout.strip()
                            print(f"🔴 CRITICAL: clang-format failed to format {file_extension} (Exit Code: {clang_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL clang-format Failure", f"Failed (Exit Code {clang_result.returncode}): {error_details}")
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, f"clang-format reported syntax error after in-memory patch: {error_details}"
                    except FileNotFoundError:
                        error_details = f"'clang-format' command not found. Skipping auto-formatting for {file_extension}. Install LLVM/Clang."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL clang-format Not Found", error_details)
                        return False, error_details
                    except Exception as e:
                        error_details = f"Error running clang-format for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL clang-format Execution Error", error_details)
                        save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                        return False, error_details

                elif file_extension == ".php":
                    print(f"DEBUG: Running PHP-CS-Fixer on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running PHP-CS-Fixer for {file_extension}.")
                    
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                        tmp_f.write(desired_file_content_str)
                        temp_formatted_file = tmp_f.name

                    try:
                        php_cs_fixer_command_fix = ["php-cs-fixer", "fix", temp_formatted_file, "--rules=@PSR12", "--using-cache=no"]

                        php_result = subprocess.run(
                            php_cs_fixer_command_fix,
                            check=False,
                            capture_output=True,
                            text=True,
                            cwd=PROJECT_ROOT
                        )
                        if php_result.returncode == 0:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: PHP-CS-Fixer formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After PHP-CS-Fixer/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (PHP)", "Success.")
                        else:
                            error_details = php_result.stderr.strip() if php_result.stderr else php_result.stdout.strip()
                            print(f"🔴 CRITICAL: PHP-CS-Fixer failed to format {file_extension} (Exit Code: {php_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL PHP-CS-Fixer Failure", f"Failed (Exit Code {php_result.returncode}): {error_details}")
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, f"PHP-CS-Fixer reported syntax error after in-memory patch: {error_details}"
                    except FileNotFoundError:
                        error_details = f"'php-cs-fixer' command not found. Skipping auto-formatting for {file_extension}. Install PHP-CS-Fixer."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL PHP-CS-Fixer Not Found", error_details)
                        return False, error_details
                    except Exception as e:
                        error_details = f"Error running PHP-CS-Fixer for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL PHP-CS-Fixer Execution Error", error_details)
                        save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                        return False, error_details
                
                elif file_extension == ".sh": # Bash/Shell
                    print(f"DEBUG: Running shfmt on in-memory patched {file_extension} content...")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting", f"Running shfmt for {file_extension}.")
                    
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=file_extension) as tmp_f:
                        tmp_f.write(desired_file_content_str)
                        temp_formatted_file = tmp_f.name

                    try:
                        shfmt_command = ["shfmt", "-w", temp_formatted_file] # -w writes back to file
                        shfmt_result = subprocess.run(
                            shfmt_command,
                            check=False,
                            capture_output=True,
                            text=True,
                            cwd=PROJECT_ROOT
                        )
                        if shfmt_result.returncode == 0:
                            with open(temp_formatted_file, 'r', encoding='utf-8') as f_read:
                                formatted_content_str = f_read.read()
                            print(f"DEBUG: shfmt formatted content length: {len(formatted_content_str)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"In-Memory Patched Content (After shfmt/Formatting)",
                                formatted_content_str,
                                file_path
                            )
                            log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Bash/Shell)", "Success.")
                        else:
                            error_details = shfmt_result.stderr.strip() if shfmt_result.stderr else shfmt_result.stdout.strip()
                            print(f"🔴 CRITICAL: shfmt failed to format {file_extension} (Exit Code: {shfmt_result.returncode}). This indicates SYNTAX ERROR in patched content.")
                            print(f"STDERR: {error_details}")
                            log_code_content_url_encoded(patch_applied_log_path, "CRITICAL shfmt Failure", f"Failed (Exit Code {shfmt_result.returncode}): {error_details}")
                            save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                            return False, f"shfmt reported syntax error after in-memory patch: {error_details}"
                    except FileNotFoundError:
                        error_details = f"'shfmt' command not found. Skipping auto-formatting for {file_extension}. Install shfmt."
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL shfmt Not Found", error_details)
                        return False, error_details
                    except Exception as e:
                        error_details = f"Error running shfmt for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                        print(f"🔴 CRITICAL: {error_details}")
                        log_code_content_url_encoded(patch_applied_log_path, "CRITICAL shfmt Execution Error", error_details)
                        save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                        return False, error_details
                
                elif file_extension == ".sql":
                    print(f"DEBUG: Skipping specific formatter for SQL file. Relying on generic canonicalization.")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (SQL)", "Skipped: No specific formatter configured (relying on generic).")

                else:
                    print(f"DEBUG: No specific auto-formatter configured for {file_extension} files. Proceeding with originally derived content.")
                    log_code_content_url_encoded(patch_applied_log_path, "Auto-Formatting (Other)", f"Skipped: No formatter for {file_extension}.")
            
            except Exception as e: # This general exception handles issues like subprocess execution errors that were not caught by specific handlers
                error_details = f"Unexpected error during auto-formatting for {file_extension}: {e}. Trace: {traceback.format_exc()}"
                print(f"🔴 CRITICAL: {error_details}")
                log_code_content_url_encoded(patch_applied_log_path, "CRITICAL Auto-Formatting General Error", error_details)
                save_malformed_artifact(file_path, desired_file_content_str, error_details, file_extension)
                return False, error_details
                
            # Step 4: Back up original file content before temporary modification
            try:
                with open(file_path, "r", encoding="utf-8", errors='replace') as f:
                    original_file_backup_content = f.read()
                print("DEBUG: Original file content backed up in memory.")
                log_code_content_url_encoded(patch_applied_log_path, "Original File Backup", "Content backed up in memory.")
            except Exception as e:
                log_code_content_url_encoded(patch_applied_log_path, "Original File Backup Error", str(e))
                return False, f"Failed to backup original file content before regeneration attempt: {e}"

            # Step 5: Overwrite the actual file with the in-memory *formatted* patched content
            if has_uncommitted_changes(PROJECT_ROOT):
                print("⚠️ WARNING: Git repo has uncommitted changes. Regenerated patch might include unrelated edits.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Status Warning", "Uncommitted changes detected.")

            if not ensure_git_index_lock_clean(PROJECT_ROOT):
                log_code_content_url_encoded(patch_applied_log_path, "Git Lock Error", "Git is busy or index.lock is active. Cannot safely stage file for regeneration.")
                return False, "Git is busy or index.lock is active. Cannot safely stage file for regeneration."

            try:
                with open(file_path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(formatted_content_str) # Use the formatted content
                print("DEBUG: File overwritten with in-memory patched and formatted content for Git staging.")
            except Exception as e:
                log_code_content_url_encoded(patch_applied_log_path, "File Overwrite Error", str(e))
                return False, f"Failed to write in-memory patched content to file: {e}"

            # Step 6: Stage the modified file for Git to compute a diff
            try:
                rel_path = os.path.relpath(file_path, PROJECT_ROOT).replace("\\", "/")
                print(f"DEBUG: Computed rel_path: {rel_path}")
                log_code_content_url_encoded(patch_applied_log_path, "Relative Path Computation", f"Rel path: {rel_path}")
            except Exception as e_rel_path:
                print(f"WARNING: Failed to compute relative path for '{file_path}' from '{PROJECT_ROOT}': {e_rel_path}. Using absolute path for Git add/diff.")
                log_code_content_url_encoded(patch_applied_log_path, "Relative Path Error", str(e_rel_path))
                rel_path = file_path # Fallback to absolute if relpath fails

            try:
                git_add_result = subprocess.run(["git", "add", rel_path], cwd=PROJECT_ROOT, check=False, capture_output=True, text=True)
                if git_add_result.returncode == 0:
                    print(f"DEBUG: Staged file for git diff: {rel_path}")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Add Status", f"Staged: {rel_path}")
                else:
                    print(f"WARNING: Git add failed for {rel_path} (Exit Code: {git_add_result.returncode}). STDOUT: {git_add_result.stdout.strip()}, STDERR: {git_add_result.stderr.strip()}. Attempting fallback diff method.")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Add Warning", f"Failed: {git_add_result.stderr.strip()}")
            except FileNotFoundError:
                print("WARNING: Git command not found during staging. Falling back to --no-index for diff generation.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Command Not Found", "Skipping Git add for staging.")
                # Continue without returning. Fallback diff generation (Step 7) will be attempted.
            except Exception as e:
                # Catch general exceptions during git add and log them, but don't fail immediately,
                # as git diff --no-index might still work.
                print(f"WARNING: Unexpected error during git add for {rel_path}: {e}. Attempting fallback diff method.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Add Unexpected Error", str(e) + "\n" + traceback.format_exc())
                # Continue without returning.

            # Step 7: Generate diff using git (prioritize --cached, fallback to --no-index)
            generated_diff_success = False

            # Try `git diff --cached` first
            try:
                os.makedirs(os.path.dirname(diff_output_path), exist_ok=True)
                
                with open(diff_output_path, "w", encoding="utf-8", newline="\n") as f_out:
                    git_cached_result = subprocess.run(
                        ["git", "diff", "--cached", 
                        "--unified=5", 
                        "--binary", 
                        "--text", 
                        "--minimal", 
                        "--ignore-all-space", # Crucial for handling reported whitespace mismatches
                        rel_path],
                        cwd=PROJECT_ROOT,
                        stdout=f_out,
                        stderr=subprocess.PIPE,
                        text=True,
                        check=True, # Change to check=True to immediately raise on non-zero exit
                        timeout=60 # Added timeout
                    )
                print(f"DEBUG: git diff --cached returned code {git_cached_result.returncode}")
                log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached Result", f"Return Code: {git_cached_result.returncode}")
                log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached STDOUT", git_cached_result.stdout) # Capture all stdout
                log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached STDERR", git_cached_result.stderr) # Capture all stderr


                if os.path.exists(diff_output_path) and os.path.getsize(diff_output_path) > 0:
                    with open(diff_output_path, "r", encoding="utf-8") as f_read:
                        temp_read_diff_content = f_read.read()

                    if temp_read_diff_content.strip() and ('+' in temp_read_diff_content or '-' in temp_read_diff_content):
                        generated_diff_success = True
                        print(f"DEBUG: Successfully generated diff using git diff --cached. Content length: {len(temp_read_diff_content)}")
                        log_code_content_url_encoded(
                            patch_applied_log_path,
                            f"Generated Diff Content (From Git Diff --cached)",
                            temp_read_diff_content,
                            diff_output_path
                        )
                    else:
                        print(f"WARNING: git diff --cached produced empty or non-substantive diff for {rel_path}. Falling back to --no-index.")
                        log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached Warning", "Empty or non-substantive diff.")
                else:
                    print(f"WARNING: git diff --cached resulted in no output file or empty file. Falling back to --no-index.")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached Warning", "No output file or empty file.")
            except subprocess.CalledProcessError as e:
                # This will catch if check=True caused an error (e.g., Git couldn't produce a diff)
                print(f"ERROR: Git diff --cached command failed for {rel_path} (Exit Code: {e.returncode}). STDOUT: {e.stdout}, STDERR: {e.stderr}. Falling back to --no-index method.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached FAILED (CalledProcessError)", f"Exit Code: {e.returncode}\nSTDOUT: {e.stdout}\nSTDERR: {e.stderr}")
            except FileNotFoundError:
                print(f"WARNING: Git command not found for --cached diff. Falling back to --no-index method.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Command Not Found (cached)", "Skipping Git diff --cached.")
            except Exception as e:
                print(f"WARNING: Unexpected error during git diff --cached for {rel_path}: {e}. Falling back to --no-index method.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Diff --cached Unexpected Error", str(e) + "\n" + traceback.format_exc())

            # Fallback to `git diff --no-index` if --cached failed or produced empty output
            if not generated_diff_success:
                print(f"DEBUG: Attempting fallback with git diff --no-index for {file_path}.")
                log_code_content_url_encoded(patch_applied_log_path, "Fallback Diff Generation", "Using git diff --no-index.")
                try:
                    # Use the canonicalized original content as the 'old' file for --no-index diff
                    with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=".original_diff_base.tmp") as tmp_orig:
                        tmp_orig.write(cleaned_current_file_content) # Use the canonicalized original content
                        temp_original_file_for_diff = tmp_orig.name
                    
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Temporary Original File Content for Git Diff --no-index (cleaned_current_file_content)",
                        cleaned_current_file_content,
                        temp_original_file_for_diff
                    )

                    # REVISED git diff --no-index command (removed --verbose)
                    git_no_index_command = [
                        "git", "diff", "--no-index",
                        "--unified=5",
                        "--text", # Treat files as text
                        "--ignore-all-space", # Crucial for handling whitespace differences
                        str(temp_original_file_for_diff), # The 'old' content (original file content)
                        str(file_path)] # The 'new' content (formatted_content_str, currently on disk)
                    print(f"DEBUG: Executing git diff --no-index command: {' '.join(git_no_index_command)}")

                    with open(diff_output_path, "w", encoding="utf-8", newline="\n") as f_out:
                        git_no_index_result = subprocess.run(
                            git_no_index_command,
                            cwd=PROJECT_ROOT,
                            stdout=f_out,
                            stderr=subprocess.PIPE,
                            text=True,
                            check=True, # Keep check=True
                            timeout=60
                        )
                    print(f"DEBUG: git diff --no-index returned code {git_no_index_result.returncode}")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index Result", f"Return Code: {git_no_index_result.returncode}")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index STDOUT", git_no_index_result.stdout)
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index STDERR", git_no_index_result.stderr)


                    if os.path.exists(diff_output_path) and os.path.getsize(diff_output_path) > 0:
                        with open(diff_output_path, "r", encoding="utf-8") as f_read:
                            temp_read_diff_content = f_read.read()
                        if temp_read_diff_content.strip() and ('+' in temp_read_diff_content or '-' in temp_read_diff_content):
                            generated_diff_success = True
                            print(f"DEBUG: Successfully generated diff using git diff --no-index. Content length: {len(temp_read_diff_content)}")
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"Generated Diff Content (From Git Diff --no-index)",
                                temp_read_diff_content,
                                diff_output_path
                            )
                        else:
                            print(f"WARNING: git diff --no-index produced empty or non-substantive output for {file_path}. No valid diff regenerated.")
                            log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index Warning", "Empty or non-substantive diff.")
                    else:
                        print(f"WARNING: git diff --no-index resulted in no output file or empty file. No valid diff regenerated.")
                        log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index Warning", "No output file or empty file.")

                except subprocess.CalledProcessError as e:
                    print(f"ERROR: Fallback diff (git diff --no-index) failed for {file_path} (Exit Code: {e.returncode}). STDOUT: {e.stdout}, STDERR: {e.stderr}.")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index FAILED (CalledProcessError)", f"Exit Code: {e.returncode}\nSTDOUT: {e.stdout}\nSTDERR: {e.stderr}")
                    generated_diff_success = False
                except FileNotFoundError:
                    print(f"WARNING: Git command not found for --no-index diff. Skipping this fallback.")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Command Not Found (no-index)", "Skipping Git diff --no-index.")
                    generated_diff_success = False
                except Exception as e:
                    print(f"ERROR: Fallback diff (git diff --no-index) failed for {file_path}: {e}.")
                    log_code_content_url_encoded(patch_applied_log_path, "Git Diff --no-index Unexpected Error", str(e) + "\n" + traceback.format_exc())
                    generated_diff_success = False

            # Step 8: Validate regenerated diff content
            if not generated_diff_success:
                log_code_content_url_encoded(patch_applied_log_path, "Regeneration Outcome", "Failed to regenerate a valid diff.")
                return False, "Failed to regenerate a valid diff: no substantial changes detected or Git command error."

            # Step 9: Sanitize the generated diff file on disk
            if not sanitize_patch_file(diff_output_path):
                log_code_content_url_encoded(patch_applied_log_path, "Regenerated Diff Sanitation", "Failed.")
                return False, "Sanitization of regenerated patch file failed."

            print(f"✅ Regenerated patch successfully saved to: {diff_output_path}")
            log_code_content_url_encoded(patch_applied_log_path, "Regeneration Outcome", f"Success. Saved to: {diff_output_path}")
            return True, diff_output_path

        except Exception as e_main:
            print(f"ERROR: Unexpected error in try_regenerate_patch_if_misaligned: {e_main}")
            traceback.print_exc(file=sys.stderr)
            log_code_content_url_encoded(patch_applied_log_path, "Critical Error in try_regenerate_patch_if_misaligned", str(e_main) + "\n" + traceback.format_exc())
            return False, f"Unexpected error during patch regeneration: {e_main}"

        finally:
            # Step 10: Restore original file content
            if original_file_backup_content is not None:
                try:
                    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
                        f.write(original_file_backup_content)
                    print("DEBUG: Original file content restored in try_regenerate_patch_if_misaligned's finally block.")
                    log_code_content_url_encoded(patch_applied_log_path, "File Restore Status", "Original content restored.")
                except Exception as e:
                    print(f"CRITICAL WARNING: Failed to restore original file content for {file_path} in finally block: {e}")
                    log_code_content_url_encoded(patch_applied_log_path, "File Restore Status", f"CRITICAL ERROR: Failed to restore: {e}")

            # Step 11: Unstage the file
            try:
                if 'rel_path' in locals() and rel_path is not None:
                    unstaged_result = subprocess.run(["git", "reset", "--", rel_path], cwd=PROJECT_ROOT, check=False, capture_output=True, text=True)
                    if unstaged_result.returncode == 0:
                        print(f"DEBUG: Successfully unstaged {rel_path}.")
                        log_code_content_url_encoded(patch_applied_log_path, "Git Unstage Status", f"Successfully unstaged {rel_path}.")
                    elif not ("no changes added to commit" in unstaged_result.stdout.lower() or "fatal: pathspec" in unstaged_result.stderr.lower() or "did not match any file(s) known to git" in unstaged_result.stderr.lower()):
                        print(f"WARNING: Failed to unstage {rel_path}: {unstaged_result.stderr.strip()}")
                        log_code_content_url_encoded(patch_applied_log_path, "Git Unstage Status", f"WARNING: Failed to unstage {rel_path}: {unstaged_result.stderr.strip()}")
            except FileNotFoundError:
                print("WARNING: Git command not found during unstage cleanup.")
                log_code_content_url_encoded(patch_applied_log_path, "Git Command Not Found", "Skipping Git add for staging.")
            except Exception as e:
                print(f"WARNING: Unexpected error during unstage cleanup: {e}")
                log_code_content_url_encoded(patch_applied_log_path, "Git Unstage Cleanup Error", str(e))

            # Step 12: Temp file cleanup
            if temp_formatted_file and os.path.exists(temp_formatted_file):
                try:
                    os.remove(temp_formatted_file)
                    print(f"DEBUG: Removed temporary formatted file: {temp_formatted_file}")
                    log_code_content_url_encoded(patch_applied_log_path, "Temp File Cleanup", f"Removed temporary formatted file: {temp_formatted_file}")
                except Exception as e_cleanup:
                    print(f"WARNING: Error during temporary formatted file cleanup: {e_cleanup}")
                    log_code_content_url_encoded(patch_applied_log_path, "Temp File Cleanup Warning", f"Error during temp formatted file cleanup: {e_cleanup}")
            if temp_original_file_for_diff and os.path.exists(temp_original_file_for_diff):
                try:
                    os.remove(temp_original_file_for_diff)
                    print(f"DEBUG: Removed temporary original file for diff: {temp_original_file_for_diff}")
                    log_code_content_url_encoded(patch_applied_log_path, "Temp File Cleanup", f"Removed temporary original file for diff: {temp_original_file_for_diff}")
                except Exception as e_cleanup:
                    print(f"WARNING: Error during temporary original diff file cleanup: {e_cleanup}")
                    log_code_content_url_encoded(patch_applied_log_path, "Temp File Cleanup Warning", f"Error during temp original diff file cleanup: {e_cleanup}")


    def start_patch_log(patch_id: str, base_dir: str = "patch_apply_logs") -> Path:
        """Initializes a new log file for a specific patch application attempt."""
        os.makedirs(base_dir, exist_ok=True)
        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        log_path = Path(base_dir) / f"{patch_id}_apply_log_{timestamp}.txt"

        # Write to file (UTF-8 encoding is explicitly handled here)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"🧩 Patch Application Log Start: {timestamp}\n")
            f.write(f"Patch ID: {patch_id}\n")
            f.write(f"Log Path: {log_path}\n")

        # Print to console (remove emoji to avoid UnicodeEncodeError)
        print(f"DEBUG: Started new patch apply log for '{patch_id}' at: {log_path}")
        return log_path

    def append_patch_log(log_path: Path, section_title: str, content: str):
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n===== {section_title} =====\n")
            f.write(content.strip() + "\n")
            

    def log_fast_diff_preimage_context(file_path: str, patch_id: str, diff_filepath: str, line_number: int):
        """
        Logs diagnostic information by comparing the target file's content
        around the failing hunk with the patch's pre-image. Reads diff from diff_filepath.
        """
        print(f"DEBUG: Entering log_fast_diff_preimage_context for {file_path}, patch_id: {patch_id}, diff_filepath: {diff_filepath}, line_number: {line_number}")
        try:
            with open(file_path, encoding="utf-8", errors='replace') as f:
                lines = f.readlines()

            # Extract ~10 lines around the expected line (start of the hunk)
            hunk_start = max(line_number - 3, 0)
            # Ensure we don't go out of bounds for the target file
            hunk_end = min(len(lines), hunk_start + 10)
            actual_context = ''.join(lines[hunk_start:hunk_end])

            # Read patch content from the provided diff_filepath
            if not os.path.exists(diff_filepath):
                print(f"⚠️ Diff file for context logging not found: {diff_filepath}")
                return # Exit if the diff file isn't there

            with open(diff_filepath, "r", encoding="utf-8", errors='replace') as patch_f:
                diff_lines = patch_f.readlines()

            # Parse the patch to extract the pre-image block manually
            expected_block_lines = []
            inside_hunk = False
            for line in diff_lines:
                if line.startswith('@@'):
                    inside_hunk = True
                    continue
                if inside_hunk:
                    if line.startswith('+'):
                        continue  # Skip additions
                    if line.startswith('-') or line.startswith(' '):
                        expected_block_lines.append(line[1:])
                    elif line.startswith('@@') or line.startswith('diff'):
                        break  # end of hunk

            expected_block = '\n'.join(expected_block_lines).strip()

            print(f"DEBUG: Pre-image expected_block (first 100 chars): {repr(expected_block[:100])}")
            print(f"DEBUG: Pre-image actual_context (first 100 chars): {repr(actual_context[:100])}")

            # Use fast diff
            changes = fast_diff(expected_block, actual_context, cleanup="Semantic")

            patch_id_safe = re.sub(r'\W+', '_', patch_id) # Ensure filename is safe
            log_path = os.path.join("patch_debug_diffs", f"{patch_id_safe}_preimage_diff.txt")
            os.makedirs(os.path.dirname(log_path), exist_ok=True)

            with open(log_path, "w", encoding="utf-8") as out:
                out.write("EXPECTED vs ACTUAL (using fast_diff_match_patch):\n\n")
                for op, segment in changes:
                    symbol = {'=': ' ', '+': '+', '-': '-'}[op]
                    out.write(f"{symbol} {repr(segment)}\n")
            print(f"🧠 Fast diff diagnostic saved to: {log_path}")
        except Exception as e:
            print(f"⚠️ Fast diff diagnostics failed: {type(e).__name__}: {e}")
            

    def _ensure_file_tracked_and_clean(file_path: str) -> Tuple[bool, Optional[str]]:
        """
        Checks if a file is tracked by Git. If not, stages and commits it.
        Crucially, this function now *ensures* the file's content on disk is
        canonicalized (normalized for whitespace and line endings AND formatted by Prettier/Black).
        Returns True on success, False and error message on failure.
        """
        print(f"DEBUG: Entering _ensure_file_tracked_and_clean for {os.path.basename(file_path)}")
        repo_root = PROJECT_ROOT 

        operation_log_id = f"ensure_clean_{os.path.basename(file_path)}_{datetime.datetime.now().strftime('%H%M%S_%f')}"
        patch_applied_log_path = start_patch_log(operation_log_id) 

        if not os.path.exists(file_path):
            print(f"ℹ️ File does not exist, no need to ensure Git tracking/cleaning: {os.path.basename(file_path)}")
            append_patch_log(patch_applied_log_path, "File Not Found", f"Target file does not exist: {file_path}. No cleaning or tracking action taken.")
            return True, None

        try:
            # Read raw content from disk. This is the initial state before any modifications.
            with open(file_path, 'rb') as f_raw:
                raw_bytes_from_disk = f_raw.read()
            raw_content_from_disk = raw_bytes_from_disk.decode('utf-8', errors='replace')

            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Raw Content from Disk (Initial State)",
                raw_content_from_disk,
                file_path
            )
            save_intermediate_file_content("raw", file_path, raw_content_from_disk, "initial_state")


            # --- Apply Language-Specific Formatting (Prettier/Black) directly to the file on disk ---
            file_extension = os.path.splitext(file_path)[1].lower()
            
            # This flag tracks if an external formatter *attempted* to run successfully
            formatter_ran_successfully = False

            if file_extension in [".js", ".jsx", ".ts", ".tsx", ".json", ".css", ".html", ".htm", ".scss", ".less", ".graphql", ".md", ".yml", ".yaml"]:
                print(f"DEBUG: Attempting to auto-format {file_path} with Prettier...")
                is_windows = sys.platform.startswith('win')
                npx_cmd = 'npx.cmd' if is_windows else 'npx'
                
                npx_executable = shutil.which(npx_cmd)
                if not npx_executable:
                    try:
                        npm_bin_result = subprocess.run(['npm', 'bin'], cwd=FRONTEND_FOLDER, capture_output=True, text=True, check=True, shell=is_windows)
                        npm_bin_dir = npm_bin_result.stdout.strip()
                        npx_executable = os.path.join(npm_bin_dir, npx_cmd) if os.path.exists(os.path.join(npm_bin_dir, npx_cmd)) else None
                    except Exception as e_npm_bin:
                        print(f"WARNING: npm bin lookup failed: {e_npm_bin}. Cannot find npx.")
                        append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", f"WARN: npm bin lookup failed: {e_npm_bin}. Cannot find npx.")

                if not npx_executable:
                    print(f"WARNING: 'npx' command for Prettier not found. Skipping auto-formatting.")
                    append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", "Skipped: 'npx' command not found.")
                else:
                    # Prettier command will write directly to file_path
                    prettier_command = [npx_executable, 'prettier', '--write', file_path, '--end-of-line', 'lf']
                    prettier_command.extend(['--tab-width', '4', '--use-tabs', 'false', '--semi', 'true', '--single-quote', 'false']) 

                    try:
                        prettier_result = subprocess.run(
                            ' '.join(f'"{arg}"' for arg in prettier_command) if is_windows else prettier_command,
                            cwd=FRONTEND_FOLDER,
                            check=False,
                            capture_output=True,
                            text=True,
                            shell=is_windows
                        )
                        if prettier_result.returncode == 0:
                            print(f"✅ Prettier successfully formatted {os.path.basename(file_path)}.")
                            append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", "Success")
                            formatter_ran_successfully = True
                        else:
                            print(f"WARNING: Prettier failed to format {os.path.basename(file_path)} (Exit Code: {prettier_result.returncode}). STDERR: {prettier_result.stderr.strip()}.")
                            append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", f"Failed (Exit Code {prettier_result.returncode}): {prettier_result.stderr.strip()}")
                    except FileNotFoundError:
                        print(f"WARNING: Prettier command (npx) not found. Skipping auto-formatting for {file_path}.")
                        append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", "Skipped: Command not found (npx).")
                    except Exception as e:
                        print(f"WARNING: Error running Prettier for {file_path}: {e}. Skipping auto-formatting.")
                        append_patch_log(patch_applied_log_path, "Auto-Formatting (Prettier)", f"Error: {e}")

            elif file_extension == ".py":
                print(f"DEBUG: Attempting to auto-format {file_path} with Black...")
                black_command = [sys.executable, '-m', 'black', '--line-length', '120', file_path] 
                try:
                    black_result = subprocess.run(
                        black_command,
                        check=False,
                        capture_output=True,
                        text=True,
                        cwd=PROJECT_ROOT
                    )
                    if black_result.returncode == 0 or black_result.returncode == 123: # Black returns 123 if no changes made
                        print(f"✅ Black successfully formatted {os.path.basename(file_path)}.")
                        append_patch_log(patch_applied_log_path, "Auto-Formatting (Black)", "Success")
                        formatter_ran_successfully = True
                    else:
                        print(f"⚠️ Black failed to format {os.path.basename(file_path)} (Exit Code: {black_result.returncode}). STDERR: {black_result.stderr.strip()}.")
                        append_patch_log(patch_applied_log_path, "Auto-Formatting (Black)", f"Failed (Exit Code {black_result.returncode}): {black_result.stderr.strip()}")
                except FileNotFoundError:
                    print(f"WARNING: Black command not found. Skipping auto-formatting for {file_path}. Install with 'pip install black'.")
                    append_patch_log(patch_applied_log_path, "Auto-Formatting (Black)", "Skipped: Command not found.")
                except Exception as e:
                    print(f"WARNING: Error running Black for {file_path}: {e}. Skipping auto-formatting.")
                    append_patch_log(patch_applied_log_path, "Auto-Formatting (Black)", f"Error: {e}")
            
            # Add more elif blocks for other languages (Java, C#, C++, PHP, Bash, SQL) as needed
            # For other formatters, ensure they either modify the file in place or use a temp file
            # and then overwrite the original file_path with the formatted content.
            # After each formatter, set formatter_ran_successfully = True if successful.

            else:
                print(f"DEBUG: No specific auto-formatter configured for {file_extension} files. Proceeding with raw content for canonicalization.")
                append_patch_log(patch_applied_log_path, "Auto-Formatting (Other)", f"Skipped: No formatter for {file_extension}.")

            # Re-read content from disk *after* external formatters have potentially modified the file.
            # This is critical to capture the actual state of the file on disk.
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f_read_after_formatter:
                content_after_auto_formatter_on_disk = f_read_after_formatter.read()
            
            save_intermediate_file_content("formatted", file_path, content_after_auto_formatter_on_disk, "after_external_formatter_read")


            # Now, apply *your internal canonicalization* to the content from disk (which might be auto-formatted).
            # This handles any remaining tabs-to-spaces, trailing whitespace, and ensures universal newlines.
            canonical_content_in_memory = normalize_indentation_whitespace(content_after_auto_formatter_on_disk)
            canonical_content_in_memory = clean_trailing_whitespace(canonical_content_in_memory)
            canonical_content_in_memory = canonical_content_in_memory.replace('\r\n', '\n').replace('\r', '\n')


            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Content After Auto-Formatter & Internal Canonicalization (in memory)",
                canonical_content_in_memory,
                file_path
            )
            save_intermediate_file_content("canonical_in_mem", file_path, canonical_content_in_memory, "after_internal_canonical")

            # Log the raw_content_from_disk.replace('\r\n', '\n').replace('\r', '\n') for comparison debugging.
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Raw Content from Disk (Normalized Newlines for Comparison Debugging)",
                raw_content_from_disk.replace('\r\n', '\n').replace('\r', '\n'),
                file_path
            )

            # For the final comparison, read the file directly from disk to get its absolute current state.
            # This ensures we compare against what's truly on disk after all operations so far.
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f_current_disk_actual:
                actual_content_on_disk_for_comparison = f_current_disk_actual.read()
            # Normalize newlines for a robust comparison
            actual_content_on_disk_for_comparison = actual_content_on_disk_for_comparison.replace('\r\n', '\n').replace('\r', '\n') 

            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Actual Content on Disk (Newlines Normalized for Final Write Decision)",
                actual_content_on_disk_for_comparison,
                file_path
            )
            save_intermediate_file_content("disk_actual", file_path, actual_content_on_disk_for_comparison, "before_final_write_check")


            # Compare the fully canonicalized in-memory content with the actual content on disk.
            # This comparison determines if *our* canonical version needs to overwrite the disk version.
            if canonical_content_in_memory != actual_content_on_disk_for_comparison:
                print(f"🧹 Correcting formatting/whitespace in {os.path.basename(file_path)} on disk (final canonicalization write)...")
                with open(file_path, 'w', encoding='utf-8', newline='\n') as f_write:
                    f_write.write(canonical_content_in_memory)
                print(f"✅ Final canonicalization write to file {os.path.basename(file_path)}. Content updated on disk.")
                
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f_verify_write:
                    content_after_final_write = f_verify_write.read()
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    f"Content on Disk (AFTER Final Canonicalization Write)",
                    content_after_final_write,
                    file_path
                )
                save_intermediate_file_content("final_written", file_path, content_after_final_write, "after_final_canonical_write")
                append_patch_log(patch_applied_log_path, "Canonicalization Status", "File was modified and canonicalized on disk (final write).")
            else:
                print(f"✅ File {os.path.basename(file_path)} is already fully canonical on disk. No final write needed.")
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f_confirm_no_write:
                    content_confirmed_on_disk = f_confirm_no_write.read()
                log_code_content_url_encoded(
                    patch_applied_log_path,
                    f"Content on Disk (Confirmed Canonical, No Final Write)",
                    content_confirmed_on_disk,
                    file_path
                )
                save_intermediate_file_content("final_confirmed_no_write", file_path, content_confirmed_on_disk, "no_final_canonical_write")
                append_patch_log(patch_applied_log_path, "Canonicalization Status", "File was already canonical on disk (after auto-format attempt). No final write.")

        except Exception as e:
            print(f"❌ Error during file canonicalization or auto-formatting for {os.path.basename(file_path)}: {type(e).__name__}: {e}")
            traceback.print_exc()
            append_patch_log(patch_applied_log_path, "Canonicalization/Auto-Format Error", f"ERROR: {e}")
            return False, f"Error during file canonicalization or auto-formatting: {e}"

        # 2. Check if file is tracked by Git
        try:
            # Check if the file is known to Git (tracked or untracked but known)
            result = subprocess.run(
                ['git', 'ls-files', '--error-unmatch', file_path],
                cwd=repo_root,
                capture_output=True,
                text=True,
                check=False
            )
            is_tracked = (result.returncode == 0)

            if is_tracked:
                print(f"✅ File is already tracked by Git: {os.path.basename(file_path)}")
                append_patch_log(patch_applied_log_path, "Git Tracking Status", "File is already tracked by Git.")
                return True, None
            else:
                print(f"⚠️ File is NOT tracked by Git: {os.path.basename(file_path)}. Attempting to add and commit...")
                append_patch_log(patch_applied_log_path, "Git Tracking Status", "File is NOT tracked by Git. Attempting to add and commit.")
                # If untracked, add and commit it to create its history blob
                try:
                    # git add
                    subprocess.run(['git', 'add', file_path], cwd=repo_root, check=True, capture_output=True, text=True)
                    print(f"✅ Staged untracked file: {os.path.basename(file_path)}")
                    
                    # git commit -m "..." (allow empty commit if already clean and staged by canonicalization)
                    commit_message = f"AUTO: Baseline commit for {os.path.basename(file_path)} before patch application."
                    commit_result = subprocess.run(
                        ['git', 'commit', '-m', commit_message],
                        cwd=repo_root,
                        check=False, # Check returncode manually for "nothing to commit"
                        capture_output=True,
                        text=True
                    )
                    if commit_result.returncode == 0:
                        print(f"✅ Committed baseline for: {os.path.basename(file_path)}. Commit: {commit_result.stdout.strip().splitlines()[0]}")
                        append_patch_log(patch_applied_log_path, "Git Commit Status", f"Committed baseline. SHA: {commit_result.stdout.strip().splitlines()[0]}")
                        return True, None
                    elif "nothing to commit" in commit_result.stdout or "nothing to commit" in commit_result.stderr:
                        print(f"ℹ️ File {os.path.basename(file_path)} was staged (by canonicalization) but no new changes to commit. Proceeding.")
                        append_patch_log(patch_applied_log_path, "Git Commit Status", "File staged but no new changes to commit. Proceeding.")
                        return True, None
                    else:
                        error_msg = f"Failed to commit untracked file '{os.path.basename(file_path)}': Exit Code {commit_result.returncode}\nSTDOUT: {commit_result.stdout}\nSTDERR: {commit_result.stderr}"
                        print(f"❌ {error_msg}")
                        append_patch_log(patch_applied_log_path, "Git Commit Status", f"ERROR: {error_msg}")
                        return False, error_msg
                except FileNotFoundError:
                    append_patch_log(patch_applied_log_path, "Git Commit Status", "ERROR: Git command not found.")
                    return False, "Git command not found. Please ensure Git is installed and in your PATH."
                except Exception as e:
                    error_msg = f"Unexpected error during add/commit for {os.path.basename(file_path)}: {type(e).__name__}: {e}"
                    print(f"❌ {error_msg}")
                    append_patch_log(patch_applied_log_path, "Git Commit Status", f"ERROR: {error_msg}")
                    return False, error_msg

        except FileNotFoundError:
            append_patch_log(patch_applied_log_path, "Git Tracking Check", "ERROR: Git command not found.")
            return False, "Git command not found. Please ensure Git is installed and in your PATH."
        except Exception as e:
            error_msg = f"ERROR: Exception during Git tracking check for {os.path.basename(file_path)}: {e}"
            print(f"ERROR: {error_msg}")
            append_patch_log(patch_applied_log_path, "Git Tracking Check", f"ERROR: {e}")
            return False, f"An unexpected error occurred during Git tracking check: {e}"


    # Functions to read and write the ZAP scan counter
    def load_zap_scan_counter():
        """Loads the ZAP scan counter from a file, initializing if not found or corrupted."""
        global zap_current_counter_state
        if os.path.exists(ZAP_SCAN_COUNTER_FILE):
            try:
                with open(ZAP_SCAN_COUNTER_FILE, "r", encoding="utf-8") as f:
                    loaded_state = json.load(f)
                    zap_current_counter_state["baseline_scans_since_last_active"] = loaded_state.get("baseline_scans_since_last_active", 0)
                    zap_current_counter_state["total_baseline_scans_run"] = loaded_state.get("total_baseline_scans_run", 0)
                    zap_current_counter_state["total_active_scans_run"] = loaded_state.get("total_active_scans_run", 0)
                    
                    loaded_metadata = loaded_state.get("metadata", {})
                    zap_current_counter_state["metadata"]["baseline_threshold_for_active"] = loaded_metadata.get("baseline_threshold_for_active", DEFAULT_ZAP_ACTIVE_SCAN_THRESHOLD)
                    zap_current_counter_state["metadata"]["description"] = loaded_metadata.get("description", "Stores counters for OWASP ZAP scans to control scan frequency in patch management system.")
                    zap_current_counter_state["metadata"]["scan_types"] = loaded_metadata.get("scan_types", ["baseline", "active"])
                    
                    print(f"✅ Loaded ZAP scan counter: {zap_current_counter_state}")
                    return
            except Exception as e:
                print(f"⚠️ Error reading or parsing ZAP scan counter file: {e}. Reinitializing counter.")
        
        print("Initializing ZAP scan counter file to default values.")
        zap_current_counter_state = {
            "last_updated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "baseline_scans_since_last_active": 0,
            "total_baseline_scans_run": 0,
            "total_active_scans_run": 0,
            "metadata": {
                "description": "Stores counters for OWASP ZAP scans to control scan frequency in patch management system.",
                "baseline_threshold_for_active": DEFAULT_ZAP_ACTIVE_SCAN_THRESHOLD,
                "scan_types": ["baseline", "active"]
            }
        }
        save_zap_scan_counter()

    def save_zap_scan_counter():
        """Saves the current ZAP scan counter state to a file."""
        try:
            zap_current_counter_state["last_updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            with open(ZAP_SCAN_COUNTER_FILE, "w", encoding="utf-8") as f:
                json.dump(zap_current_counter_state, f, indent=4)
            print(f"💾 ZAP scan counter updated to {zap_current_counter_state['baseline_scans_since_last_active']} (baseline), {zap_current_counter_state['total_active_scans_run']} (active total).")
        except Exception as e:
            print(f"❌ Error writing ZAP scan counter file: {e}.")

    # Call load_zap_scan_counter once at script start after .env files are loaded
    load_zap_scan_counter()


    # --- SonarQube & ZAP status messages based on loaded environment variables ---
    if ENABLE_SONARQUBE:
        print("✅ SonarQube is ENABLED via .env — scans will run after patch apply.")
    else:
        print("🛑 SonarQube is DISABLED via .env — no scans will run.")

    if ENABLE_ZAP_SCAN:
        print("✅ OWASP ZAP scan is ENABLED via .env — scans will run after patch apply based on counter.")
    else:
        print("🛑 OWASP ZAP scan is DISABLED via .env — no automated scans will run.")

    if ENABLE_SONARQUBE:
        if SONAR_TOKEN and SONAR_TOKEN.strip():
            print("🔐 SonarQube token is present.")
        else:
            print("❗ SonarQube is enabled but no login token found — scanner may fail.")


    def try_patch_with_methods(patch_path: str, target_file: str, repo_root: str, patch_id: str) -> bool:
        import subprocess
        from pathlib import Path

        patch_path = Path(patch_path).resolve()
        target_file = Path(target_file).resolve()
        backup_path = backup_file(str(target_file))

        methods = [
            {
                "name": "strict git apply",
                "command": ["git", "apply", "-p1", "--whitespace=fix", "--recount", str(patch_path)],
            },
            {
                "name": "3-way merge git apply",
                "command": ["git", "apply", "-3", "-p1", "--whitespace=fix", "--recount", str(patch_path)],
            },
            {
                "name": "patch with fuzz=3",
                "command": ["patch", "-p1", "--fuzz=3", "-i", str(patch_path)],
            },
        ]

        log_path = start_patch_log(patch_id)

        append_patch_log(log_path, "Patch Target Info", f"""
        Patch File: {patch_path}
        Target File: {target_file}
        Backup File: {backup_path}
        Repo Root: {repo_root}
        """)

        for method in methods:
            append_patch_log(log_path, "Patch Method Attempt", method['name'])
            try:
                result = subprocess.run(
                    method["command"],
                    cwd=repo_root,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=30,
                )
                append_patch_log(log_path, "Return Code", str(result.returncode))
                append_patch_log(log_path, "STDOUT", result.stdout)
                append_patch_log(log_path, "STDERR", result.stderr)

                if result.returncode == 0:
                    append_patch_log(log_path, "Status", f"✅ Patch succeeded using {method['name']}")
                    print(f"✅ Patch succeeded using {method['name']}")
                    return True
                else:
                    print(f"❌ Patch failed using: {method['name']}")
            except Exception as e:
                append_patch_log(log_path, "Exception", str(e))
                print(f"❌ Exception during patch method {method['name']}: {e}")

        # All methods failed → restore original
        append_patch_log(log_path, "Final Status", "❌ All patch methods failed. File restored from backup.")
        if backup_path and os.path.exists(backup_path):
            shutil.copy2(backup_path, target_file)
        else:
            print(f"⚠️ No backup found for {target_file}, cannot restore.")
        return False

    def sanitize_patch_file(diff_path: str):
        """
        Performs robust sanitation of a unified diff file to fix common issues
        like malformed hunk headers, inconsistent line endings, and invalid characters.
        This function is now the 'smart patch rebuilder' on the diff content itself.
        """
        print(f"DEBUG: Entering sanitize_patch_file for {diff_path} for robust diff sanitization.")
        original_diff_content = ""
        try:
            with open(diff_path, "r", encoding="utf-8", errors='replace') as f:
                original_diff_content = f.read()
            print(f"DEBUG: Read original diff content for sanitation. Length: {len(original_diff_content)}")
        except Exception as e:
            print(f"ERROR: Could not read diff file for sanitation: {e}")
            return False # Cannot sanitize if cannot read

        # Step 1: Normalize line endings and common invisible/problematic characters
        # Re-apply the strong cleaning from inflate_and_clean_patch
        sanitized_content = normalize_indentation_whitespace(original_diff_content)
        sanitized_content = clean_trailing_whitespace(sanitized_content)
        print(f"DEBUG: Content after initial normalization and trailing whitespace clean. Length: {len(sanitized_content)}")


        lines = sanitized_content.splitlines(keepends=True)
        cleaned_lines = []
        hunk_header_regex = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*$")
        
        malformed_hunks_removed = 0
        malformed_hunks_fixed = 0

        for i, line in enumerate(lines):
            # 1. Handle diff header lines (e.g., "--- a/path", "+++ b/path", "diff --git").
            # These should NOT have leading whitespace. Ensure canonical 'a/' and 'b/'
            if line.strip().startswith('--- a/') or line.strip().startswith('+++ b/'):
                # These lines are already in canonical form if Git produced them, just strip outer leading/trailing spaces
                cleaned_lines.append(line.strip() + '\n')
            elif line.strip().startswith('--- ') and '--- a/' not in line: # Fix malformed --- headers (e.g., just "--- file")
                path_part = line.strip()[4:].lstrip() # Get path after "--- " and strip leading spaces
                if not path_part.startswith('a/'): # Ensure 'a/' prefix
                    path_part = 'a/' + path_part
                cleaned_lines.append(f"--- {path_part}\n")
            elif line.strip().startswith('+++ ') and '+++ b/' not in line: # Fix malformed +++ headers
                path_part = line.strip()[4:].lstrip()
                if not path_part.startswith('b/'): # Ensure 'b/' prefix
                    path_part = 'b/' + path_part
                cleaned_lines.append(f"+++ {path_part}\n")
            elif line.startswith('diff --git') or line.startswith('index'):
                cleaned_lines.append(line.lstrip()) # Ensure no leading spaces on these lines
            # 2. Validate and fix hunk headers
            elif line.startswith("@@"):
                match = hunk_header_regex.match(line)
                if not match:
                    # Attempt to fix trivial malformations like '@@@' to '@@'
                    fixed_line = line.replace("@@@", "@@ ").strip()
                    if hunk_header_regex.match(fixed_line):
                        cleaned_lines.append(fixed_line + '\n' if not fixed_line.endswith('\n') else fixed_line)
                        malformed_hunks_fixed += 1
                        print(f"DEBUG: Fixed malformed hunk header on line {i+1} to: {fixed_line.strip()}")
                    else:
                        print(f"WARNING: Unrecoverable malformed hunk header at line {i+1}: {repr(line.strip())}. Skipping this hunk.")
                        malformed_hunks_removed += 1
                        # Skip all lines until the next hunk header or end of file
                        current_idx = i
                        while current_idx + 1 < len(lines) and not lines[current_idx+1].strip().startswith('@@'):
                            current_idx += 1
                        if current_idx > i: # Adjust outer loop counter if lines were skipped
                            pass
                        continue # Skip current malformed hunk
                else:
                    cleaned_lines.append(line)
            # 3. Process content lines (lines starting with '+', '-', or ' ')
            elif line.startswith(('+', '-', ' ')):
                prefix = line[0]
                content_body = line[1:] # The rest of the line, including its original indentation

                # Apply canonicalization to the content body of the diff line.
                # This ensures that `    ` is used instead of `    ` within the line itself.
                # This is crucial because `git apply` expects consistent characters.
                canonical_content_body = normalize_indentation_whitespace(content_body) 
                canonical_content_body = clean_trailing_whitespace(canonical_content_body) # Remove any internal trailing whitespace


                # Reconstruct the line: prefix followed by the canonicalized content body.
                # Example: If content_body was '  \t  my_code', after canonicalization it becomes '    my_code'.
                # Result: '+    my_code' or '-    my_code'
                cleaned_lines.append(prefix + canonical_content_body.rstrip('\n') + '\n') # Ensure single newline

            else:
                # Other lines (e.g., blank lines between hunks, or unexpected lines)
                cleaned_lines.append(line.rstrip() + '\n' if line.strip() else '\n') # Ensure single newline


        final_sanitized_content = "".join(cleaned_lines)
        # Ensure the final output string itself doesn't have multiple trailing newlines or none.
        final_sanitized_content = final_sanitized_content.strip() + "\n"


        if not final_sanitized_content.strip():
            print(f"⚠️ Sanitize resulted in empty diff for {diff_path}. Original length: {original_diff_content}")
            return False

        try:
            with open(diff_path, "w", encoding="utf-8", newline='\n') as f:
                f.write(final_sanitized_content)
            print(f"🧼 Final patch sanitation complete for {diff_path}. Malformed hunks removed: {malformed_hunks_removed}, fixed: {malformed_hunks_fixed}.")
            return True
        except Exception as e:
            print(f"ERROR: Failed to write sanitized diff back to {diff_path}: {e}")
            return False

    def sanitize_patch_json_text(raw_text: str) -> str:
        """
        Fixes non-breaking spaces and invalid JSON escape sequences.
        - Doubles single backslashes if not already escaped.
        - Converts known invalid sequences like \s, \e, etc. to \\s, \\e.
        """
        cleaned = (
            raw_text
            .replace('\u00a0', ' ')
            .replace('\u200b', '')
            .replace('\ufeff', '')
        )

        # Escape invalid escape sequences (e.g., \s → \\s)
        # Match any \ not followed by valid escape chars
        cleaned = re.sub(r'(?<!\\)\\(?![\\/"bfnrtu])', r'\\\\', cleaned)

        return cleaned

    # Helper function to detect if running inside a Docker container
    def running_in_docker():
        try:
            with open("/proc/1/cgroup", "rt") as f:
                return "docker" in f.read()
        except Exception:
            return False

    # Helper function to get frontend port from launcher.config.json
    def get_frontend_port_from_config():
        config_file = os.path.join(FRONTEND_FOLDER, "launcher.config.json")
        if not os.path.exists(config_file):
            print(f"⚠️ launcher.config.json not found at {config_file}. Defaulting frontend port to 3044.")
            return "3044"
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return str(config.get("FRONTEND_PORT", "3044"))
        except Exception as e:
            print(f"⚠️ Error reading FRONTEND_PORT from launcher.config.json: {e}. Defaulting to 3044.")
            return "3044"

    # Helper function to get sonar project key from launcher.config.json
    def get_sonar_project_key_from_config():
        config_file = os.path.join(FRONTEND_FOLDER, "launcher.config.json")
        if not os.path.exists(config_file):
            print(f"⚠️ launcher.config.json not found at {config_file}. Defaulting SonarQube project key to 'smarttasks-frontend'.")
            return "smarttasks-frontend"
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            tool_prefix = config.get("TOOL_PREFIX", "base")
            key_suffix = config.get("SONAR_PROJECT_KEY_SUFFIX", "frontend")
            return f"{tool_prefix}-{key_suffix}"
        except Exception as e:
            print(f"⚠️ Error reading SonarQube project key from launcher.config.json: {e}. Defaulting to 'smarttasks-frontend'.")
            return "smarttasks-frontend"


    def sanitize_string(content: str) -> str:
        """
        Removes common invisible/non-standard characters that can break parsers.
        """
        if not isinstance(content, str):
            print(f"DEBUG: sanitize_string received non-string content: {type(content)}")
            return content
            
        original_content_len = len(content)
        content = content.replace('\u00a0', ' ')
        content = content.replace('\u200b', '')
        content = content.replace('\u200c', '')
        content = content.replace('\u200d', '')
        content = content.replace('\ufeff', '') 

        print(f"DEBUG: sanitize_string applied. Content length changed from {original_content_len} to {len(content)}")
        return content

    def unwrap_stringified_code(code_string: str) -> str:
        """
        Safely detects if a string is double-quoted and unwraps it.
        Only acts on strings and only if they are fully enclosed in quotes.
        """
        print(f"DEBUG: Entering unwrap_stringified_code. Input length: {len(code_string) if isinstance(code_string, str) else 'N/A'}")
        if not isinstance(code_string, str):
            print(f"DEBUG: unwrap_stringified_code received non-string. Returning untouched.")
            return code_string

        processed_string = code_string.replace('\\n', '\n').replace('\\r', '')
        stripped_string = processed_string.strip()

        if (stripped_string.startswith('"') and stripped_string.endswith('"')) or \
        (stripped_string.startswith("'") and stripped_string.endswith("'")):
            print(f"DEBUG: unwrap_stringified_code detected quotes. Unwrapping.")
            return stripped_string[1:-1]

        print(f"DEBUG: unwrap_stringified_code no quotes detected. Returning processed string.")
        return processed_string

    def save_intermediate_file_content(prefix: str, file_path: str, content: str, step_name: str):
        """
        Saves the content of a file at an intermediate step to a debug folder.
        File name includes original file base, timestamp, and step name.
        """
        os.makedirs(DEBUG_INTERMEDIATE_FILES_FOLDER, exist_ok=True)
        
        original_basename = Path(file_path).name
        timestamp = datetime.datetime.now().strftime('%H%M%S_%f')
        
        # Ensure step_name is file-system safe
        safe_step_name = re.sub(r'[^\w\-. ]', '_', step_name)
        
        debug_filename = f"{prefix}_{original_basename}.{timestamp}.{safe_step_name}.txt"
        debug_filepath = os.path.join(DEBUG_INTERMEDIATE_FILES_FOLDER, debug_filename)
        
        try:
            with open(debug_filepath, "w", encoding="utf-8", newline='\n') as f:
                f.write(content)
            print(f"DEBUG: Saved intermediate file: {debug_filepath}")
        except Exception as e:
            print(f"WARNING: Could not save intermediate debug file {debug_filepath}: {e}")
        
    def save_malformed_artifact(original_path, broken_content, error_details, lang_ext):
        """Saves a copy of the broken file content for debugging."""
        print(f"DEBUG: Entering save_malformed_artifact for {os.path.basename(original_path)}")
        try:
            malformed_filename = f"{Path(original_path).name}.{int(time.time())}.malformed.{lang_ext}"
            malformed_path = os.path.join(ERROR_ARTIFACTS_FOLDER, malformed_filename)
            
            with open(malformed_path, "w", encoding="utf-8") as f_write_err:
                f_write_err.write(f"// SYNTAX ERROR: {error_details}\n// --- BROKEN FILE CONTENT ---\n{broken_content}")
            
            print(f"🐛 Saved broken file for inspection to: {malformed_path}")
            return malformed_path
        except Exception as e_debug:
            print(f"⚠️ Error occurred during debug saving: {e_debug}")
            return None
        
    def run_owasp_zap_scan(scan_type="baseline", zap_api_port=8080):
        print(f"DEBUG: Entering run_owasp_zap_scan with type: {scan_type}")
        frontend_port = get_frontend_port_from_config()
        if running_in_docker():
            target_url = f"http://frontend:{frontend_port}"
        else:
            target_url = f"http://localhost:{frontend_port}"
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        zap_reports_folder = os.path.join(PROJECT_ROOT, "Chakra-UI", "zap_reports")
        os.makedirs(zap_reports_folder, exist_ok=True)
        json_report_file = os.path.join(zap_reports_folder, f"zap_report_{scan_type}_{timestamp}.json")
        html_report_file = os.path.join(zap_reports_folder, f"zap_report_{scan_type}_{timestamp}.html")
        
        print(f"\n🔒 Running OWASP ZAP '{scan_type}' security scan on {target_url}...")

        proxies = {'http': f'http://127.0.0.1:{zap_api_port}', 'https': f'http://127.0.0.1:{zap_api_port}'}
        zap = ZAPv2(proxies=proxies)

        print(f"Waiting for ZAP daemon at 127.0.0.1:{zap_api_port} to be ready...")
        retries = 30
        for i in range(retries):
            try:
                zap.core.version()
                print(f"✅ ZAP daemon is ready! Version: {zap.core.version()}")
                break
            except (ConnectionError, Timeout) as e:
                print(f"ZAP not ready yet (attempt {i+1}/{retries}): {e}")
                time.sleep(5)
            except Exception as e:
                print(f"An unexpected error occurred while waiting for ZAP (attempt {i+1}/{retries}): {e}")
                time.sleep(5)
        else:
            print("❌ Failed to connect to ZAP daemon after multiple retries. Is the 'owasp-zap' service running in Docker Compose?")
            return False

        try:
            print(f"Accessing target URL: {target_url}")
            zap.urlopen(target_url)
            time.sleep(5)

            if scan_type == "baseline":
                print("Running ZAP baseline scan (passive and spidering)...")
                spider_id = zap.spider.scan(target_url)
                while int(zap.spider.status(spider_id)) < 100:
                    print(f"Spider progress: {zap.spider.status(spider_id)}%")
                    time.sleep(2)
                print("Spider completed.")
                print("Passive scan results are now available (gathered during spidering/Browse).")

            elif scan_type == "active":
                print("Running ZAP active scan (sends new requests - can be intrusive!)...")
                spider_id = zap.spider.scan(target_url)
                while int(zap.spider.status(spider_id)) < 100:
                    print(f"Spider progress: {zap.spider.status(spider_id)}%")
                    time.sleep(2)
                print("Spider completed.")
                
                ascan_id = zap.ascan.scan(target_url)
                while int(zap.ascan.status(ascan_id)) < 100:
                    print(f"Active scan progress: {zap.ascan.status(ascan_id)}%")
                    time.sleep(5)
                print("Active scan completed.")

            else:
                print(f"⚠️ Unknown ZAP scan type: {scan_type}. Skipping scan.")
                return False

            print("Generating ZAP reports...")
            json_report_content = zap.core.jsonreport()
            html_report_content = zap.core.htmlreport()

            with open(json_report_file, "w", encoding="utf-8") as f:
                f.write(json_report_content)
            print(f"📝 ZAP JSON report saved to {json_report_file}")

            with open(html_report_file, "w", encoding="utf-8") as f:
                f.write(html_report_content)
            print(f"📝 ZAP HTML report saved to {html_report_file}")

            alerts = zap.core.alerts()
            num_alerts = len(alerts)
            print(f"Found {num_alerts} alerts in the scan report.")
            
            return True

        except Exception as e:
            print(f"❌ An error occurred during ZAP scan: {e}")
            return False

    def run_sonarqube_analysis_with_properties():
        print("\n🔍 Starting SonarQube analysis using sonar-project.properties...")
        print(f"DEBUG: Entering run_sonarqube_analysis_with_properties.")

        scanner_image = "sonarsource/sonar-scanner-cli"
        container_source_path = "/usr/src"
        
        sonar_host_url_for_scanner = "http://host.docker.internal:9010"
        sonar_host_url_for_extractor = "http://localhost:9010"

        if sys.platform.startswith("linux"):
            print("ℹ️ On Linux, ensure 'host.docker.internal' is resolvable or adjust Docker networking for the scanner.")

        reports_folder = os.path.join(PROJECT_ROOT, "sonar-reports")
        os.makedirs(reports_folder, exist_ok=True)

        sonar_project_key = get_sonar_project_key_from_config()
        print(f"🎯 SonarQube project key for extraction: {sonar_project_key}")

        auth_params = []
        if SONAR_PASSWORD:
            print("🔐 Using SonarQube admin password for scanner authentication.")
            auth_params = [f"-Dsonar.login={SONAR_USERNAME}", f"-Dsonar.password={SONAR_PASSWORD}"]
        elif SONAR_TOKEN:
            print("🔐 Using SonarQube token for scanner authentication.")
            auth_params = [f"-Dsonar.login={SONAR_TOKEN}"]
        else:
            print("❌ Neither SONAR_PASSWORD nor SONAR_LOGIN_TOKEN is available. Aborting SonarQube analysis.")
            return False

        command = [
            "docker", "run", "--rm",
            "--add-host=host.docker.internal:host-gateway",
            "-e", f"SONAR_HOST_URL={sonar_host_url_for_scanner}",
            "-v", f"{FRONTEND_FOLDER}:{container_source_path}",
            "-w", container_source_path,
            scanner_image,
            "sonar-scanner",
            *auth_params,    # Use the correctly determined auth parameters
            "-X"
        ]

        print(f"🚀 Running SonarScanner: {' '.join(command)}")

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(reports_folder, f"sonar_scan_{timestamp}.log")

        try:
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            with open(log_path, "w", encoding="utf-8") as log_file:
                log_file.write(result.stdout)
                if result.stderr:
                    log_file.write("\n--- STDERR ---\n")
                    log_file.write(result.stderr)
            print(f"✅ SonarQube scan complete. Log saved to {log_path}")

            task_id_match = re.search(r"http://(?:host\.docker\.internal|localhost):\d+/api/ce/task\?id=([a-zA-Z0-9_-]+)", result.stdout)
            task_id = None
            if task_id_match:
                task_id = task_id_match.group(1)
                print(f"🔗 Detected SonarQube Compute Engine Task ID: {task_id}")
            else:
                print("⚠️ Could not extract SonarQube Compute Engine Task ID from scanner output. Skipping task completion wait.")

            if task_id:
                print("\n⏳ Waiting for SonarQube analysis to be processed by Compute Engine...")
                
                SONAR_USERNAME = "admin"
                SONAR_PASSWORD = os.getenv("SONAR_ADMIN_PASSWORD_SECRET")

                if SONAR_PASSWORD:
                    extractor_for_polling = SonarQubeExtractor(sonar_url=sonar_host_url_for_extractor, username=SONAR_USERNAME, password=SONAR_PASSWORD)
                else:
                    extractor_for_polling = SonarQubeExtractor(sonar_url=sonar_host_url_for_extractor, token=SONAR_TOKEN)

                if not extractor_for_polling.wait_for_task_completion(task_id, timeout_minutes=5, poll_interval_seconds=10):
                    print("❌ SonarQube analysis processing timed out or failed on server side. Cannot proceed with extraction.")
                    return False
                print("✅ SonarQube analysis processing complete!")
                
            print("\n⚙️ Invoking SonarQube Extractor to fetch issues...")
            
            if SONAR_PASSWORD:
                extractor = SonarQubeExtractor(sonar_url=sonar_host_url_for_extractor, username=SONAR_USERNAME, password=SONAR_PASSWORD)
            else:
                extractor = SonarQubeExtractor(sonar_url=sonar_host_url_for_extractor, token=SONAR_TOKEN)

            print(f"📡 Connecting to SonarQube API at {sonar_host_url_for_extractor}")
            extractor.generate_comprehensive_report(
                project_key=sonar_project_key,
                output_dir=reports_folder
            )
            print(f"📊 SonarQube issues and metrics extracted and saved to: {reports_folder}")
            
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ SonarQube scanner failed: Command returned non-zero exit status {e.returncode}.")
            print("\n--- SONARSCANNER STDOUT (from failed command) ---")
            print(e.stdout)
            print("\n--- SONARSCANNER STDERR (from failed command) ---")
            print(e.stderr)
            print(f"\nSee {log_path} for full detailed log from SonarScanner.")
            
            with open(log_path, "w", encoding="utf-8") as log_file:
                log_file.write(e.stdout or "")
                log_file.write("\n--- STDERR ---\n")
                log_file.write(e.stderr or "")
            return False

        except FileNotFoundError:
            print("❌ Docker not found. Please install Docker and ensure it’s in your PATH.")
            return False
        except Exception as e:
            print(f"An unexpected error occurred during SonarQube analysis or extraction: {e}")
            return False
        
    def hash_file_contents(path):
        """Computes SHA256 hash of a file's content."""
        print(f"DEBUG: Entering hash_file_contents for {os.path.basename(path)}")
        try:
            with open(path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        except FileNotFoundError:
            print(f"DEBUG: hash_file_contents: File not found: {path}")
            return None
        except Exception as e:
            print(f"⚠️ Error hashing file {path}: {e}")
            return None

    def save_patch_data_if_changed(path, patch_data_obj):
        """Saves patch_data_obj to path if its content hash differs from the existing file."""
        print(f"DEBUG: Entering save_patch_data_if_changed for {os.path.basename(path)}")
        try:
            if not isinstance(patch_data_obj, dict):
                print(f"⚠️ Invalid data type for saving patch data: {type(patch_data_obj)}. Expected dict. Path: {path}")
                return

            new_content_str = json.dumps(patch_data_obj, indent=4)
            new_content_bytes = new_content_str.encode("utf-8")
            new_hash = hashlib.sha256(new_content_bytes).hexdigest()

            current_hash = None
            if os.path.exists(path) and os.path.isfile(path):
                current_hash = hash_file_contents(path)
            
            if new_hash != current_hash:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_content_str)
                print(f"💾 Patch file metadata updated: {path}")
            else:
                print(f"DEBUG: No change in content hash for {os.path.basename(path)}. Skipping write.")
        except Exception as e:
            print(f"⚠️ Could not conditionally write patch data to file: {path} | {e}")


    def is_patch_id_applied(patch_id_to_check, log_path):
        """Checks if a patch ID has been logged as applied."""
        print(f"DEBUG: Entering is_patch_id_applied for ID: {patch_id_to_check}, Log: {os.path.basename(log_path)}")
        if not os.path.exists(log_path):
            print(f"DEBUG: Log file {os.path.basename(log_path)} not found.")
            return False
        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                applied_ids = json.load(f)
            result = patch_id_to_check in applied_ids
            print(f"DEBUG: is_patch_id_applied result for {patch_id_to_check}: {result}")
            return result
        except json.JSONDecodeError:
            print(f"⚠️ Error decoding JSON from {log_path}. Assuming ID '{patch_id_to_check}' not applied. File may be reset.")
            try:
                with open(log_path, 'w', encoding='utf-8') as f_err: json.dump([], f_err)
            except Exception as e_write_err: print(f"  Could not reset corrupted log {log_path}: {e_write_err}")
            return False
        except Exception as e:
            print(f"⚠️ Error reading {log_path}: {e}. Assuming ID '{patch_id_to_check}' not applied.")
            return False

    def log_patch_id(patch_id_to_log, log_path):
        """Logs a patch ID as applied."""
        print(f"DEBUG: Entering log_patch_id for ID: {patch_id_to_log}, Log: {os.path.basename(log_path)}")
        applied_ids = []
        if os.path.exists(log_path):
            try:
                with open(log_path, 'r', encoding='utf-8') as f:
                    applied_ids = json.load(f)
                if not isinstance(applied_ids, list):
                    print(f"⚠️ {log_path} does not contain a list. Reinitializing.")
                    applied_ids = []
            except json.JSONDecodeError:
                print(f"⚠️ Error decoding JSON from {log_path}. Reinitializing ID log.")
                applied_ids = []
            except Exception as e:
                print(f"⚠️ Error reading {log_path}: {e}. Reinitializing ID log.")
                applied_ids = []
                
        if patch_id_to_log not in applied_ids:
            applied_ids.append(patch_id_to_log)
            try:
                with open(log_path, "w", encoding="utf-8") as f:
                    json.dump(applied_ids, f, indent=2)
                print(f"DEBUG: Successfully logged ID {patch_id_to_log}.")
            except Exception as e:
                print(f"⚠️ Error writing ID '{patch_id_to_log}' to {log_path}: {e}")
        else:
            print(f"DEBUG: ID {patch_id_to_log} already in log. Skipping write.")

    def normalize_patch_data(data_to_normalize, newline="\n"):
        """Recursively normalizes string newlines in a nested data structure."""
        if isinstance(data_to_normalize, str):
            if newline == "\n" and ("\r\n" in data_to_normalize or "\r" in data_to_normalize.replace("\r\n", "")):
                print(f"DEBUG: normalize_patch_data: Normalizing newlines in string to LF.")
                return data_to_normalize.replace("\r\n", "\n").replace("\r", "\n")
            elif newline != "\n" and "\n" in data_to_normalize.replace(newline, ""):
                print(f"DEBUG: normalize_patch_data: Normalizing newlines in string to custom newline.")
                return data_to_normalize.replace("\n", newline)
        elif isinstance(data_to_normalize, dict):
            return {k: normalize_patch_data(v, newline) for k, v in data_to_normalize.items()}
        elif isinstance(data_to_normalize, list):
            return [normalize_patch_data(i, newline) for i in data_to_normalize]
        return data_to_normalize

    def hash_patch_content(patch_json_obj):
        """Computes SHA256 hash of a normalized JSON object."""
        print(f"DEBUG: Entering hash_patch_content.")
        try:
            normalized_obj = normalize_patch_data(patch_json_obj)
            content = json.dumps(normalized_obj, sort_keys=True).encode('utf-8')
            hashed_content = hashlib.sha256(content).hexdigest()
            print(f"DEBUG: Hashed content: {hashed_content[:10]}...")
            return hashed_content
        except TypeError as e:
            print(f"⚠️ Error creating hash from patch object (type: {type(patch_json_obj)}): {e}")
            return None

    def is_patch_hash_applied(patch_hash_to_check, hash_log_path):
        """Checks if a patch content hash has been logged."""
        print(f"DEBUG: Entering is_patch_hash_applied for hash: {patch_hash_to_check[:10]}..., Log: {os.path.basename(hash_log_path)}")
        if not patch_hash_to_check:
            print(f"DEBUG: No hash to check.")
            return False
        if not os.path.exists(hash_log_path):
            print(f"DEBUG: Hash log file {os.path.basename(hash_log_path)} not found.")
            return False
        try:
            with open(hash_log_path, 'r', encoding='utf-8') as f:
                applied_hashes = json.load(f)
            result = patch_hash_to_check in applied_hashes
            print(f"DEBUG: is_patch_hash_applied result for {patch_hash_to_check[:10]}...: {result}")
            return result
        except json.JSONDecodeError:
            print(f"⚠️ Error decoding JSON from {hash_log_path}. Assuming hash '{patch_hash_to_check}' not applied. File may be reset.")
            try:
                with open(hash_log_path, 'w', encoding='utf-8') as f_err: json.dump([], f_err)
            except Exception as e_write_err: print(f"  Could not reset corrupted log {hash_log_path}: {e_write_err}")
            return False
        except Exception as e:
            print(f"⚠️ Error reading {hash_log_path}: {e}. Assuming hash '{patch_hash_to_check}' not applied.")
            return False

    def log_patch_hash(patch_hash_to_log, hash_log_path):
        """Logs a patch content hash."""
        print(f"DEBUG: Entering log_patch_hash for hash: {patch_hash_to_log[:10]}..., Log: {os.path.basename(hash_log_path)}")
        if not patch_hash_to_log:
            print(f"⚠️ Attempted to log an empty/None hash to {hash_log_path}. Skipping.")
            return
        applied_hashes = []
        if os.path.exists(hash_log_path):
            try:
                with open(hash_log_path, 'r', encoding='utf-8') as f:
                    applied_hashes = json.load(f)
                if not isinstance(applied_hashes, list):
                    print(f"⚠️ {hash_log_path} does not contain a list. Reinitializing.")
                    applied_hashes = []
            except json.JSONDecodeError:
                print(f"⚠️ Error decoding JSON from {hash_log_path}. Reinitializing hash log.")
                applied_hashes = []
            except Exception as e:
                print(f"⚠️ Error reading {hash_log_path}: {e}. Reinitializing hash log.")
                applied_hashes = []
                
        if patch_hash_to_log not in applied_hashes:
            applied_hashes.append(patch_hash_to_log)
            try:
                with open(hash_log_path, "w", encoding="utf-8") as f:
                    json.dump(applied_hashes, f, indent=2)
                print(f"DEBUG: Successfully logged hash {patch_hash_to_log[:10]}....")
            except Exception as e:
                print(f"⚠️ Error writing hash '{patch_hash_to_log}' to {hash_log_path}: {e}")


    def get_patch_folder(target_code_file_path):
        """Determines the storage folder for an extracted patch based on the target code file's path."""
        print(f"DEBUG: Entering get_patch_folder for {target_code_file_path}")
        # With the new strategy, target_code_file_path itself should be relative to PROJECT_ROOT
        # But this function takes an absolute path. Let's ensure it handles both.
        abs_project_root = os.path.abspath(PROJECT_ROOT)
        abs_target_path = os.path.abspath(target_code_file_path)

        if abs_target_path.startswith(abs_project_root):
            relative_path = os.path.relpath(abs_target_path, abs_project_root)
            patch_folder_path = os.path.join(EXTRACTED_PATCH_FOLDER, os.path.dirname(relative_path))
        else:
            # Fallback for files outside PROJECT_ROOT if needed, but per new strategy this shouldn't happen.
            print(f"⚠️ Target file {abs_target_path} is not under PROJECT_ROOT {abs_project_root}. Extracted patch will be in 'external_or_root_files'.")
            path_parts = Path(abs_target_path).parts
            relative_path_fallback = os.path.join("external_or_root_files", *path_parts[-2:])
            patch_folder_path = os.path.join(EXTRACTED_PATCH_FOLDER, os.path.dirname(relative_path_fallback))
        
        os.makedirs(patch_folder_path, exist_ok=True)
        print(f"DEBUG: Patch folder determined: {patch_folder_path}")
        return patch_folder_path

    def get_next_patch_number(patch_folder_path):
        """Finds the latest patch number in a folder and increments it."""
        print(f"DEBUG: Entering get_next_patch_number for {os.path.basename(patch_folder_path)}")
        os.makedirs(patch_folder_path, exist_ok=True)
        existing_patches = [f for f in os.listdir(patch_folder_path) if f.endswith(".patch")]
        if existing_patches:
            numeric_patches = []
            for f in existing_patches:
                try:
                    num_part = f.split('.')[0]
                    if num_part.isdigit():
                        numeric_patches.append(int(num_part))
                except ValueError:
                    continue
            if numeric_patches:
                last_patch_num = max(numeric_patches)
                next_num = f"{last_patch_num + 1:03}.patch"
                print(f"DEBUG: Next patch number: {next_num}")
                return next_num
            else:
                next_num = f"{len(existing_patches) + 1:03}.patch"
                print(f"DEBUG: Next patch number (fallback existing): {next_num}")
                return next_num
        else:
            print(f"DEBUG: First patch number: 001.patch")
            return "001.patch"


    def backup_file(file_path) -> Optional[str]:
        """Creates a backup of a file before modification, returning the path of the backup."""
        print(f"DEBUG: Entering backup_file for {file_path}")
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            print(f"⚠️ Cannot backup: '{file_path}' does not exist or is not a file.")
            return None
        try:
            abs_file_path = os.path.abspath(file_path)
            abs_project_root = os.path.abspath(PROJECT_ROOT)
            if not abs_project_root or not os.path.isdir(abs_project_root):
                print(f"⚠️ PROJECT_ROOT '{abs_project_root}' is invalid. Cannot determine backup relative path.")
                return None

            if not abs_file_path.startswith(abs_project_root):
                print(f"⚠️ File {abs_file_path} is not under PROJECT_ROOT {abs_project_root}. Using fallback for backup path.")
                path_parts = Path(abs_file_path).parts
                fallback_rel_path = os.path.join("non_project_files", *path_parts[-3:])
                backup_path_full = os.path.join(BACKUP_FOLDER, fallback_rel_path)
            else:
                rel_path = os.path.relpath(abs_file_path, abs_project_root)
                backup_path_full = os.path.join(BACKUP_FOLDER, rel_path)

            os.makedirs(os.path.dirname(backup_path_full), exist_ok=True)
            shutil.copy2(file_path, backup_path_full)
            print(f"🔄 Backup created: {backup_path_full}")
            return backup_path_full
        except ValueError as e_val:
            print(f"⚠️ ValueError creating relative path for backup of {file_path} from {PROJECT_ROOT}: {e_val}. Skipping backup.")
            return None
        except Exception as e:
            print(f"⚠️ Error creating backup for {file_path}: {e}")
            return None

    def determine_modification_type(file_path):
        """Determines if a patch should be 'create' or 'update'."""
        print(f"DEBUG: Entering determine_modification_type for {file_path}")
        if not os.path.exists(file_path) or (os.path.isfile(file_path) and os.path.getsize(file_path) == 0):
            print(f"DEBUG: Modification type: create (file not found or empty)")
            return "create"
        else:
            print(f"DEBUG: Modification type: update (file exists and not empty)")
            return "update"

    def analyze_code_after_patching(affected_folders=None):
        print("\n🔍 Running static code analysis...")
        print(f"DEBUG: Entering analyze_code_after_patching. Affected folders: {affected_folders}")
        if not FRONTEND_FOLDER or not os.path.isdir(FRONTEND_FOLDER):
            print(f"❌ FRONTEND_FOLDER '{FRONTEND_FOLDER}' is invalid. Skipping static analysis.")
            return False

        package_json_path = os.path.join(FRONTEND_FOLDER, "package.json")
        if not os.path.exists(package_json_path):
            print(f"⚠️ No package.json found at: {package_json_path}. Skipping static analysis.")
            return False

        print("✅ (Placeholder) Static code analysis would run here.")
        return True


    def save_patch_error(patch_req_id, individual_patch_filename, error_message_str):
        """Saves detailed error information for a failed patch, matching the schema."""
        print(f"DEBUG: Entering save_patch_error for req_id: {patch_req_id}, file: {os.path.basename(individual_patch_filename) if individual_patch_filename else 'N/A'}")
        error_folder_path = os.path.join(PROJECT_ROOT, "patch_errors")
        os.makedirs(error_folder_path, exist_ok=True)
        
        timestamp_iso_str = datetime.datetime.now(datetime.timezone.utc).isoformat()

        error_data_obj = {
            "patch_id": str(patch_req_id),
            "patch_file": str(individual_patch_filename) if individual_patch_filename else "N/A",
            "error_message": str(error_message_str),
            "timestamp": timestamp_iso_str,
        }

        safe_req_id = re.sub(r'[^\w\-. ]', '_', str(patch_req_id))
        safe_individual_patch_basename = re.sub(r'[^\w\-. ]', '_', os.path.basename(individual_patch_filename) if individual_patch_filename else 'general_error')
        filename_timestamp_suffix = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')

        error_filename_str = f"patch_error_{safe_req_id}_{safe_individual_patch_basename}_{filename_timestamp_suffix}.json"
        error_filepath_full = os.path.join(error_folder_path, error_filename_str)

        try:
            with open(error_filepath_full, "w", encoding="utf-8") as f:
                json.dump(error_data_obj, f, indent=4)
            print(f"❌ Saved patch error to {error_filepath_full}")
        except Exception as e_write:
            print(f"⚠️ CRITICAL error writing patch error file {error_filepath_full}: {e_write}")
            return

        try:
            schema_path_full = os.path.join(PROJECT_ROOT, "patch_error_schema.json")
            if not os.path.exists(schema_path_full):
                print(f"⚠️ Warning: Schema file 'patch_error_schema.json' not found at {PROJECT_ROOT}. Skipping validation.")
                return
            with open(schema_path_full, "r", encoding="utf-8") as schema_file:
                schema_obj = json.load(schema_file)
            
            jsonschema.validate(instance=error_data_obj, schema=schema_obj)
            print(f"✅ Patch error {error_filename_str} validated successfully against schema.")
        except FileNotFoundError:
            print(f"⚠️ Schema file not found at {schema_path_full} (JSONSchema validation).")
        except json.JSONDecodeError as e_json_schema:
            print(f"⚠️ Error decoding schema file {schema_path_full}: {e_json_schema}")
        except jsonschema.exceptions.SchemaError as e_schema:
            print(f"⚠️ Invalid schema in {schema_path_full}: {e_schema}")
        except jsonschema.exceptions.ValidationError as e_val:
            print(f"🔴 Validation FAILED for {error_filename_str} against schema: {e_val.message}")
            print(f"  Instance causing validation error: {json.dumps(error_data_obj, indent=2)}")
        except Exception as e_val_other:
            print(f"⚠️ Unexpected error during patch error validation for {error_filename_str}: {e_val_other}")

    def process_patch_request(json_path_in_progress):
        global NEW_PATCHES
        global PURE_DIFF_FILES_TO_APPLY

        print(f"DEBUG: Entering process_patch_request for {os.path.basename(json_path_in_progress)}")
        PURE_DIFF_FILES_TO_APPLY.clear()
        print(f"DEBUG: PURE_DIFF_FILES_TO_APPLY cleared: {len(PURE_DIFF_FILES_TO_APPLY)}")

        if not os.path.exists(json_path_in_progress) or not os.path.isfile(json_path_in_progress):
            print(f"❌ Error: Patch request file not found or is not a file: {json_path_in_progress}")
            return {"status": "error_file_not_found", "data": None}
        try:
            if os.path.getsize(json_path_in_progress) == 0:
                print(f"⚠️ Warning: Patch request file is empty: {json_path_in_progress}. Cannot process.")
                return {"status": "error_file_empty", "data": None}
        except OSError as e:
            print(f"❌ Error checking file size for {json_path_in_progress}: {e}. Cannot process.")
            return {"status": "error_file_size_check", "data": None}

        preferred_encodings = ['utf-8', 'utf-8-sig']
        fallback_encodings = ['latin1', 'cp1252']
        patch_data = None
        raw_content_read_from_json = "" # Store the raw content read from the JSON file
        used_encoding = "unknown"
        error_log = []

        for encoding in preferred_encodings + fallback_encodings:
            try:
                print(f"DEBUG: Trying to read JSON with encoding: {encoding}")
                with open(json_path_in_progress, "r", encoding=encoding, errors='strict') as f:
                    raw_content_read_from_json = f.read() # Capture the raw content here
                    sanitized_raw_content = sanitize_patch_json_text(raw_content_read_from_json)
                    patch_data = json.loads(sanitized_raw_content) # Load from the sanitized raw content


                if isinstance(patch_data, list):
                    if patch_data:
                        print(f"⚠️ Patch data loaded as a list. Taking the first element as the actual patch data from {json_path_in_progress}.")
                        patch_data = patch_data[0]
                    else:
                        raise json.JSONDecodeError("JSON content is an empty list.", raw_content_read_from_json, 0) # Use raw_content_read_from_json for error context
                patch_data = normalize_patch_data(patch_data)
                used_encoding = encoding
                print(f"✅ Successfully read JSON with {encoding} from {json_path_in_progress}")
                break
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                error_log.append(f"[{encoding}] Failed: {e}")
                patch_data = None
            except Exception as e:
                error_log.append(f"[{encoding}] Unexpected error reading/decoding: {e}")
                patch_data = None

        if patch_data is None:
            print(f"❌❌❌ FATAL: Could not read or decode patch file: {json_path_in_progress}")
            for err_msg in error_log:
                print(f"  - {err_msg}")
            # Log the problematic raw JSON content if parsing failed
            patch_applied_log_path = start_patch_log(os.path.basename(json_path_in_progress) + "_fatal_error")
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"FATAL: Unparsable Raw JSON Patch Request Content (File: {os.path.basename(json_path_in_progress)})",
                raw_content_read_from_json,
                os.path.basename(json_path_in_progress)
            )
            return {"status": "error_read_decode_fatal", "data": None}

        original_content_hash = hash_patch_content(patch_data)
        request_patch_id = patch_data.get("patch_id", f"unknown_req_id_{os.path.basename(json_path_in_progress)}")
        
        # Ensure log path is initialized before any checks that might log
        patch_applied_log_path = start_patch_log(request_patch_id) # Ensure this is available early for all subsequent logging

        # Log the raw JSON content as read before any deeper processing (good for initial debug)
        log_code_content_url_encoded(
            patch_applied_log_path,
            f"Raw JSON Patch Request Content (as read from file)",
            raw_content_read_from_json,
            os.path.basename(json_path_in_progress)
        )
        print(f"DEBUG: Patch ID: {request_patch_id}, Original Content Hash: {original_content_hash[:10]}...")

        if original_content_hash and is_patch_hash_applied(original_content_hash, REQUEST_HASH_LOG):
            patch_data["processing_status"] = "skipped_already_applied_by_hash"
            print(f"🚫 Patch request {request_patch_id} already applied (by hash).")
            return {"status": "skipped_already_applied", "data": patch_data}
        if is_patch_id_applied(request_patch_id, REQUEST_ID_LOG):
            patch_data["processing_status"] = "skipped_already_applied_by_id"
            print(f"🚫 Patch request {request_patch_id} already applied (by ID).")
            return {"status": "skipped_already_applied", "data": patch_data}

        if original_content_hash:
            log_patch_hash(original_content_hash, REQUEST_HASH_LOG)
        log_patch_id(request_patch_id, REQUEST_ID_LOG)

        print(f"🔄 Processing Patch Request (ID: {request_patch_id}) from {json_path_in_progress}")
        patch_data["patch_request_id_internal"] = request_patch_id
        patch_data["created_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        patch_data["read_encoding"] = used_encoding
        patch_data["processing_status"] = "processed_extracting"

        if "new_folders" in patch_data:
            print(f"DEBUG: Processing new_folders: {patch_data.get('new_folders')}")
            for folder_item in patch_data.get("new_folders", []):
                if isinstance(folder_item, str) and folder_item.strip():
                    folder_path = os.path.join(PROJECT_ROOT, folder_item.strip())
                    try:
                        os.makedirs(folder_path, exist_ok=True)
                        print(f"📁 Created or verified folder: {folder_path}")
                    except Exception as e_mkdir:
                        print(f"⚠️ Error creating folder {folder_path}: {e_mkdir}")
                else:
                    print(f"⚠️ Invalid folder path in new_folders: '{folder_item}'")

        affected_folders = set()
        changes_in_request = patch_data.get("changes", [])
        print(f"DEBUG: Found {len(changes_in_request)} changes in request.")
        if not changes_in_request:
            print(f"ℹ️ No 'changes' array found or it's empty in request '{request_patch_id}'. Nothing to extract.")
            patch_data["processing_status"] = "processed_no_changes_to_extract"
            return {"status": "processed_no_changes", "data": patch_data}

        valid_changes_extracted_count = 0
        for index, change_item in enumerate(changes_in_request):
            print(f"DEBUG: Processing change item #{index + 1}")
            if not isinstance(change_item, dict):
                print(f"⚠️ Skipping non-dict change item in {request_patch_id}: {change_item}")
                continue

            file_rel_path = change_item.get("file")
            if not file_rel_path or not isinstance(file_rel_path, str) or not file_rel_path.strip():
                print(f"⚠️ Skipping invalid file field in change: {change_item}")
                continue

            abs_path = os.path.abspath(os.path.join(PROJECT_ROOT, file_rel_path.strip()))
            abs_project_root = os.path.abspath(PROJECT_ROOT)
            print(f"DEBUG: Change file: {file_rel_path}, Absolute path: {abs_path}")


            if not abs_path.startswith(abs_project_root):
                print(f"❌ SECURITY ALERT: '{abs_path}' is outside the project root.")
                continue

            mod_type = change_item.get("modification_type", determine_modification_type(abs_path))
            print(f"DEBUG: Detected modification type for {file_rel_path}: {mod_type}")

            is_valid = False
            if mod_type == "update":
                new_code = change_item.get("new_code")
                diff_content = change_item.get("diff_content")

                # Sanitize string fields before writing to disk
                if isinstance(new_code, str):
                    new_code = sanitize_patch_json_text(new_code)
                    change_item["new_code"] = new_code
                    # Log original new_code as received in JSON
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Original JSON New Code Content (File: {file_rel_path})",
                        new_code, # Use the sanitized version for logging
                        file_rel_path
                    )

                if isinstance(diff_content, str):
                    diff_content = sanitize_patch_json_text(diff_content)
                    change_item["diff_content"] = diff_content
                    # Log original diff_content as received in JSON
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Original JSON Diff Content (File: {file_rel_path})",
                        diff_content, # Use the sanitized version for logging
                        file_rel_path
                    )
            
                is_valid = isinstance(new_code, str) or isinstance(diff_content, str)
                print(f"DEBUG: Update change - new_code present: {isinstance(new_code,str)}, diff_content present: {isinstance(diff_content,str)}")
            elif mod_type == "create":
                new_code = change_item.get("new_code")
                is_valid = isinstance(new_code, str) and new_code.strip()
                print(f"DEBUG: Create change - new_code present and stripped: {is_valid}")
                if "diff_content" in change_item:
                    print(f"⚠️ Warning: 'diff_content' ignored for create operation on '{file_rel_path}'")
                
                # Log new_code for create operations
                if isinstance(new_code, str):
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Original JSON New Code Content (File: {file_rel_path})",
                        new_code,
                        file_rel_path
                    )

            elif mod_type == "delete":
                is_valid = True
                print(f"DEBUG: Delete change - valid.")
            else:
                print(f"❌ Unsupported modification_type: {mod_type}")
            
            if not is_valid:
                print(f"❌ Invalid content for file '{file_rel_path}' (type: {mod_type})")
                continue

            affected_folders.add(os.path.dirname(abs_path))
            change_item["modification_type"] = mod_type
            change_item["parent_patch_request_id"] = request_patch_id

            patch_folder = get_patch_folder(abs_path)
            json_patch_filename = get_next_patch_number(patch_folder)
            json_patch_path = os.path.join(patch_folder, json_patch_filename)

            try:
                with open(json_patch_path, "w", encoding="utf-8") as f:
                    json.dump(change_item, f, indent=4)
                NEW_PATCHES.append(json_patch_path)
                print(f"  ✅ Extracted JSON Patch: {json_patch_path}")
                valid_changes_extracted_count += 1
            except Exception as e:
                print(f"❌ Failed to write JSON patch file '{json_patch_path}': {e}")
                continue

            if mod_type == "update" and isinstance(change_item.get("diff_content"), str):
                try:
                    diff_filename = f"{request_patch_id}_{index:03d}_{os.path.basename(file_rel_path)}.diff"
                    diff_path = os.path.join(PURE_DIFF_STAGING_FOLDER, diff_filename)

                    # Apply normalization from inflate_and_clean_patch here
                    pure_diff_content_raw = change_item["diff_content"]
                    pure_diff_content_cleaned = normalize_indentation_whitespace(pure_diff_content_raw)
                    pure_diff_content_cleaned = clean_trailing_whitespace(pure_diff_content_cleaned)
                    # Log the pure diff content before writing to file
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Generated Pure Diff Content (Pre-Staged)",
                        pure_diff_content_cleaned,
                        diff_path # Log path to the diff file itself
                    )

                    with open(diff_path, "w", encoding="utf-8", newline='\n') as df:
                        df.write(pure_diff_content_cleaned)
                    PURE_DIFF_FILES_TO_APPLY.append(diff_path)

                    # ✅ Update change_item and re-save JSON patch
                    change_item["__pure_diff_filepath"] = diff_path
                    save_patch_data_if_changed(json_patch_path, change_item)

                    print(f"  🧩 Generated Pure Diff: {diff_path}")
                except Exception as e:
                    print(f"❌ Failed to write .diff file '{diff_path}': {e}")
                    pass


        if valid_changes_extracted_count == 0:
            print(f"⚠️ No valid patches were extracted from '{request_patch_id}'")
            patch_data["processing_status"] = "processed_no_valid_changes_extracted"
            return {"status": "processed_no_valid_changes", "data": patch_data}

        patch_data["affected_folders_runtime"] = list(affected_folders)
        print(f"DEBUG: Affected folders for request: {patch_data['affected_folders_runtime']}")
        return {"status": "processed_extracted", "data": patch_data}


    def _apply_generic_text_patch(file_path: str, new_content: str) -> Tuple[bool, Optional[str]]:
        """
        Cleans raw string content and writes it to a file. This is the central
        point for all file-writing operations to ensure content is valid.
        """
        print(f"DEBUG: Entering _apply_generic_text_patch for {file_path}. Content length: {len(new_content) if isinstance(new_content, str) else 'N/A'}")
        
        # Start a log specifically for this generic patch operation
        # Using a timestamp to ensure uniqueness for the log file
        operation_log_id = f"generic_patch_{os.path.basename(file_path)}_{datetime.datetime.now().strftime('%H%M%S_%f')}"
        patch_applied_log_path = start_patch_log(operation_log_id)

        if not isinstance(new_content, str):
            error_msg = f"Invalid 'new_content' (not a string) for generic text patch."
            append_patch_log(patch_applied_log_path, "Input Error", error_msg)
            return False, error_msg
            
        try:
            # Log the raw new_content input to this function
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Generic Patch Input (Raw new_content)",
                new_content,
                file_path
            )

            # --- START: CENTRALIZED CLEANING LOGIC ---
            # 1. First, unwrap if it's a double-quoted string from a JSON value.
            normalized_new_content = unwrap_stringified_code(new_content)
            print(f"DEBUG: After unwrap_stringified_code. Content length: {len(normalized_new_content)}")

            # 2. Sanitize for other invisible characters like zero-width spaces.
            normalized_new_content = sanitize_string(normalized_new_content)
            print(f"DEBUG: After sanitize_string. Content length: {len(normalized_new_content)}")

            # 3. Remove Byte Order Mark (BOM) if present at the beginning of the file.
            if normalized_new_content.startswith('\ufeff'):
                normalized_new_content = normalized_new_content[1:]
                print(f"DEBUG: BOM removed. Content length: {len(normalized_new_content)}")
                
            # Log the content after internal cleaning steps
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Generic Patch Content (After unwrap and sanitize_string)", # Changed to reflect exact function names
                normalized_new_content,
                file_path
            )
            # --- END OF CLEANING LOGIC ---

            # Write the final, clean content to the file with standardized line endings.
            with open(file_path, "w", encoding="utf-8", newline='\n') as f:
                f.write(normalized_new_content)
            print(f"DEBUG: Content written to {file_path}.")
            
            # Verification step to ensure the write was successful.
            with open(file_path, "r", encoding="utf-8", errors="replace") as f_verify:
                written_content = f_verify.read()
            
            # Log the content that was actually written to the file and verified
            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Generic Patch Result (Content Written and Verified)",
                written_content,
                file_path
            )

            if normalized_new_content != written_content:
                error_msg = f"Content verification failed for '{file_path}'. Written content does not match expected."
                print(f"ERROR: {error_msg}")
                append_patch_log(patch_applied_log_path, "Content Verification Failed", error_msg)
                return False, error_msg

            print(f"DEBUG: _apply_generic_text_patch successful for {file_path}.")
            append_patch_log(patch_applied_log_path, "Patch Application Status", "Success")
            return True, None
        except Exception as e:
            error_msg = f"Exception in _apply_generic_text_patch for {file_path}: {e}"
            print(f"ERROR: {error_msg}")
            traceback.print_exc() # Print full traceback for debugging
            append_patch_log(patch_applied_log_path, "Error During Application", error_msg)
            return False, f"Error writing/verifying patch to {file_path}: {e}"


    def _apply_json_patch_content_and_validate(file_path: str, new_content: str) -> Tuple[bool, Optional[str]]:
        print(f"DEBUG: Entering _apply_json_patch_content_and_validate for {file_path}.")
        if not isinstance(new_content, str):
            return False, "New content for JSON patch is not a string."
            
        try:
            json.loads(new_content)
            print(f"DEBUG: New content is valid JSON.")
        except json.JSONDecodeError as e:
            return False, f"New content is not valid JSON: {e}"
        except Exception as e:
            return False, f"Unexpected error validating new JSON content: {e}"

        success, error_msg = _apply_generic_text_patch(file_path, new_content)
        if not success:
            print(f"DEBUG: _apply_generic_text_patch failed for JSON: {error_msg}")
            return False, error_msg
            
        print(f"  Validated and applied JSON patch to: {file_path}")
        return True, None

    def _apply_yaml_patch_content_and_validate(file_path: str, new_content: str) -> Tuple[bool, Optional[str]]:
        print(f"DEBUG: Entering _apply_yaml_patch_content_and_validate for {file_path}.")
        if not isinstance(new_content, str):
            return False, "New content for YAML patch is not a string."
            
        try:
            yaml.safe_load(new_content)
            print(f"DEBUG: New content is valid YAML.")
        except yaml.YAMLError as e:
            return False, f"New content is not valid YAML: {e}"
        except Exception as e:
            return False, f"Unexpected error validating new YAML content: {e}"

        success, error_msg = _apply_generic_text_patch(file_path, new_content)
        if not success:
            print(f"DEBUG: _apply_generic_text_patch failed for YAML: {error_msg}")
            return False, error_msg
            
        print(f"  Validated and applied YAML patch to: {file_path}")
        return True, None


    def apply_js_ast_patch(file_path: str, old_code: str, new_code_content: str, patch_filepath: str) -> Tuple[bool, Optional[str]]:
        """
        Applies a patch to a JavaScript file, then uses Prettier to both format
        and validate the syntax. The success of the Prettier command is used as
        the definitive check for valid syntax.
        """
        print(f"DEBUG: Entering apply_js_ast_patch for {file_path}.")
        if not isinstance(new_code_content, str):
            return False, "New code content for JS patch is not a string."

        try:
            # Step 1: Prepare the content and write it to the target file
            current_file_content = ""
            if os.path.exists(file_path) and os.path.isfile(file_path):
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    current_file_content = f.read()

            modified_content = new_code_content
            if old_code and isinstance(old_code, str) and old_code.strip():
                print(f"DEBUG: old_code snippet provided.")
                if old_code in current_file_content:
                    modified_content = current_file_content.replace(old_code, new_code_content, 1)
                    print(f"  Attempting string replacement for JS patch in {file_path}")
                else:
                    print(f"  ⚠️ Warning: 'old_code' snippet NOT FOUND in {file_path}. Applying 'new_code_content' as full file content.")
            
            success, error_msg = _apply_generic_text_patch(file_path, modified_content)
            if not success:
                print(f"DEBUG: _apply_generic_text_patch failed in apply_js_ast_patch: {error_msg}")
                return False, error_msg # Return early if initial write fails

            # Step 2: Use Prettier as the syntax validator and formatter.
            # If this subprocess call fails, we know the syntax is invalid.
            print(f"✨ Validating and formatting with Prettier: {os.path.basename(file_path)}")
            
            is_windows = sys.platform.startswith('win')
            npx_cmd = 'npx.cmd' if is_windows else 'npx'
            
            npx_executable = shutil.which(npx_cmd)
            if not npx_executable:
                # Fallback for finding npx in local node_modules
                try:
                    npm_bin_result = subprocess.run(['npm', 'bin'], cwd=FRONTEND_FOLDER, capture_output=True, text=True, check=True, shell=is_windows)
                    npm_bin_dir = npm_bin_result.stdout.strip()
                    npx_executable = os.path.join(npm_bin_dir, npx_cmd)
                    if not os.path.exists(npx_executable):
                        npx_executable = None
                except Exception:
                    npx_executable = None

            if not npx_executable:
                raise FileNotFoundError("Could not find 'npx' command. Ensure Node.js is installed and in your PATH.")

            command_to_run = [npx_executable, 'prettier', '--write', file_path]
            use_shell = is_windows
            print(f"DEBUG: Running Prettier via: {' '.join(command_to_run)}")
            
            prettier_result = subprocess.run(
                ' '.join(f'"{arg}"' for arg in command_to_run) if use_shell else command_to_run,
                cwd=FRONTEND_FOLDER,
                check=True,
                capture_output=True,
                text=True,
                shell=use_shell
            )

            if prettier_result.stdout:
                print("Prettier STDOUT:\n", prettier_result.stdout)
            if prettier_result.stderr:
                print("Prettier STDERR:\n", prettier_result.stderr)
            
            print(f"✅ Prettier validation and formatting completed successfully.")
            return True, None

        except subprocess.CalledProcessError as e:
            error_details = e.stderr if e.stderr else e.stdout
            error_message = f"JS syntax error in {os.path.basename(file_path)} (reported by Prettier): {error_details}"
            print(f"❌ {error_message}")

            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f_err:
                    broken_content = f_err.read()
                saved_artifact_path = save_malformed_artifact(file_path, broken_content, error_details, "js")
                return False, f"{error_message}. See artifact: {os.path.basename(saved_artifact_path) if saved_artifact_path else 'N/A'}"
            except Exception as artifact_err:
                print(f"⚠️ Could not save artifact after syntax error: {artifact_err}")
                return False, error_message
        
        except FileNotFoundError as e:
            error_message = f"Failed to run validator: {e}"
            print(f"❌ {error_message}")
            return False, error_message

        except Exception as e:
            return False, f"An unexpected error occurred during JS patch application for {file_path}: {type(e).__name__}: {e}"

        except (SyntaxError) as e:
            error_line = getattr(e, 'lineNumber', 'N/A')
            error_column = getattr(e, 'column', 'N/A')
            error_msg_text = getattr(e, 'message', str(e))
            error_message = f"JS syntax error in {os.path.basename(file_path)} at Line {error_line}, Column {error_column}: {error_msg_text}"
            
            print(f"❌ {error_message}")
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f_err:
                    broken_content = f_err.read()
                saved_artifact_path = save_malformed_artifact(file_path, broken_content, str(e), "js")
                return False, f"{error_message}. See artifact: {os.path.basename(saved_artifact_path) if saved_artifact_path else 'N/A'}"
            except Exception as artifact_err:
                print(f"⚠️ Could not save artifact after syntax error: {artifact_err}")
                return False, error_message
            
        except Exception as e:
            return False, f"Error applying JS patch to {file_path}: {type(e).__name__}: {e}"

    def apply_python_ast_patch(file_path: str, old_code: str, new_code_str: str, patch_filepath: str) -> Tuple[bool, Optional[str]]:
        print(f"DEBUG: Entering apply_python_ast_patch for {file_path}.")
        if not isinstance(new_code_str, str):
            return False, "New code content for Python patch is not a string."

        try:
            current_file_content = ""
            if os.path.exists(file_path) and os.path.isfile(file_path):
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    current_file_content = f.read()

            modified_content = new_code_str
            if old_code and isinstance(old_code, str) and old_code.strip():
                print(f"DEBUG: old_code snippet provided for Python patch.")
                if old_code in current_file_content:
                    modified_content = current_file_content.replace(old_code, new_code_str, 1)
                    print(f"  Attempting string replacement for Python patch in {file_path}")
                else:
                    print(f"  ⚠️ Warning: 'old_code' snippet NOT FOUND in {file_path}. Applying 'new_code_str' as full file content.")

            success, error_msg = _apply_generic_text_patch(file_path, modified_content)
            if not success:
                print(f"DEBUG: _apply_generic_text_patch failed in apply_python_ast_patch: {error_msg}")
                return False, error_msg

            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                final_content = f.read()
            ast.parse(final_content) # Attempt AST parsing for syntax validation
            print(f"DEBUG: Python AST parsing successful for {file_path}.")

            print(f"  Validated and applied Python patch to: {os.path.basename(file_path)}")
            return True, None

        except SyntaxError as e:
            error_message = f"Python syntax error in {file_path} at line {e.lineno}, offset {e.offset}: {e.msg}"
            print(f"❌ {error_message}")
            with open(file_path, "r", encoding="utf-8", errors="replace") as f_err:
                broken_content = f_err.read()
            saved_artifact_path = save_malformed_artifact(file_path, broken_content, str(e), "py")
            return False, f"{error_message}. See artifact: {os.path.basename(saved_artifact_path) if saved_artifact_path else 'N/A'}"

        except Exception as e:
            print(f"ERROR: Exception in apply_python_ast_patch for {file_path}: {e}")
            return False, f"Error applying Python patch to {file_path}: {type(e).__name__}: {e}"

    def apply_asp_patch(file_path: str, old_code: str, new_code_content: str, patch_filepath: str) -> Tuple[bool, Optional[str]]:
        """
        Applies a patch to an ASP file.
        Note: ASP (Active Server Pages) can contain VBScript or JScript,
        and there's no standard Python AST parser for these languages.
        This function performs simple string replacement.
        Full validation would require external ASP/VBScript/JScript interpreters/validators.
        """
        print(f"DEBUG: Entering apply_asp_patch for {file_path}.")
        if not isinstance(new_code_content, str):
            return False, "New code content for ASP patch is not a string."

        try:
            current_file_content = ""
            if os.path.exists(file_path) and os.path.isfile(file_path):
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    current_file_content = f.read()

            modified_content = new_code_content
            if old_code and isinstance(old_code, str) and old_code.strip():
                print(f"DEBUG: old_code snippet provided for ASP patch.")
                if old_code in current_file_content:
                    modified_content = current_file_content.replace(old_code, new_code_content, 1)
                    print(f"  Attempting string replacement for ASP patch in {file_path}")
                else:
                    print(f"  ⚠️ Warning: 'old_code' snippet NOT FOUND in {file_path}. Applying 'new_code_content' as full file content. This may lead to unintended consequences. Patch file: {os.path.basename(patch_filepath)}")
                    modified_content = new_code_content
            
            success, error_msg = _apply_generic_text_patch(file_path, modified_content)
            if not success:
                print(f"DEBUG: _apply_generic_text_patch failed in apply_asp_patch: {error_msg}")
                return False, error_msg

            print(f"  Applied ASP patch to: {file_path} (Note: No AST validation available for ASP, relying on string replacement).")
            return True, None

        except Exception as e:
            print(f"ERROR: Exception in apply_asp_patch for {file_path}: {e}")
            return False, f"Error applying ASP patch to {file_path}: {type(e).__name__}: {e}"


    def log_applied_patch(patch_filepath: str, success: bool, error_message: Optional[str], original_patch_data: dict):
        """
        Logs the result of applying an individual patch.
        This log is useful for auditing and debugging.
        """
        print(f"DEBUG: Entering log_applied_patch for {os.path.basename(patch_filepath)}. Success: {success}")
        log_entry = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "patch_file": os.path.basename(patch_filepath),
            "patch_id": original_patch_data.get("parent_patch_request_id", "N/A"),
            "file_applied_to": original_patch_data.get("file", "N/A"),
            "modification_type": original_patch_data.get("modification_type", "N/A"),
            "success": success,
            "error_message": error_message,
            "patch_hash": hash_patch_content(original_patch_data)
        }

        applied_patches_log = []
        if os.path.exists(PATCH_LOG_FILE):
            try:
                with open(PATCH_LOG_FILE, 'r', encoding='utf-8') as f:
                    applied_patches_log = json.load(f)
                if not isinstance(applied_patches_log, list):
                    print(f"⚠️ Warning: {PATCH_LOG_FILE} is corrupted or not a list. Reinitializing.")
                    applied_patches_log = []
            except json.JSONDecodeError:
                print(f"⚠️ Warning: {PATCH_LOG_FILE} is corrupted. Reinitializing.")
                applied_patches_log = []
            except Exception as e:
                print(f"⚠️ Error reading {PATCH_LOG_FILE}: {e}. Reinitializing.")
                applied_patches_log = []
                
        applied_patches_log.append(log_entry)

        try:
            with open(PATCH_LOG_FILE, 'w', encoding="utf-8") as f:
                json.dump(applied_patches_log, f, indent=4)
            print(f"📝 Patch application logged to {PATCH_LOG_FILE}")
        except Exception as e:
            print(f"❌ Error writing to patch log file {PATCH_LOG_FILE}: {e}")
            
    def _apply_unified_diff_patch(file_path: str, diff_content: str, patch_id: str) -> Tuple[bool, Optional[str]]:
        """
        Attempts to apply a unified diff patch to a file using multiple strategies (git apply, git apply -3, patch --fuzz).
        This function expects the diff content as a string.
        If all methods fail, it restores the original file from backup and runs diagnostics.
        """
        print(f"DEBUG: Entering _apply_unified_diff_patch (content-based) for {file_path}.")
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        patch_applied_log_path = start_patch_log(patch_id)
        temp_diff_file = None

        try:
            if not diff_content or not diff_content.strip():
                print(f"DEBUG: Diff content is empty in _apply_unified_diff_patch (content-based).")
                append_patch_log(patch_applied_log_path, "Unified Diff Content Status", "Diff content received is empty.")
                return False, "❌ Diff content is empty."

            cleaned_diff = normalize_indentation_whitespace(diff_content)
            cleaned_diff = clean_trailing_whitespace(cleaned_diff)
            print(f"DEBUG: Diff content cleaned for application. First 100 chars: {repr(cleaned_diff[:100])}")

            log_code_content_url_encoded(
                patch_applied_log_path,
                f"Cleaned Diff (the patch content actually used by git apply or patch)", # Label changed
                cleaned_diff,
                file_path
            )

            original_file_exists = os.path.exists(file_path) and os.path.isfile(file_path)
            if original_file_exists:
                print(f"DEBUG: Target file exists. Attempting to pre-clean its content for consistency.")
                try:
                    with open(file_path, "r", encoding="utf-8", errors="replace") as f_read_before_clean:
                        current_content_raw = f_read_before_clean.read()

                    # Log the current_content_raw before canonicalization
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Current Content (raw) of target file right before patching attempt", # Label changed
                        current_content_raw,
                        file_path
                    )

                    current_content_cleaned = normalize_indentation_whitespace(current_content_raw)
                    current_content_cleaned = clean_trailing_whitespace(current_content_cleaned)
                    # Log the current_content_cleaned (after canonicalization, before writing to disk)
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Current Content (cleaned) of target file right before patching attempt", # Label changed
                        current_content_cleaned,
                        file_path
                    )

                    if current_content_cleaned != current_content_raw:
                        print(f"🧹 Correcting non-standard whitespace/line endings in target file: {file_path}")
                        with open(file_path, "w", encoding="utf-8", newline='\n') as f_write_cleaned:
                            f_write_cleaned.write(current_content_cleaned)
                        print(f"DEBUG: Target file {file_path} written with cleaned content.")
                        log_code_content_url_encoded(
                            patch_applied_log_path,
                            f"Target File Content (Cleaned by _apply_unified_diff_patch, Written to Disk)",
                            current_content_cleaned,
                            file_path
                        )
                    else:
                        print(f"✅ Target file {file_path} already has normalized whitespace and LF line endings.")
                        log_code_content_url_encoded(
                            patch_applied_log_path,
                            f"Target File Content (Confirmed Clean, No Write by _apply_unified_diff_patch)",
                            current_content_cleaned,
                            file_path
                        )

                except Exception as e_pre_clean:
                    print(f"⚠️ Could not pre-clean target file {file_path}: {type(e_pre_clean).__name__}: {e_pre_clean}. Proceeding with best effort.")
                    append_patch_log(patch_applied_log_path, "Target File Pre-Cleaning Warning", f"Error: {e_pre_clean}")

            match_a_path = re.search(r"^--- (\S+)", cleaned_diff, re.MULTILINE)
            if not match_a_path:
                append_patch_log(patch_applied_log_path, "P-Level Determination Error", "Could not find original file path (--- ...) in diff header. Cannot determine p-level.")
                return False, "❌ Could not find original file path (--- ...) in diff header. Cannot determine p-level."

            diff_path_header = match_a_path.group(1).strip().replace("\\", "/")
            abs_file_path = os.path.abspath(file_path)
            rel_file_path_from_root = os.path.relpath(abs_file_path, PROJECT_ROOT).replace("\\", "/")

            p_level = 1
            diff_path_parts = Path(diff_path_header).parts
            rel_file_parts = Path(rel_file_path_from_root).parts

            for i in range(len(diff_path_parts) + 1):
                if len(rel_file_parts) >= len(diff_path_parts[i:]) and \
                rel_file_parts[-len(diff_path_parts[i:]):] == list(diff_path_parts[i:]):
                    p_level = i
                    break

            print(f"🧪 DEBUG: Calculated -p{p_level}")
            append_patch_log(patch_applied_log_path, "P-Level Calculation", f"Calculated -p{p_level}. Diff header: {diff_path_header}, Target relative: {rel_file_path_from_root}")

            with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n') as tmp:
                tmp.write(cleaned_diff)
                temp_diff_file = tmp.name
            print(f"DEBUG: Created temporary diff file for 'patch' command: {temp_diff_file}")
            append_patch_log(patch_applied_log_path, "Temporary Diff File Created (for patch command)", f"Path: {temp_diff_file}")

            patch_methods = [
                {
                    "name": "git apply (strict)",
                    "command": ["git", "apply", f'-p{p_level}', "--whitespace=fix", "--verbose", "-"],
                    "input_diff_via_stdin": True,
                },
                {
                    "name": "git apply (3-way merge)",
                    "command": ["git", "apply", "-3", f'-p{p_level}', "--whitespace=fix", "--verbose", "-"],
                    "input_diff_via_stdin": True,
                },
                {
                    "name": "patch (fuzz=3)",
                    "command": [r'C:\Program Files\Git\usr\bin\patch.exe', f'-p{p_level}', '--fuzz=3', '-i', str(temp_diff_file)],
                    "input_diff_via_stdin": False,
                },
            ]

            overall_success = False
            error_summary = ""
            backup_file_path = None

            if original_file_exists:
                try:
                    timestamp_backup = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
                    rel_file_path_for_backup = os.path.relpath(abs_file_path, PROJECT_ROOT).replace("\\", "/")
                    backup_folder_for_file = os.path.join(BACKUP_FOLDER, os.path.dirname(rel_file_path_for_backup))
                    os.makedirs(backup_folder_for_file, exist_ok=True)
                    backup_file_path = os.path.join(backup_folder_for_file, f"{Path(file_path).name}.{timestamp_backup}.bak")
                    shutil.copy2(file_path, backup_file_path)
                    print(f"DEBUG: Initial backup created: {backup_file_path}")
                    append_patch_log(patch_applied_log_path, "Initial File Backup", f"Backup created at: {backup_file_path}")
                except Exception as e:
                    print(f"ERROR: Failed to create initial backup for {file_path}: {e}")
                    append_patch_log(patch_applied_log_path, "Initial Backup Failed", str(e))

            for method in patch_methods:
                print(f"\nAttempting patch with method: {method['name']}")
                append_patch_log(patch_applied_log_path, f"Attempting Method: {method['name']}", f"Command: {' '.join(method['command'])}")

                current_target_file_content_before_attempt = ""
                if original_file_exists:
                    with open(file_path, "r", encoding="utf-8", errors="replace") as f_read_attempt:
                        current_target_file_content_before_attempt = f_read_attempt.read()
                    log_code_content_url_encoded(
                        patch_applied_log_path,
                        f"Target File Content (Before {method['name']} Attempt)",
                        current_target_file_content_before_attempt,
                        file_path
                    )

                cmd_to_run = list(method["command"])
                input_stream = cleaned_diff.encode('utf-8') if method.get("input_diff_via_stdin", False) else None

                print(f"DEBUG: Executing: {' '.join(cmd_to_run)} in CWD: {PROJECT_ROOT}")
                try:
                    result = subprocess.run(
                        cmd_to_run,
                        cwd=PROJECT_ROOT,
                        input=input_stream,
                        capture_output=True,
                        text=not method.get("input_diff_via_stdin", False),
                        check=False,
                        timeout=60
                    )

                    print(f"DEBUG: Method {method['name']} exited with code: {result.returncode}")
                    append_patch_log(patch_applied_log_path, f"{method['name']} Return Code", str(result.returncode))

                    stdout_decoded = result.stdout if isinstance(result.stdout, str) else result.stdout.decode('utf-8', errors='replace')
                    stderr_decoded = result.stderr if isinstance(result.stderr, str) else result.stderr.decode('utf-8', errors='replace')

                    if stdout_decoded:
                        append_patch_log(patch_applied_log_path, f"{method['name']} STDOUT", stdout_decoded)
                    if stderr_decoded:
                        append_patch_log(patch_applied_log_path, f"{method['name']} STDERR", stderr_decoded)

                    if result.returncode == 0:
                        overall_success = True
                        print(f"✅ Patch successfully applied with {method['name']} to {file_path}.")
                        with open(file_path, "r", encoding="utf-8", errors="replace") as f_after_apply:
                            content_after_apply = f_after_apply.read()
                        # Log the content of the target file (file_path) immediately after a successful patch application.
                        log_code_content_url_encoded(
                            patch_applied_log_path,
                            f"Content of target file (file_path) immediately after a successful patch application", # Label changed
                            content_after_apply,
                            file_path
                        )
                        append_patch_log(patch_applied_log_path, "Result", f"✅ Patch succeeded using {method['name']}")
                        break
                    else:
                        print(f"❌ Patch failed with {method['name']}.")
                        error_summary += f"Method '{method['name']}' failed.\n"
                        if os.path.exists(file_path):
                            with open(file_path, "r", encoding="utf-8", errors="replace") as f_after_fail:
                                content_after_fail = f_after_fail.read()
                            log_code_content_url_encoded(
                                patch_applied_log_path,
                                f"Target File Content (AFTER FAILED Patch Application with {method['name']})",
                                content_after_fail,
                                file_path
                            )

                        if backup_file_path and os.path.exists(backup_file_path):
                            print(f"DEBUG: Restoring {file_path} from backup: {backup_file_path}")
                            shutil.copy2(backup_file_path, file_path)
                            append_patch_log(patch_applied_log_path, f"Restore After {method['name']} Failure", "File restored from backup.")
                        else:
                            append_patch_log(patch_applied_log_path, f"Restore After {method['name']} Failure", "No backup available to restore.")

                except FileNotFoundError as fnf_e:
                    append_patch_log(patch_applied_log_path, f"{method['name']} Command Not Found", str(fnf_e))
                    error_summary += f"Command '{method['command'][0]}' for '{method['name']}' not found.\n"
                except subprocess.TimeoutExpired:
                    append_patch_log(patch_applied_log_path, f"{method['name']} Timeout", "Command timed out.")
                    error_summary += f"Method '{method['name']}' timed out.\n"
                except Exception as e_run:
                    append_patch_log(patch_applied_log_path, f"{method['name']} Exception", str(e_run))
                    error_summary += f"Unexpected error with '{method['name']}': {type(e_run).__name__}: {e_run}\n"

            if not overall_success:
                print("🔴 All patching methods failed.")
                append_patch_log(patch_applied_log_path, "Final Outcome", "❌ All patch methods failed.")
                return False, f"All patching attempts failed. Summary:\n{error_summary.strip()}"

            return True, None

        except Exception as e_main_outer:
            print(f"ERROR: Unexpected error in _apply_unified_diff_patch: {e_main_outer}")
            traceback.print_exc()
            append_patch_log(patch_applied_log_path, "Critical Error in _apply_unified_diff_patch", f"Unexpected error: {e_main_outer}")
            return False, f"Unexpected error during unified diff patch: {e_main_outer}"

        finally:
            if temp_diff_file and os.path.exists(temp_diff_file):
                try:
                    os.remove(temp_diff_file)
                    print(f"DEBUG: Removed temporary diff file: {temp_diff_file}")
                except Exception as e_cleanup:
                    print(f"WARNING: Error during temporary diff file cleanup: {e_cleanup}")
                    append_patch_log(patch_applied_log_path, "Temporary File Cleanup Warning", f"Error removing {temp_diff_file}: {e_cleanup}")




    def _apply_unified_diff_patch_from_file(file_path: str, diff_filepath: str, patch_id: str) -> Tuple[bool, Optional[str]]:
        """
        Wrapper around _apply_unified_diff_patch to support reading patch diff content from a file path.
        """
        print(f"DEBUG: Entering _apply_unified_diff_patch_from_file for {file_path}, using diff file: {diff_filepath}.")
        
        if not os.path.exists(diff_filepath) or not os.path.isfile(diff_filepath) or os.path.getsize(diff_filepath) == 0:
            return False, f"❌ Diff file does not exist or is empty: {diff_filepath}"
            
        try:
            with open(diff_filepath, "r", encoding="utf-8", errors='replace') as f:
                diff_content_str = f.read()
            return _apply_unified_diff_patch(file_path, diff_content_str, patch_id)
        except Exception as e:
            return False, f"❌ Failed to read or apply diff from file {diff_filepath}: {e}"

    #    --- The requested apply_patch method with integrated fixes ---
    def apply_patch(patch_filepath_to_apply: str, patch_data: dict) -> Tuple[bool, Optional[str]]:
        """
        Reads an individual patch file, validates its contents, and orchestrates the
        application of the patch to the target file in the codebase.
        Prioritizes using a pure .diff file (if available), then falls back to diff_content from JSON,
        and finally to new_code full replacement.
        """
        print(f"\n✨ Attempting to apply patch: {os.path.basename(patch_filepath_to_apply)}")
        print(f"DEBUG: Entering apply_patch for {os.path.basename(patch_filepath_to_apply)}")

        # Start a dedicated log for this apply_patch call
        # Use a unique ID based on the patch file and timestamp for this specific apply_patch execution
        apply_patch_log_id = f"apply_patch_run_{os.path.basename(patch_filepath_to_apply)}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        apply_patch_log_path = start_patch_log(apply_patch_log_id, base_dir="apply_patch_logs")
        print(f"DEBUG: Detailed apply_patch log started at: {apply_patch_log_path}")

        # Log initial inputs for debugging
        log_code_content_url_encoded(
            apply_patch_log_path,
            "apply_patch: Input patch_filepath_to_apply",
            patch_filepath_to_apply,
            "N/A"
        )
        log_code_content_url_encoded(
            apply_patch_log_path,
            "apply_patch: Input patch_data (JSON dump)",
            json.dumps(patch_data, indent=2),
            "N/A"
        )

        temp_diff_file_for_cleanup = None # Initialize here to ensure it's in scope for finally block

        try:
            if not PROJECT_ROOT or not os.path.isdir(PROJECT_ROOT):
                error_msg = f"PROJECT_ROOT '{PROJECT_ROOT}' is invalid. Cannot apply patch."
                print(f"❌ CRITICAL ERROR: {error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Invalid PROJECT_ROOT", error_msg)
                return False, error_msg

            if not os.path.exists(patch_filepath_to_apply) or not os.path.isfile(patch_filepath_to_apply) or os.path.getsize(patch_filepath_to_apply) == 0:
                error_msg = f"Patch file is empty, non-existent, or not a file: {patch_filepath_to_apply}"
                print(f"    ❌ ERROR: {error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Invalid Patch File", error_msg)
                return False, error_msg

            change_data = patch_data
            target_file_rel = change_data.get("file")
            print(f"DEBUG: Target file relative path from patch data: {target_file_rel}")
            log_code_content_url_encoded(apply_patch_log_path, "Target File Relative Path", target_file_rel or "N/A")

            if not target_file_rel or not isinstance(target_file_rel, str) or not target_file_rel.strip():
                error_msg = f"Missing, empty or invalid 'file' field in patch: {patch_filepath_to_apply}. Data: {change_data.get('file')}"
                print(f"    ❌ PATCH DATA ERROR: {error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Invalid 'file' field in patch_data", error_msg)
                return False, error_msg

            new_code_raw = change_data.get("new_code")
            diff_content = change_data.get("diff_content")
            parent_patch_id = change_data.get("parent_patch_request_id", "N/A")
            
            # Fallback values for regeneration
            old_snippet_for_regen = change_data.get("old_code_snippet")
            new_code_for_regen = new_code_raw

            log_code_content_url_encoded(apply_patch_log_path, "Patch Data Details (new_code_raw, diff_content, old_code_snippet)",
                f"new_code_raw present: {new_code_raw is not None and new_code_raw.strip() != ''}\n"
                f"diff_content present: {diff_content is not None and diff_content.strip() != ''}\n"
                f"old_code_snippet present: {old_snippet_for_regen is not None and old_snippet_for_regen.strip() != ''}"
            )

            # Derive from diff if not provided
            if (not old_snippet_for_regen or not new_code_for_regen) and diff_content:
                print("DEBUG: Attempting to extract old/new code from multi-hunk diff for regeneration fallback...")
                log_code_content_url_encoded(apply_patch_log_path, "Snippet Derivation", "Attempting to extract old/new code from diff_content.")
                derived_content = _extract_hunk_contents_from_diff(diff_content)

                if derived_content is not None and len(derived_content) == 2:
                    derived_old, derived_new = derived_content
                    if derived_old:
                        old_snippet_for_regen = derived_old
                        print(f"DEBUG: Extracted old_code_snippet from diff (lines: {len(derived_old.splitlines())})")
                        log_code_content_url_encoded(apply_patch_log_path, "Derived Old Snippet", derived_old)
                    else:
                        print("⚠️ WARNING: Failed to extract old_code_snippet from diff.")
                        log_code_content_url_encoded(apply_patch_log_path, "Derived Old Snippet", "Failed to extract.")

                    if derived_new:
                        new_code_for_regen = derived_new
                        print(f"DEBUG: Extracted new_code from diff (lines: {len(derived_new.splitlines())})")
                        log_code_content_url_encoded(apply_patch_log_path, "Derived New Code", derived_new)
                    else:
                        print("⚠️ WARNING: Failed to extract new_code from diff.")
                        log_code_content_url_encoded(apply_patch_log_path, "Derived New Code", "Failed to extract.")
                else:
                    print("⚠️ WARNING: _extract_hunk_contents_from_diff returned invalid or empty content. Skipping snippet derivation from diff.")
                    log_code_content_url_encoded(apply_patch_log_path, "Snippet Derivation", "_extract_hunk_contents_from_diff returned invalid/empty content.")


            full_target_file_path_abs = os.path.join(PROJECT_ROOT, target_file_rel.strip())
            mod_type = change_data.get("modification_type", determine_modification_type(full_target_file_path_abs))
            print(f"DEBUG: Actual modification type: {mod_type}")
            log_code_content_url_encoded(apply_patch_log_path, "Determined Modification Type", mod_type)

            # --- Git pre-check for updates using unified diff ---
            if mod_type == "update":
                abs_target_file_path = os.path.abspath(full_target_file_path_abs)
                rel_target_file_path = os.path.relpath(abs_target_file_path, PROJECT_ROOT).replace("\\", "/")
                print(f"DEBUG: Running Git pre-check for update type: {rel_target_file_path}")
                log_code_content_url_encoded(apply_patch_log_path, "Git Pre-Check", f"Starting Git pre-check for: {rel_target_file_path}")

                try:
                    git_checkout_result = subprocess.run(['git', 'checkout', '--', rel_target_file_path],
                                     cwd=PROJECT_ROOT, check=True, capture_output=True, text=True, timeout=10)
                    print(f"✅ Verified & refreshed file state for Git apply: {rel_target_file_path}")
                    log_code_content_url_encoded(apply_patch_log_path, "Git Pre-Check Result", "Success: File state refreshed.")
                    log_code_content_url_encoded(apply_patch_log_path, "Git Checkout STDOUT", git_checkout_result.stdout)
                    log_code_content_url_encoded(apply_patch_log_path, "Git Checkout STDERR", git_checkout_result.stderr)

                except subprocess.CalledProcessError as e:
                    error_msg_git = (
                        f"❌ Git state issue for '{rel_target_file_path}' before patching.\n"
                        f"STDOUT: {e.stdout}\nSTDERR: {e.stderr}"
                    )
                    print(f"🔴 {error_msg_git}")
                    log_code_content_url_encoded(apply_patch_log_path, "Git Pre-Check Error", error_msg_git)
                    return False, error_msg_git
                except FileNotFoundError:
                    print("❌ Git command not found during pre-patch state check.")
                    error_msg_git = "Git command not found. Ensure Git is installed and in PATH."
                    log_code_content_url_encoded(apply_patch_log_path, "Git Command Not Found", error_msg_git)
                    return False, error_msg_git
                except Exception as e:
                    print(f"❌ Unexpected Git pre-check error: {type(e).__name__}: {e}")
                    error_msg_git = f"Git pre-check error: {type(e).__name__}: {e}"
                    log_code_content_url_encoded(apply_patch_log_path, "Git Pre-Check Error", error_msg_git)
                    return False, error_msg_git

                if os.path.exists(full_target_file_path_abs):
                    try:
                        if os.path.getsize(full_target_file_path_abs) == 0:
                            error_msg = f"Target file for update is EMPTY: {full_target_file_path_abs}. Skipping patch."
                            print(f"⚠️ {error_msg}")
                            log_code_content_url_encoded(apply_patch_log_path, "Warning: Empty Target File", error_msg)
                            return False, error_msg
                    except OSError as e:
                        print(f"⚠️ File size check failed: {e}. Proceeding anyway.")
                        log_code_content_url_encoded(apply_patch_log_path, "Warning: File Size Check Failed", f"Error: {e}. Proceeding.")


            # NEW CRITICAL STEP: Ensure file is tracked by Git and clean.
            print(f"DEBUG: Calling _ensure_file_tracked_and_clean for {os.path.basename(full_target_file_path_abs)}")
            log_code_content_url_encoded(apply_patch_log_path, "File Tracking & Cleaning", "Calling _ensure_file_tracked_and_clean.")
            tracking_success, tracking_error_msg = _ensure_file_tracked_and_clean(full_target_file_path_abs)
            if not tracking_success:
                print(f"❌ Patch application aborted due to Git tracking/cleanup issue for {os.path.basename(full_target_file_path_abs)}: {tracking_error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Git Tracking/Cleanup Aborted", tracking_error_msg)
                return False, tracking_error_msg
            
            
            target_dir = os.path.dirname(full_target_file_path_abs)
            try:
                os.makedirs(target_dir, exist_ok=True)
                print(f"    Ensured target directory exists: {target_dir}")
                log_code_content_url_encoded(apply_patch_log_path, "Directory Check", f"Ensured directory exists: {target_dir}")
            except Exception as e:
                error_msg = f"Failed to create directory '{target_dir}': {e}"
                print(f"❌ {error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Directory Creation Failed", error_msg)
                return False, error_msg

            if mod_type == "create":
                print(f"DEBUG: Handling 'create' modification type.")
                log_code_content_url_encoded(apply_patch_log_path, "Modification Type Handling", "Type: create")
                if os.path.exists(full_target_file_path_abs) and os.path.getsize(full_target_file_path_abs) > 0:
                    print(f"    ⚠️ Warning: 'create' will overwrite existing file: {full_target_file_path_abs}")
                    log_code_content_url_encoded(apply_patch_log_path, "Warning: Overwriting Existing File", full_target_file_path_abs)
                if diff_content:
                    print(f"    ℹ️ Ignoring 'diff_content' for 'create'. Using 'new_code' instead.")
                    log_code_content_url_encoded(apply_patch_log_path, "Info: Ignoring diff_content for create", "Using new_code.")

                if not isinstance(new_code_raw, str) or not new_code_raw.strip():
                    error_msg = f"Invalid or missing 'new_code' for create patch: {patch_filepath_to_apply}"
                    print(f"❌ {error_msg}")
                    log_code_content_url_encoded(apply_patch_log_path, "Error: Invalid new_code for create", error_msg)
                    return False, error_msg

                patch_success, error_msg = _apply_generic_text_patch(full_target_file_path_abs, new_code_raw)
                if patch_success:
                    print(f"✅ Created or replaced file: {full_target_file_path_abs}")
                    log_code_content_url_encoded(apply_patch_log_path, "Result: Create/Replace", "Success")
                else:
                    print(f"🔴 Failed to apply 'create' patch: {error_msg}")
                    log_code_content_url_encoded(apply_patch_log_path, "Result: Create/Replace", f"Failed: {error_msg}")
                return patch_success, error_msg

            elif mod_type == "update":
                print(f"DEBUG: Handling 'update' modification type.")
                log_code_content_url_encoded(apply_patch_log_path, "Modification Type Handling", "Type: update")
                
                diff_file_path_to_use_for_apply = None
                # temp_diff_file_for_cleanup is initialized outside for finally block scope

                # Priority 1: Use the pre-staged pure diff file, whose path should be in change_data
                pure_diff_path_from_change_data = change_data.get("__pure_diff_filepath")

                if pure_diff_path_from_change_data and os.path.exists(pure_diff_path_from_change_data) and \
                os.path.isfile(pure_diff_path_from_change_data) and os.path.getsize(pure_diff_path_from_change_data) > 0:
                    diff_file_path_to_use_for_apply = pure_diff_path_from_change_data
                    print(f"    ⚡ Found and using pre-staged pure diff file: {diff_file_path_to_use_for_apply}")
                    log_code_content_url_encoded(apply_patch_log_path, "Diff Source Selection", f"Using pre-staged diff: {diff_file_path_to_use_for_apply}")
                elif diff_content and isinstance(diff_content, str) and diff_content.strip():
                    print("    ⚠️ No pre-staged pure diff file found or it was invalid. Creating a temporary diff file from diff_content.")
                    log_code_content_url_encoded(apply_patch_log_path, "Diff Source Selection", "Creating temporary diff from diff_content.")
                    # If no pre-staged file, create one on the fly from diff_content
                    try:
                        temp_content_from_json = normalize_indentation_whitespace(diff_content)
                        temp_content_from_json = clean_trailing_whitespace(temp_content_from_json)

                        with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', newline='\n', suffix=".tmp.diff", dir=PURE_DIFF_STAGING_FOLDER) as tmp_f:
                            tmp_f.write(temp_content_from_json)
                            diff_file_path_to_use_for_apply = tmp_f.name
                        temp_diff_file_for_cleanup = diff_file_path_to_use_for_apply # Mark for cleanup later
                        print(f"DEBUG: Created on-the-fly temporary pure diff file: {diff_file_path_to_use_for_apply}")
                        log_code_content_url_encoded(apply_patch_log_path, "Temporary Diff File Creation", f"Path: {diff_file_path_to_use_for_apply}")
                        
                        if not sanitize_patch_file(diff_file_path_to_use_for_apply):
                            error_msg = f"On-the-fly generated diff file failed sanitation: {diff_file_path_to_use_for_apply}"
                            log_code_content_url_encoded(apply_patch_log_path, "Error: Temporary Diff Sanitation Failed", error_msg)
                            return False, error_msg

                    except Exception as e_tmp_create:
                        print(f"❌ Failed to create on-the-fly temporary diff file from diff_content: {e_tmp_create}")
                        error_msg = f"Failed to create temporary diff file: {e_tmp_create}"
                        log_code_content_url_encoded(apply_patch_log_path, "Error: Temporary Diff Creation Failed", error_msg)
                        return False, error_msg
                else:
                    # This path will lead to the new_code_raw fallback if no diff is available
                    error_msg = f"No applicable diff content (pre-staged file or diff_content string) found for update patch: {patch_filepath_to_apply}. Falling back to new_code full replacement if available."
                    print(f"❌ {error_msg}")
                    log_code_content_url_encoded(apply_patch_log_path, "Warning: No Applicable Diff Content", error_msg)
                    diff_file_path_to_use_for_apply = None # Explicitly set to None to indicate no diff-based application
                    # No return here, to allow fallback to new_code_raw replacement



                # Only proceed with diff application if we have a diff file path established
                if diff_file_path_to_use_for_apply:
                    max_realign_and_apply_attempts = 2
                    current_diff_file_for_apply_attempt = diff_file_path_to_use_for_apply # This will be the path we iterate with
                    log_code_content_url_encoded(apply_patch_log_path, "Diff Application Strategy", f"Attempting diff application with: {current_diff_file_for_apply_attempt}")

                    ### NEW: Pre-validate before patching
                    is_misaligned, info = is_patch_hunk_misaligned(current_diff_file_for_apply_attempt, full_target_file_path_abs)
                    
                    # --- FIX: Update printing logic for info dictionary ---
                    if is_misaligned:
                        print(f"⚠️ Pre-image mismatch detected at line {info.get('hunk_start_line')} (pre-check phase)")
                        log_code_content_url_encoded(apply_patch_log_path, "Pre-Image Mismatch Detected", json.dumps(info, indent=2))
                        
                        # Check if 'expected_normalized_plain' exists before printing
                        if 'expected_normalized_plain' in info:
                            print("🔍 Expected (from patch):")
                            for line in info["expected_normalized_plain"]: # FIX: Use correct key
                                print(f"    {line}")
                        else:
                            print("🔍 Expected (from patch): <Not available in info dict>")

                        if 'actual_normalized_plain' in info:
                            print("🔍 Actual (from file):")
                            for line in info["actual_normalized_plain"]: # FIX: Use correct key
                                print(f"    {line}")
                        else:
                            print("🔍 Actual (from file): <Not available in info dict>")

                        print("⏳ Preemptively attempting to regenerate patch before apply...")
                        log_code_content_url_encoded(apply_patch_log_path, "Patch Regeneration", "Attempting regeneration due to pre-image mismatch.")

                        try:
                            git_add_result_regen = subprocess.run(["git", "add", full_target_file_path_abs], cwd=PROJECT_ROOT, check=True, capture_output=True, text=True)
                            print(f"✅ Staged file before regeneration: {full_target_file_path_abs}")
                            log_code_content_url_encoded(apply_patch_log_path, "Git Staging for Regeneration", "Success")
                            log_code_content_url_encoded(apply_patch_log_path, "Git Add STDOUT (Regen)", git_add_result_regen.stdout)
                            log_code_content_url_encoded(apply_patch_log_path, "Git Add STDERR (Regen)", git_add_result_regen.stderr)
                        except subprocess.CalledProcessError as e:
                            print(f"❌ Failed to stage file {full_target_file_path_abs} before regeneration: {e}")
                            error_msg = f"Could not stage file for regeneration: {e.stderr}"
                            log_code_content_url_encoded(apply_patch_log_path, "Error: Git Staging for Regeneration Failed", error_msg)
                            return False, error_msg

                        # Read the current content of the diff file used for the mismatch detection,
                        # as this is the "original" for the regeneration process.
                        try:
                            with open(current_diff_file_for_apply_attempt, "r", encoding="utf-8") as f_read_orig_diff:
                                original_diff_content_for_regeneration = f_read_orig_diff.read()
                            log_code_content_url_encoded(apply_patch_log_path, "Original Diff Content for Regeneration", original_diff_content_for_regeneration)
                        except Exception as e_read_orig_diff:
                            error_msg = f"Could not read original diff content from {current_diff_file_for_apply_attempt} for regeneration: {e_read_orig_diff}"
                            log_code_content_url_encoded(apply_patch_log_path, "Error: Reading Original Diff for Regeneration Failed", error_msg)
                            return False, error_msg

                        regenerated_diff_path = os.path.join(
                            PURE_DIFF_STAGING_FOLDER,
                            f"{parent_patch_id}_{os.path.basename(target_file_rel)}_prechecked_regenerated.diff"
                        )
                        log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Output Path", regenerated_diff_path)

                        try:
                            # try_regenerate_patch_if_misaligned returns True and the PATH to the new file on success
                            print("[BEFORE ALIGN] Old snippet:")
                            print(old_snippet_for_regen)

                            old_snippet_for_regen = align_snippet_indentation_to_file(old_snippet_for_regen, full_target_file_path_abs)

                            print("[AFTER ALIGN] Old snippet:")
                            print(old_snippet_for_regen)


                            rebuild_success, path_to_new_regenerated_diff_file = try_regenerate_patch_if_misaligned(
                                file_path=full_target_file_path_abs,
                                original_diff_content=original_diff_content_for_regeneration,
                                diff_output_path=regenerated_diff_path,
                                old_code_snippet=old_snippet_for_regen,
                                new_code=new_code_for_regen
                            )

                            if rebuild_success:
                                # --- VERIFICATION STEP 1: Print Path of Regenerated Diff ---
                                print(f"✅ Regenerated patch file is at: {path_to_new_regenerated_diff_file}")
                                log_code_content_url_encoded(apply_patch_log_path, "Regenerated Patch Success Path", path_to_new_regenerated_diff_file)
                                
                                # --- VERIFICATION STEP 2: Verify Regenerated Diff Content ---
                                try:
                                    with open(path_to_new_regenerated_diff_file, 'r', encoding='utf-8') as f_verify_regen:
                                        regenerated_content_check = f_verify_regen.read()
                                    log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Content Read for Verification", regenerated_content_check)

                                    if not regenerated_content_check.strip():
                                        print(f"❌ Regenerated patch file {path_to_new_regenerated_diff_file} is empty or only whitespace. Cannot use.")
                                        error_msg = "Regenerated patch file has no substantive content."
                                        log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Verification Failed", error_msg)
                                        return False, error_msg
                                    # Check for presence of diff markers to confirm actual changes
                                    if not ('+' in regenerated_content_check or '-' in regenerated_content_check):
                                        print(f"❌ Regenerated patch file {path_to_new_regenerated_diff_file} has no +/- lines. No actual changes detected.")
                                        error_msg = "Regenerated patch file does not contain actual changes (no +/- lines)."
                                        log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Verification Failed", error_msg)
                                        return False, error_msg
                                    print(f"✅ Regenerated patch file has content (length: {len(regenerated_content_check)}) and appears to contain changes.")
                                    log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Content Verified", f"Length: {len(regenerated_content_check)}")
                                    
                                except Exception as e_verify_regen:
                                    print(f"❌ Failed to read or verify regenerated patch file {path_to_new_regenerated_diff_file}: {e_verify_regen}")
                                    error_msg = f"Failed to verify regenerated patch content: {e_verify_regen}"
                                    log_code_content_url_encoded(apply_patch_log_path, "Error: Regenerated Diff Verification Failed", error_msg)
                                    return False, error_msg

                                # Sanitize headers and hunks of the new, regenerated file (if needed, already done by try_regenerate)
                                sanitize_diff_headers_and_hunks(
                                    path_to_new_regenerated_diff_file, # Pass the path
                                    full_target_file_path_abs,
                                    rel_target_file_path
                                )
                                print(f"🛠 Pre-check sanitation complete on regenerated diff: {path_to_new_regenerated_diff_file}")
                                log_code_content_url_encoded(apply_patch_log_path, "Regenerated Diff Sanitation", "Completed.")
                                
                                # NEW: Validate the regenerated patch against the current file on disk
                                # For regenerated patches, we skip the general indent normalization
                                is_regenerated_misaligned, regen_info = is_patch_hunk_misaligned(path_to_new_regenerated_diff_file, full_target_file_path_abs, skip_indent_normalization=True)
                                if is_regenerated_misaligned:
                                    print(f"🔴 CRITICAL: Regenerated patch still shows misalignment! This should not happen. {regen_info.get('reason', '')}")
                                    if 'expected_normalized_plain' in regen_info:
                                        print("🔍 Regenerated Patch's Expected:")
                                        for line in regen_info["expected_normalized_plain"]:
                                            print(f"    {line}")
                                    else:
                                        print("🔍 Regenerated Patch's Expected: <Not available in regen_info dict. See log for 'reason'>")

                                    if 'actual_normalized_plain' in regen_info:
                                        print("🔍 Actual File Content for Regenerated Patch:")
                                        for line in regen_info["actual_normalized_plain"]:
                                            print(f"    {line}")
                                    else:
                                        print("🔍 Actual File Content for Regenerated Patch: <Not available in regen_info dict. See log for 'reason'>")

                                    error_msg = f"Regenerated patch is still misaligned; internal error. Details: {json.dumps(regen_info, indent=2)}"
                                    log_code_content_url_encoded(apply_patch_log_path, "Critical: Regenerated Patch Mismatch Post-Generation", error_msg)
                                    return False, error_msg
                                else:
                                    print(f"✅ Regenerated patch successfully aligns with current file content.")
                                    log_code_content_url_encoded(apply_patch_log_path, "Regenerated Patch Alignment Check", "Success.")
                                
                                # --- VERIFICATION STEP 3: Ensure this is the file being applied ---
                                # By assigning it here, the loop below will use this specific path.
                                current_diff_file_for_apply_attempt = path_to_new_regenerated_diff_file
                                
                                # Update cleanup target if the original was a temporary file
                                if temp_diff_file_for_cleanup == diff_file_path_to_use_for_apply:
                                    temp_diff_file_for_cleanup = current_diff_file_for_apply_attempt
                                # If the original `diff_file_path_to_use_for_apply` was not a temp file (e.g., from `__pure_diff_filepath`),
                                # then `current_diff_file_for_apply_attempt` (the `regenerated_diff_path`) is a *new* temp file
                                # that needs to be tracked for cleanup.
                                elif temp_diff_file_for_cleanup is None:
                                    temp_diff_file_for_cleanup = current_diff_file_for_apply_attempt

                            else:
                                # If rebuild_success is False, `path_to_new_regenerated_diff_file` holds the error message.
                                error_msg = f"Failed to regenerate patch: {path_to_new_regenerated_diff_file}"
                                log_code_content_url_encoded(apply_patch_log_path, "Error: Patch Regeneration Failed", error_msg)
                                return False, error_msg

                        except Exception as e:
                            print(f"ERROR: Pre-check regeneration failed (after try_regenerate_patch_if_misaligned call): {e}")
                            traceback.print_exc(file=sys.stderr)
                            error_msg = f"Pre-check regeneration failed: {type(e).__name__}: {e}"
                            log_code_content_url_encoded(apply_patch_log_path, "Critical Error: Pre-check Regeneration Failed", error_msg + "\n" + traceback.format_exc())
                            return False, error_msg

                    for attempt_num in range(max_realign_and_apply_attempts):
                        print(f"\nDEBUG: --- Smart Patching Cycle Attempt #{attempt_num + 1} ---")
                        print(f"DEBUG: Applying diff from file: {current_diff_file_for_apply_attempt}") # VERIFICATION: Print this path
                        log_code_content_url_encoded(apply_patch_log_path, f"Unified Diff Apply Attempt #{attempt_num + 1}", f"Using diff file: {current_diff_file_for_apply_attempt}")
                        
                        # --- VERIFICATION STEP 4: This is the actual application using the determined file ---
                        patch_success, error_msg = _apply_unified_diff_patch_from_file(
                            full_target_file_path_abs,
                            current_diff_file_for_apply_attempt, # Pass the file PATH here
                            parent_patch_id
                        )
                        if patch_success:
                            print(f"✅ Patch applied successfully by one of the unified diff methods: {full_target_file_path_abs}")
                            log_code_content_url_encoded(apply_patch_log_path, "Unified Diff Apply Result", "Success")
                            return True, None # Successful diff application, return here.
                        else:
                            print(f"🔴 Unified diff patch failed on attempt #{attempt_num + 1}: {error_msg}")
                            log_code_content_url_encoded(apply_patch_log_path, "Unified Diff Apply Result", f"Failed: {error_msg}")
                            if attempt_num == max_realign_and_apply_attempts - 1:
                                return False, error_msg
                        
                    # If the loop finishes without a successful return (meaning all attempts failed),
                    # this indicates an issue.
                    error_msg = "All unified diff patching attempts failed without returning success."
                    log_code_content_url_encoded(apply_patch_log_path, "Unified Diff Apply Result", error_msg)
                    return False, error_msg
                
            # --- Fallback: use new_code_raw full replacement if no valid diff was found or all attempts failed ---
            # This block is correctly positioned to act as a general fallback.
            if isinstance(new_code_raw, str) and new_code_raw.strip():
                print(f"    ℹ️ No valid diff content found or unified diff patching failed. Falling back to new_code full replacement.")
                log_code_content_url_encoded(apply_patch_log_path, "Fallback Strategy", "Using new_code full replacement.")
                if os.path.exists(full_target_file_path_abs):
                    backup_file(full_target_file_path_abs) # This already has internal logging

                extension = os.path.splitext(full_target_file_path_abs)[1].lower()
                old_snippet = change_data.get("old_code_snippet", "")
                print(f"DEBUG: Attempting full replacement for extension: {extension}")
                log_code_content_url_encoded(apply_patch_log_path, "Full Replacement Attempt", f"Extension: {extension}")

                patch_success = False
                error_msg = None
                if extension == ".json":
                    patch_success, error_msg = _apply_json_patch_content_and_validate(full_target_file_path_abs, new_code_raw)
                elif extension in [".yml", ".yaml"]:
                    patch_success, error_msg = _apply_yaml_patch_content_and_validate(full_target_file_path_abs, new_code_raw)
                elif extension in [".js", ".jsx", ".ts", ".tsx"]:
                    patch_success, error_msg = apply_js_ast_patch(full_target_file_path_abs, old_snippet, new_code_raw, patch_filepath_to_apply)
                elif extension == ".py":
                    patch_success, error_msg = apply_python_ast_patch(full_target_file_path_abs, old_snippet, new_code_raw, patch_filepath_to_apply)
                elif extension in [".asp", ".asa", ".aspx", ".ascx", ".asmx", ".ashx"]:
                    patch_success, error_msg = apply_asp_patch(full_target_file_path_abs, old_snippet, new_code_raw, patch_filepath_to_apply)
                else:
                    patch_success, error_msg = _apply_generic_text_patch(full_target_file_path_abs, new_code_raw)

                if patch_success:
                    print(f"✅ Full replacement succeeded for: {full_target_file_path_abs}")
                    log_code_content_url_encoded(apply_patch_log_path, "Full Replacement Result", "Success")
                else:
                    print(f"🔴 Full replacement failed: {error_msg}")
                    log_code_content_url_encoded(apply_patch_log_path, "Full Replacement Result", f"Failed: {error_msg}")
                return patch_success, error_msg


            elif mod_type == "delete":
                print(f"DEBUG: Handling 'delete' modification type.")
                log_code_content_url_encoded(apply_patch_log_path, "Modification Type Handling", "Type: delete")
                if os.path.exists(full_target_file_path_abs):
                    backup_file(full_target_file_path_abs) # This already has internal logging
                    try:
                        os.remove(full_target_file_path_abs)
                        print(f"✅ Deleted file: {full_target_file_path_abs}")
                        log_code_content_url_encoded(apply_patch_log_path, "Delete Result", "Success")
                        return True, None
                    except Exception as e:
                        error_msg = f"Failed to delete file '{full_target_file_path_abs}': {e}"
                        print(f"❌ {error_msg}")
                        log_code_content_url_encoded(apply_patch_log_path, "Delete Result", f"Failed: {error_msg}")
                        return False, error_msg
                else:
                    print(f"ℹ️ File already absent: {full_target_file_path_abs}. Skipping delete.")
                    log_code_content_url_encoded(apply_patch_log_path, "Delete Result", "File already absent, skipping delete.")
                    return True, None

            else: # This 'else' catches truly unsupported modification types
                error_msg = f"Unsupported modification type '{mod_type}' in patch: {patch_filepath_to_apply}"
                print(f"❌ {error_msg}")
                log_code_content_url_encoded(apply_patch_log_path, "Error: Unsupported Modification Type", error_msg)
                return False, error_msg

        except Exception as e_apply_patch:
            # Catch-all for any unhandled exceptions within apply_patch
            error_msg = f"An unexpected error occurred within apply_patch for {os.path.basename(patch_filepath_to_apply)}: {type(e_apply_patch).__name__}: {e_apply_patch}"
            print(f"🔴 CRITICAL ERROR in apply_patch: {error_msg}")
            traceback.print_exc(file=sys.stderr) # Print full traceback to stderr (and comprehensive log)
            log_code_content_url_encoded(apply_patch_log_path, "Critical Error in apply_patch (Unhandled Exception)", error_msg + "\n" + traceback.format_exc())
            return False, error_msg # Ensure a tuple is always returned on error

        finally:
            # Final cleanup of temp_diff_file_for_cleanup
            if temp_diff_file_for_cleanup and os.path.exists(temp_diff_file_for_cleanup):
                try:
                    os.remove(temp_diff_file_for_cleanup)
                    print(f"DEBUG: Cleaned up temporary diff file created in apply_patch: {temp_diff_file_for_cleanup}")
                    log_code_content_url_encoded(apply_patch_log_path, "Cleanup", f"Removed temp diff file: {temp_diff_file_for_cleanup}")
                except Exception as e_cleanup:
                    print(f"WARNING: Failed to clean up temporary diff file {temp_diff_file_for_cleanup}: {e_cleanup}")
                    log_code_content_url_encoded(apply_patch_log_path, "Cleanup Warning", f"Failed to remove temp diff file {temp_diff_file_for_cleanup}: {e_cleanup}")


    def apply_new_patches():
        global NEW_PATCHES
        print(f"DEBUG: Entering apply_new_patches. {len(NEW_PATCHES)} patches to process.")
        if not NEW_PATCHES:
            print("✅ No new (extracted) patches to apply for the current request.")
            return True

        all_patches_in_current_request_succeeded = True
        successfully_applied_count = 0
        failed_patches_summary = []
        affected_folders_for_analysis = set()
        
        for individual_patch_path in NEW_PATCHES:
            # Removed the `if not all_patches_in_current_request_succeeded: break`
            # to ensure all patches are attempted, even if some fail.
            # This allows for a comprehensive summary of all successes/failures.

            print(f"\n--- Processing Individual Patch: {os.path.basename(individual_patch_path)} ---")
            patch_data_for_individual = {} # Initialize to an empty dictionary
            parent_request_id_for_patch = "unknown_req_id_from_file" # Default for logging if patch_data fails to load
            target_file_rel_path = None # Initialize outside the try block
            full_target_file_path_abs = None # Initialize here too

            try:
                print(f"DEBUG: Reading individual patch file: {individual_patch_path}")
                with open(individual_patch_path, "r", encoding="utf-8") as f:
                    raw_content = f.read()
                
                # --- NEW LOGGING POINT 1: Raw content after reading file ---
                current_patch_log_path = start_patch_log(f"process_individual_{os.path.basename(individual_patch_path)}_{datetime.datetime.now().strftime('%H%M%S_%f')}")
                
                print(f"DEBUG: Raw content read from {os.path.basename(individual_patch_path)} (length: {len(raw_content)}). First 100 chars: {repr(raw_content[:100])}")
                log_code_content_url_encoded(
                    current_patch_log_path, # Use the log path created just above
                    "Raw Content Read Before Sanitation",
                    raw_content,
                    os.path.basename(individual_patch_path)
                )

                if not raw_content.strip(): # Check for empty content after reading
                    error_msg_empty = f"Individual patch file is empty after reading: {os.path.basename(individual_patch_path)}"
                    print(f"❌ PRE-APPLICATION ERROR: {error_msg_empty}")
                    log_applied_patch(individual_patch_path, False, error_msg_empty, {})
                    failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_empty))
                    save_patch_error("unknown_req_id", individual_patch_path, error_msg_empty)
                    all_patches_in_current_request_succeeded = False
                    continue # Skip to the next patch

                sanitized_raw_content = sanitize_patch_json_text(raw_content)

                # --- NEW LOGGING POINT 2: Sanitized raw content before JSON load ---
                print(f"DEBUG: Sanitized raw content (length: {len(sanitized_raw_content)}). First 100 chars: {repr(sanitized_raw_content[:100])}")
                log_code_content_url_encoded(
                    current_patch_log_path, # Use the same log path
                    "Sanitized Raw Content Before JSON Load",
                    sanitized_raw_content,
                    os.path.basename(individual_patch_path)
                )

                patch_data_for_individual = json.loads(sanitized_raw_content) # Attempt to load JSON

                # --- NEW LOGGING POINT 3: Result of json.loads() ---
                print(f"DEBUG: After json.loads(). Type: {type(patch_data_for_individual)}. Is None: {patch_data_for_individual is None}")
                if patch_data_for_individual is None:
                    raise ValueError("json.loads returned None, indicating a major parsing issue or empty JSON string interpreted as None.")
                if isinstance(patch_data_for_individual, dict):
                    print(f"DEBUG: JSON loaded successfully as dictionary. Keys: {list(patch_data_for_individual.keys())}")
                    log_code_content_url_encoded(
                        current_patch_log_path,
                        "JSON Patch Data (Successfully Loaded Dictionary)",
                        json.dumps(patch_data_for_individual, indent=2), # Dump to string for logging
                        os.path.basename(individual_patch_path)
                    )
                else:
                    print(f"DEBUG: JSON loaded successfully, but not a dictionary. Type: {type(patch_data_for_individual)}. Content: {repr(str(patch_data_for_individual)[:200])}")
                    log_code_content_url_encoded(
                        current_patch_log_path,
                        "JSON Patch Data (Loaded, but Not a Dictionary - Raw String Repr)",
                        str(patch_data_for_individual), # Log raw string repr
                        os.path.basename(individual_patch_path)
                    )


                # After successful loading, ensure it's a dictionary
                if not isinstance(patch_data_for_individual, dict):
                    if isinstance(patch_data_for_individual, list) and patch_data_for_individual:
                        print(f"⚠️ Patch data loaded as a list. Taking the first element as the actual patch data from {individual_patch_path}.")
                        patch_data_for_individual = patch_data_for_individual[0]
                        if not isinstance(patch_data_for_individual, dict): # Check again if the first item is also not a dict
                            raise TypeError("JSON content is a list, but its first element is not a dictionary.")
                    else:
                        raise TypeError(f"JSON content is not a dictionary or a list containing a dictionary. Type: {type(patch_data_for_individual)}")

                # Now patch_data_for_individual is guaranteed to be a dictionary
                parent_request_id_for_patch = patch_data_for_individual.get("parent_patch_request_id", "unknown_req_id_from_file")
                print(f"DEBUG: Parent Request ID: {parent_request_id_for_patch}")
                target_file_rel_path = patch_data_for_individual.get("file")
                
                # Ensure target_file_rel_path is valid before proceeding
                if not target_file_rel_path or not isinstance(target_file_rel_path, str) or not target_file_rel_path.strip():
                    error_msg_file_missing = f"Missing, empty or invalid 'file' field in patch: {os.path.basename(individual_patch_path)}. Data: {patch_data_for_individual.get('file')}"
                    print(f"❌ PATCH DATA ERROR: {error_msg_file_missing}")
                    log_applied_patch(individual_patch_path, False, error_msg_file_missing, patch_data_for_individual)
                    failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_file_missing))
                    save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_file_missing)
                    all_patches_in_current_request_succeeded = False
                    continue # Skip to the next patch

                full_target_file_path_abs = os.path.join(PROJECT_ROOT, target_file_rel_path.strip()) # Define it here

                individual_patch_hash = hash_patch_content(patch_data_for_individual)
                if individual_patch_hash and is_patch_hash_applied(individual_patch_hash, INDIVIDUAL_PATCH_HASH_LOG):
                    print(f"🌀 Skipping duplicate individual patch file (hash match): {os.path.basename(individual_patch_path)}")
                    # Clean up the patch JSON file if it's already applied
                    try:
                        os.remove(individual_patch_path)
                        print(f"🧹 Cleaned up redundant patch file: {os.path.basename(individual_patch_path)}")
                    except OSError as e:
                        print(f"⚠️ Failed to remove patch file {individual_patch_path}: {e}")
                    continue # Skip to the next patch in the loop


                # --- Hunk-based patch already applied check (Pre-application) ---
                # This check *must* use the actual diff content from the patch,
                # NOT the file on disk, for its expected pre-image.
                diff_content_for_check = patch_data_for_individual.get("diff_content", "")
                if patch_data_for_individual.get("modification_type") == "update" and diff_content_for_check:
                    if is_patch_already_applied(diff_content_for_check, full_target_file_path_abs):
                        print(f"✅ Skipping patch {os.path.basename(individual_patch_path)}: detected as already applied.")
                        # Clean up the patch JSON file if it's already applied
                        try:
                            os.remove(individual_patch_path)
                            print(f"🧹 Cleaned up redundant patch file: {os.path.basename(individual_patch_path)}")
                        except OSError as e:
                            print(f"⚠️ Failed to remove patch file {individual_patch_path}: {e}")
                        continue # Skip to the next patch in the loop

                # ✅ Hard freeze check
                print(f"DEBUG: Running hard freeze check for {os.path.basename(individual_patch_path)}")
                freeze_check_result = check_patch_against_freeze(patch_data_for_individual)
                if isinstance(freeze_check_result, dict) and not freeze_check_result.get("passed", True):
                    error_msg_freeze = f"Hard freeze rule violation for {os.path.basename(individual_patch_path)}: {freeze_check_result.get('reason', 'No specific reason provided.')}"
                    print(f"🚫 FREEZE VIOLATION: {error_msg_freeze}")
                    log_applied_patch(individual_patch_path, False, error_msg_freeze, patch_data_for_individual)
                    failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_freeze))
                    save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_freeze)
                    all_patches_in_current_request_succeeded = False # Mark overall request as failed
                    continue # Skip to the next patch in the loop

                # Patch application logic
                print(f"DEBUG: Calling apply_patch for {os.path.basename(individual_patch_path)}")
                patch_apply_success, error_msg_apply = apply_patch(individual_patch_path, patch_data_for_individual)
                log_applied_patch(individual_patch_path, patch_apply_success, error_msg_apply, patch_data_for_individual)

                # --- NEW: Conditional Cleanup after patch application attempt ---
                # This ensures .orig and .rej are cleaned up when the patch succeeds, but left for debugging when it fails.
                if full_target_file_path_abs: # Use the determined absolute path
                    target_dir_for_cleanup = os.path.dirname(full_target_file_path_abs)
                    clean_patch_artifacts(target_dir_for_cleanup, patch_apply_success)


                if patch_apply_success:
                    print(f"✅ Patch applied successfully to file: {target_file_rel_path}")

                    # --- Get the actual content from disk *after successful apply* for fuzzy validation ---
                    current_file_content_on_disk_for_validation = None
                    try:
                        with open(full_target_file_path_abs, "r", encoding="utf-8", errors='replace') as f:
                            current_file_content_on_disk_for_validation = f.read()
                        print(f"DEBUG: Read current file content for post-apply fuzzy validation. Length: {len(current_file_content_on_disk_for_validation)}")
                    except Exception as e:
                        print(f"WARNING: Could not read {full_target_file_path_abs} for fuzzy validation after apply: {e}")
                        current_file_content_on_disk_for_validation = "" # Fallback to empty string

                    # ✨ Call enhanced fuzzy validation logic with the *actual file content*
                    print(f"DEBUG: Running fuzzy freeze validation.")
                    # Pass an empty string if content could not be read, instead of the raw patch_data_for_individual dict
                    all_fuzzy_violations = run_fuzzy_freeze_validation(current_file_content_on_disk_for_validation) 

                    if all_fuzzy_violations:
                        security_violations_found = [v for v in all_fuzzy_violations if v.get('rule_name', '').startswith('SCS-')]
                        if security_violations_found:
                            error_msg_security = f"🔴 SECURITY VIOLATIONS DETECTED for {os.path.basename(individual_patch_path)}: {len(security_violations_found)} security issues detected."
                            print(error_msg_security)
                            for violation in security_violations_found:
                                print(f"    - RULE: {violation.get('rule_name', 'N/A')}, SEVERITY: {violation.get('severity', 'N/A')}, FILE: {violation.get('file', 'N/A')}, LINE: {violation.get('line', 'N/A')}, MESSAGE: {violation.get('description', 'N/A')}")
                                build_llm_issue_context(violation, parent_request_id_for_patch, "security")
                            log_applied_patch(individual_patch_path, False, error_msg_security, patch_data_for_individual)
                            failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_security))
                            save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_security)
                            all_patches_in_current_request_succeeded = False # Mark overall request as failed
                            continue # Skip to the next patch in the loop

                        other_fuzzy_violations = [v for v in all_fuzzy_violations if not v.get('rule_name', '').startswith('SCS-')]
                        if other_fuzzy_violations:
                            print(f"🚨 FUZZY FREEZE WARNINGS for {os.path.basename(individual_patch_path)}: {len(other_fuzzy_violations)} issues detected.")
                            for violation in other_fuzzy_violations:
                                print(f"    - Rule: {violation.get('rule_name', 'N/A')}, Severity: {violation.get('severity', 'N/A')}, Message: {violation.get('message', 'N/A')}")
                            fuzzy_report_filename = f"fuzzy_validation_{parent_request_id_for_patch}_{os.path.basename(individual_patch_path)}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.json"
                            fuzzy_report_path = os.path.join(PATCH_CONTEXT_FOLDER, fuzzy_report_filename)
                            try:
                                with open(fuzzy_report_path, "w", encoding='utf-8') as f_fuzzy:
                                    json.dump(all_fuzzy_violations, f_fuzzy, indent=2)
                                print(f"📝 Fuzzy validation report saved: {fuzzy_report_path}")
                            except Exception as e_fuzzy:
                                print(f"⚠️ Could not save fuzzy report: {type(e_fuzzy).__name__}: {e_fuzzy}")
                        else:
                            print(f"✅ Fuzzy freeze validation passed for {os.path.basename(individual_patch_path)}.")
                        
                    # --- Move the commit logic HERE, after successful application AND fuzzy validation ---
                    commit_message_subject = f"Fix: {patch_data_for_individual.get('description', 'No description').splitlines()[0][:70]}..."
                    commit_message_body = (
                        f"This commit applies a single, atomic patch from a larger request.\n\n"
                        f"Patch Description:\n{patch_data_for_individual.get('description', 'No description')}\n\n"
                        f"Applied from request ID: {patch_data_for_individual.get('parent_patch_request_id', 'N/A')}\n"
                        f"Applied to file: {patch_data_for_individual.get('file', 'N/A')}\n"
                        f"Modification Type: {patch_data_for_individual.get('modification_type', 'N/A')}\n"
                        f"Test Status: To be determined after commit.\n" # A placeholder until tests run
                    )
                    
                    try:
                        print(f"DEBUG: Attempting Git add/commit for successfully applied patch: {os.path.basename(individual_patch_path)}")
                        # Stage all changes related to this patch
                        subprocess.run(['git', 'add', '-u', '.'], cwd=PROJECT_ROOT, check=True, capture_output=True, text=True)
                        subprocess.run(['git', 'add', '--all', '.'], cwd=PROJECT_ROOT, check=True, capture_output=True, text=True)

                        # Commit the changes
                        commit_command = ['git', 'commit', '-m', commit_message_subject, '-m', commit_message_body]
                        commit_result = subprocess.run(
                            commit_command,
                            cwd=PROJECT_ROOT,
                            check=True,
                            capture_output=True,
                            text=True
                        )
                        print(f"✅ Git commit successful for patch: {os.path.basename(individual_patch_path)}")
                        print(f"    Commit SHA: {commit_result.stdout.strip().splitlines()[0]}")
                        successfully_applied_count += 1
                        if individual_patch_hash:
                            log_patch_hash(individual_patch_hash, INDIVIDUAL_PATCH_HASH_LOG)
                        if target_file_rel_path:
                            affected_folders_for_analysis.add(os.path.dirname(os.path.join(PROJECT_ROOT, target_file_rel_path)))

                    except subprocess.CalledProcessError as e:
                        # Log a critical failure for the commit itself.
                        error_msg_git_commit = f"Git commit FAILED for patch {os.path.basename(individual_patch_path)} after successful application. STDOUT: {e.stdout}, STDERR: {e.stderr}"
                        print(f"❌ {error_msg_git_commit}")
                        failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_git_commit))
                        save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_git_commit)
                        all_patches_in_current_request_succeeded = False
                        continue # Skip to the next patch in the loop

                    except FileNotFoundError:
                        error_msg_git_not_found = "Git command not found. Please ensure Git is installed and in your system's PATH."
                        print(f"❌ {error_msg_git_not_found}")
                        failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_git_not_found))
                        save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_git_not_found)
                        all_patches_in_current_request_succeeded = False
                        continue # Skip to the next patch in the loop

                    # --- Now, run the tests AFTER the commit has been made ---
                    print(f"🧪 Running frontend unit tests AFTER committing changes for {os.path.basename(individual_patch_path)}...")
                    frontend_tests_passed = run_frontend_unit_tests(SONAR_PASSWORD)
                    
                    # Now, log the test result to the failure summary if they failed.
                    if not frontend_tests_passed:
                        error_msg_fe_test = f"Frontend unit tests FAILED AFTER COMMIT for patch {os.path.basename(individual_patch_path)}. Please investigate the committed changes."
                        print(f"🔴 POST-COMMIT TEST FAILURE: {error_msg_fe_test}")
                        # Log the test failure as a separate event/error for the failed patch
                        failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_fe_test))
                        save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_fe_test)
                        all_patches_in_current_request_succeeded = False
                        # Note: No break here. We continue processing other patches.

                else: # This block handles patch application failures (e.g., hunk mismatch).
                    error_msg_to_log = error_msg_apply if error_msg_apply else "Patch application returned False without specific error message."
                    print(f"❌ PATCH APPLICATION FAILED: {error_msg_to_log}")
                    failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_to_log))
                    save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_to_log)
                    # No break statement here, so other patches in the loop will still be processed.
                    all_patches_in_current_request_succeeded = False

            except Exception as e_read_individual:
                error_msg_read = f"Failed to read/prep individual patch {os.path.basename(individual_patch_path)}: {type(e_read_individual).__name__}: {e_read_individual}"
                print(f"❌ PRE-APPLICATION ERROR: {error_msg_read}")
                traceback.print_exc(file=sys.stderr) # Log full traceback to stderr (and comprehensive log)

                # Pass an empty dict to log_applied_patch and save_patch_error if patch_data_for_individual is not valid yet
                log_applied_patch(individual_patch_path, False, error_msg_read, patch_data_for_individual if isinstance(patch_data_for_individual, dict) else {})
                failed_patches_summary.append((os.path.basename(individual_patch_path), error_msg_read))
                save_patch_error(parent_request_id_for_patch, individual_patch_path, error_msg_read)
                all_patches_in_current_request_succeeded = False
                continue # Ensure to continue to the next patch in the loop

        if successfully_applied_count > 0:
            print(f"\n✅ Successfully applied and tested {successfully_applied_count} individual patches from this request.")
            if FRONTEND_FOLDER and os.path.isdir(FRONTEND_FOLDER):
                print("\nStarting post-patch analysis and formatting...")
                analyze_code_after_patching(affected_folders_for_analysis)
                print("🧹 Formatting frontend code with Prettier...")
                try:
                    prettier_command = ["npx", "prettier", "--write", ".", "--end-of-line", "lf"]
                    prettier_result = subprocess.run(
                        prettier_command,
                        cwd=FRONTEND_FOLDER,
                        check=False,
                        capture_output=True,
                        text=True
                    )
                    if prettier_result.returncode == 0:
                        print("✅ Prettier formatting completed.")
                    else:
                        print(f"⚠️ Prettier formatting failed (Exit Code: {prettier_result.returncode}). Check logs for details.")
                        print("Prettier STDOUT:\n", prettier_result.stdout)
                        print("Prettier STDERR:\n", prettier_result.stderr)

                except FileNotFoundError:
                    print("❌ 'npx' or 'prettier' command not found. Ensure Node.js and Prettier are installed and in PATH.")
                except Exception as e_prettier:
                    print(f"⚠️ An unexpected error occurred during Prettier formatting: {type(e_prettier).__name__}: {e_prettier}")
            else:
                print(f"⚠️ FRONTEND_FOLDER '{FRONTEND_FOLDER}' invalid. Skipping post-patch analysis and prettier.")

        if ENABLE_SONARQUBE and successfully_applied_count > 0:
            print("\nStarting SonarQube analysis...")
            sonarqube_analysis_successful = run_sonarqube_analysis_with_properties()
            if sonarqube_analysis_successful:
                print("🎉 SonarQube analysis triggered successfully!")
            else:
                print("🔴 SonarQube analysis failed to trigger or complete. Check logs for details.")
        elif ENABLE_SONARQUBE:
            print(f"🛑 SonarQube enabled, but no patches successfully applied. Skipping SonarQube analysis for this request.")
        else:
            print(f"🛑 Skipping SonarQube analysis. ENABLE_SONARQUBE={ENABLE_SONARQUBE}")


        if ENABLE_ZAP_SCAN:
            print("\nStarting OWASP ZAP security scan based on counter...")
            
            patches_in_this_request = successfully_applied_count
            
            global zap_current_counter_state
            
            zap_current_counter_state["baseline_scans_since_last_active"] += patches_in_this_request
            zap_current_counter_state["total_baseline_scans_run"] += patches_in_this_request

            scan_type_to_run = None
            if zap_current_counter_state["baseline_scans_since_last_active"] >= zap_current_counter_state["metadata"]["baseline_threshold_for_active"]:
                scan_type_to_run = "active"
                zap_current_counter_state["baseline_scans_since_last_active"] = 0
                zap_current_counter_state["total_active_scans_run"] += 1
                print(f"Threshold reached ({zap_current_counter_state['metadata']['baseline_threshold_for_active']} patches). Triggering ACTIVE scan.")
            else:
                scan_type_to_run = "baseline"
                print("Running BASELINE scan (passive and quick).\n")

            save_zap_scan_counter()

            if scan_type_to_run:
                zap_scan_successful = run_owasp_zap_scan(scan_type=scan_type_to_run)
                if zap_scan_successful:
                    print(f"🎉 OWASP ZAP '{scan_type_to_run}' scan completed successfully!")
                else:
                    print(f"🔴 OWASP ZAP '{scan_type_to_run}' scan failed or detected issues. Check logs for details.")
            else:
                print("ℹ️ No ZAP scan type determined for this patch request.")
        else:
            print(f"🛑 Skipping OWASP ZAP scan. ENABLE_ZAP_SCAN={ENABLE_ZAP_SCAN}")

        if failed_patches_summary:
            print(f"\n" + "="*80)
            print(f"❌❌❌ SUMMARY OF FAILED PATCHES FOR THIS REQUEST ({len(failed_patches_summary)} FAILED) ❌❌❌")
            print("="*80)
            for patch_name, err_msg in failed_patches_summary:
                print(f"  - {patch_name}: {err_msg}")
            print("\n📋 ACTION REQUIRED: Review the 'patch_errors' folder for detailed error logs (associated with parent request ID).")
            print("    Address the root cause of these failures and resubmit patches if necessary.")
            print("="*80)
        else:
            print(f"\n🎉 All individual patches for this request were applied and passed tests successfully!")


        NEW_PATCHES = []
        try:
            build_patch_context()
            print("✅ Patch context rebuilt successfully.")
        except Exception as e_context:
            print(f"⚠️ Could not build patch context: {type(e_context).__name__}: {e_context}. This might affect future patch processing.")

        return all_patches_in_current_request_succeeded


    class PatchRequestHandler(FileSystemEventHandler):
        def on_created(self, event):
            if not event.is_directory and event.src_path.endswith(".json"):
                print(f"📥 Detected new patch request: {os.path.basename(event.src_path)}")
                in_progress_path = os.path.join(PATCH_REQUESTS_IN_PROGRESS_FOLDER, os.path.basename(event.src_path))
                try:
                    shutil.move(event.src_path, in_progress_path)
                    print(f"➡️ Moved {os.path.basename(in_progress_path)} to 'in_progress' folder.")
                    
                    result = process_patch_request(in_progress_path)
                    
                    if result["status"].startswith("processed"):
                        all_succeeded = apply_new_patches()
                        
                        if all_succeeded:
                            print(f"✅ All patches succeeded for {os.path.basename(in_progress_path)}. Archiving request.")
                            shutil.move(in_progress_path, os.path.join(PATCH_REQUESTS_ARCHIVE_FOLDER, os.path.basename(in_progress_path)))
                        else:
                            print(f"❌ Some patches failed for {os.path.basename(in_progress_path)}. Moving request to error folder.")
                            shutil.move(in_progress_path, os.path.join(PATCH_REQUESTS_ERROR_FOLDER, os.path.basename(in_progress_path)))

                    elif result["status"].startswith("skipped"):
                        print(f"🗄️ Request was skipped (already applied). Archiving {os.path.basename(in_progress_path)}.")
                        shutil.move(in_progress_path, os.path.join(PATCH_REQUESTS_ARCHIVE_FOLDER, os.path.basename(in_progress_path)))

                    else:
                        print(f"❌ Failed to process patch request {os.path.basename(in_progress_path)} (Status: {result['status']}). Moving to error folder.")
                        shutil.move(in_progress_path, os.path.join(PATCH_REQUESTS_ERROR_FOLDER, os.path.basename(in_progress_path)))

                except Exception as e:
                    print(f"🚨 CRITICAL ERROR in patch handler for {os.path.basename(event.src_path)}: {type(e).__name__}: {e}")
                    if os.path.exists(in_progress_path):
                        try:
                            shutil.move(in_progress_path, os.path.join(PATCH_REQUESTS_ERROR_FOLDER, os.path.basename(in_progress_path)))
                            print(f"➡️ Moved problematic file {os.path.basename(in_progress_path)} to error folder.")
                        except Exception as e_mv:
                            print(f"⚠️ Could not move file {os.path.basename(in_progress_path)} to error folder after another error: {e_mv}")
                    elif os.path.exists(event.src_path):
                        try:
                            shutil.move(event.src_path, os.path.join(PATCH_REQUESTS_ERROR_FOLDER, os.path.basename(event.src_path)))
                            print(f"➡️ Moved original file {os.path.basename(event.src_path)} to error folder.")
                        except Exception as e_mv_orig:
                            print(f"⚠️ Could not move original file {os.path.basename(event.src_path)} to error folder: {e_mv_orig}")


    def main():
        """
        Main function for the patch application system.
        Handles command-line arguments and orchestrates patch processing.
        """
        parser = argparse.ArgumentParser(description="Apply patch requests to the codebase.")
        parser.add_argument("--watch", action="store_true", help="Watch for new patch request files and apply them as they arrive.")
        args = parser.parse_args()

        # Correct version extraction
        from unidiff.__version__ import __version__ as unidiff_version
        print(f"🧪 DEBUG: unidiff version: {unidiff_version}")



        if args.watch:
            print(f"👀 Watching folder '{PATCH_REQUESTS_FOLDER}' for new patch request files...")
            event_handler = PatchRequestHandler()
            observer = Observer()
            observer.schedule(event_handler, path=PATCH_REQUESTS_FOLDER, recursive=False)
            observer.start()
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 Stopping file watcher.")
                observer.stop()
            observer.join()
        else:
            print("🚀 Running a one-time processing of all existing patch request files...")
            json_files = [f for f in os.listdir(PATCH_REQUESTS_FOLDER) if f.endswith(".json")]
            
            if not json_files:
                print(f"ℹ️ No patch request files found in '{PATCH_REQUESTS_FOLDER}'.")
            
            handler = PatchRequestHandler()
            json_files.sort()
            for filename in json_files:
                mock_event = type('Event', (), {'is_directory': False, 'src_path': os.path.join(PATCH_REQUESTS_FOLDER, filename)})()
                handler.on_created(mock_event)

        print("\n--- Patch Application Process Complete ---")

    main() # This is the primary execution point of your script

except Exception as e:
    # This catches any unhandled exceptions from anywhere in your script,
    # including within main() or any functions called by main().
    # It ensures the error is logged before the script potentially terminates.
    if isinstance(sys.stdout, Tee): # Check if Tee was successfully set up
        print(f"\nCRITICAL ERROR: Unhandled exception during patch run: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
    else: # Fallback if Tee setup itself failed earlier
        original_stderr.write(f"\nCRITICAL ERROR: Unhandled exception during patch run (logging not fully active): {type(e).__name__}: {e}\n")
        traceback.print_exc(file=original_stderr)
    sys.exit(1) # Exit with an error code

finally:
    # This block *always* executes, ensuring cleanup regardless of success or failure.
    # Restore original stdout and stderr immediately.
    sys.stdout = original_stdout
    sys.stderr = original_stderr
    
    # Close the log file handle only if it was successfully opened.
    if log_file_handle and not log_file_handle.closed:
        try:
            log_file_handle.flush() # Ensure any remaining buffered data is written
            log_file_handle.close()
            print(f"\n--- Comprehensive Patch Run Log Complete. See {COMPREHENSIVE_LOG_FILE} ---", file=original_stdout)
        except Exception as e_final_cleanup:
            original_stderr.write(f"WARNING: Error during final log file cleanup: {e_final_cleanup}\n")