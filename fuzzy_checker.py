import os
import json
import datetime
from pathlib import Path
from fuzzywuzzy import fuzz
from fuzzy_code_search import CodeFuzzySearch # Import CodeFuzzySearch

# --- Configuration ---
PROJECT_ROOT = os.getcwd()
FREEZE_SPECS_FOLDER = os.path.join(PROJECT_ROOT, "freeze_specs")
PATCH_CONTEXT_FOLDER = os.path.join(PROJECT_ROOT, "patch_context")
FRONTEND_SRC_FOLDER = os.path.join(PROJECT_ROOT, "deploysmart_ai")
FUZZY_MATCH_THRESHOLD = 75  # Minimum fuzzy score to count as match

# New: Security Patterns Configuration
SECURITY_PATTERNS_FILE = os.path.join(PROJECT_ROOT, "security_patterns.json")


def load_freeze_specs():
    """Load all freeze spec JSON files."""
    freeze_specs = []
    if not os.path.exists(FREEZE_SPECS_FOLDER):
        print(f"⚠️ No freeze_specs folder found: {FREEZE_SPECS_FOLDER}")
        return freeze_specs

    for file in Path(FREEZE_SPECS_FOLDER).rglob("*.json"):
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                freeze_specs.append(data)
        except Exception as e:
            print(f"⚠️ Failed to load freeze spec {file.name}: {e}")
    return freeze_specs

def load_security_patterns():
    """Load security patterns from security_patterns.json."""
    if not os.path.exists(SECURITY_PATTERNS_FILE):
        print(f"⚠️ Security patterns file not found: {SECURITY_PATTERNS_FILE}")
        return []
    try:
        with open(SECURITY_PATTERNS_FILE, "r", encoding="utf-8") as f:
            patterns = json.load(f)
            print(f"✅ Loaded {len(patterns)} security patterns.")
            return patterns
    except Exception as e:
        print(f"❌ Failed to load security patterns from {SECURITY_PATTERNS_FILE}: {e}")
        return []

def extract_code_snippets(file_path):
    """Extract non-empty lines of code from a file."""
    if not os.path.exists(file_path):
        return []

    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        return [line.strip() for line in lines if line.strip()]
    except Exception as e:
        print(f"⚠️ Failed to read {file_path}: {e}")
        return []


def fuzzy_match_against_freeze(code_snippets, freeze_specs):
    """Fuzzy match code snippets against frozen behaviors."""
    findings = []

    for spec in freeze_specs:
        frozen_elements = []
        if "freeze_scope" in spec and spec["freeze_scope"] == "manual_override":
            for rule in spec.get("rules", []):
                frozen_elements.extend(rule.get("frozen_elements", []))
        elif "behavior_contract" in spec:
            frozen_elements.extend(spec["behavior_contract"].get("prohibited_changes", []))

        for snippet in code_snippets:
            for frozen_item in frozen_elements:
                score = fuzz.partial_ratio(snippet, frozen_item)
                if score >= FUZZY_MATCH_THRESHOLD:
                    findings.append({
                        "snippet": snippet,
                        "matched_to": frozen_item,
                        "score": score,
                        "file": spec.get("file", "unknown"),
                        "scope": spec.get("freeze_scope", "unknown"),
                        "rule_name": spec.get("rule_name", "Fuzzy Freeze Violation") # Added rule_name
                    })
    return findings

def check_security_patterns_in_patch(patch_data):
    """
    Checks the 'new_code' in a patch against known security patterns.
    Uses CodeFuzzySearch for more intelligent matching.
    """
    security_violations = []
    security_patterns = load_security_patterns()

    if not security_patterns:
        return []

    # Initialize CodeFuzzySearch once for efficiency
    # Assuming PROJECT_ROOT is the base directory for CodeFuzzySearch
    code_searcher = CodeFuzzySearch(PROJECT_ROOT)

    for change in patch_data.get("changes", []):
        file_path_rel = change.get("file")
        new_code_content = change.get("new_code")
        
        if not file_path_rel or not new_code_content or not isinstance(new_code_content, str):
            continue

        # Create a temporary file to allow CodeFuzzySearch to read the 'new_code_content'
        # This is a workaround as CodeFuzzySearch works on files, not direct strings.
        temp_file_dir = os.path.join(PROJECT_ROOT, ".tmp_security_checks")
        os.makedirs(temp_file_dir, exist_ok=True)
        # Create a temp file path resembling the original, but in a temp dir
        temp_file_path = os.path.join(temp_file_dir, os.path.basename(file_path_rel))
        
        try:
            with open(temp_file_path, "w", encoding="utf-8") as f:
                f.write(new_code_content)
            
            # Determine language based on original file extension
            language = code_searcher.get_file_language(file_path_rel)

            for pattern in security_patterns:
                if pattern.get("language") and pattern["language"] != language:
                    continue # Skip patterns not relevant to this file's language

                bad_pattern_query = pattern.get("bad_pattern")
                if not bad_pattern_query:
                    continue

                # Use CodeFuzzySearch to find the bad pattern within the new_code_content
                # Search only in the temporary file created for this new_code_content
                search_results = code_searcher.search_file(
                    temp_file_path,
                    bad_pattern_query,
                    threshold=FUZZY_MATCH_THRESHOLD / 100.0 # Convert 0-100 to 0-1
                )

                for result in search_results:
                    violation_details = {
                        "rule_name": pattern.get("rule_name", "Unknown Security Rule"),
                        "description": pattern.get("description", "No description."),
                        "severity": pattern.get("severity", "medium"),
                        "file": file_path_rel,
                        "line": result.line_number,
                        "matched_bad_code_snippet": result.snippet, # This is the function/class snippet
                        "matched_pattern_text": result.matched_text, # This is the exact line that matched
                        "good_example": pattern.get("good_example", "N/A"),
                        "relevance_score": result.relevance_score
                    }
                    security_violations.append(violation_details)
        finally:
            # Clean up the temporary file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            # Clean up temp dir if empty
            if os.path.exists(temp_file_dir) and not os.listdir(temp_file_dir):
                os.rmdir(temp_file_dir)

    return security_violations


def run_fuzzy_freeze_validation(patch_paths):
    """Run fuzzy freeze validation on multiple patches."""
    if not patch_paths:
        print("⚠️ No patches provided for fuzzy freeze validation.")
        return []

    all_findings = []

    for patch_path in patch_paths:
        try:
            with open(patch_path, "r", encoding="utf-8") as f:
                patch_data = json.load(f)
            
            # Original fuzzy validation against freeze specs
            freeze_findings = fuzzy_validate_patch(patch_data)
            if freeze_findings:
                all_findings.extend(freeze_findings)
            
            # New: Security pattern validation
            security_findings = check_security_patterns_in_patch(patch_data)
            if security_findings:
                all_findings.extend(security_findings)

        except Exception as e:
            print(f"⚠️ Failed to validate patch {patch_path}: {e}")

    return all_findings

def fuzzy_validate_patch(patch_data):
    """Main function: fuzzy validate a patch against freeze specs."""
    if not patch_data:
        print("⚠️ No patch data provided to fuzzy checker.")
        return [] # Return empty list if no patch data

    affected_files = [change.get("file") for change in patch_data.get("changes", []) if "file" in change]

    freeze_specs = load_freeze_specs()

    all_findings = []

    for afile in affected_files:
        file_path = os.path.join(FRONTEND_SRC_FOLDER, afile)
        snippets = extract_code_snippets(file_path)
        matches = fuzzy_match_against_freeze(snippets, freeze_specs)

        if matches:
            print(f"🔍 Fuzzy matches found for {afile}: {len(matches)} matches")
            all_findings.extend(matches)

    # Save findings
    if all_findings: # Only save if there are findings
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(PATCH_CONTEXT_FOLDER, f"fuzzy_validation_results_{timestamp}.json")
        os.makedirs(PATCH_CONTEXT_FOLDER, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_findings, f, indent=4)

        print(f"✅ Saved fuzzy validation report: {output_file}")

    return all_findings