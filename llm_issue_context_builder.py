import os
import json
import datetime
from pathlib import Path
from fuzzy_code_search import CodeFuzzySearch # To extract snippets
from fuzzywuzzy import fuzz # For any basic fuzzy string matching if needed
from typing import Optional # <--- ADD THIS LINE

# --- Configuration ---
PROJECT_ROOT = os.getcwd()
PATCH_CONTEXT_FOLDER = os.path.join(PROJECT_ROOT, "patch_context")
SECURITY_PATTERNS_FILE = os.path.join(PROJECT_ROOT, "security_patterns.json")
# Assuming frontend code is where issues are usually found
FRONTEND_SRC_FOLDER = os.path.join(PROJECT_ROOT, "deploysmart_ai")

# Ensure the LLM context output folder exists
LLM_CONTEXT_OUTPUT_FOLDER = os.path.join(PATCH_CONTEXT_FOLDER, "llm_feedback")
os.makedirs(LLM_CONTEXT_OUTPUT_FOLDER, exist_ok=True)

class SecureSkeletonGenerator:
    """
    Generates secure code skeletons or templates for LLMs based on detected vulnerabilities.
    This simulates tools like Microsoft's security-pattern-generator or Semgrep rule output.
    """
    def __init__(self, security_patterns_path: str):
        self.security_patterns = self._load_security_patterns(security_patterns_path)

    def _load_security_patterns(self, path: str) -> list:
        """Loads security patterns from a JSON file."""
        if not os.path.exists(path):
            print(f"⚠️ Security patterns file not found: {path}")
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                patterns = json.load(f)
                print(f"✅ Loaded {len(patterns)} security patterns for skeleton generation.")
                return patterns
        except Exception as e:
            print(f"❌ Failed to load security patterns from {path}: {e}")
            return []

    def get_secure_template(self, rule_name: str) -> Optional[str]:
        """
        Retrieves the LLM-specific template/context for a given security rule.
        """
        for pattern in self.security_patterns:
            if pattern.get("rule_name") == rule_name:
                return pattern.get("llm_template")
        return None

    def get_good_example(self, rule_name: str) -> Optional[str]:
        """
        Retrieves a simple "good example" for a given security rule.
        """
        for pattern in self.security_patterns:
            if pattern.get("rule_name") == rule_name:
                return pattern.get("good_example")
        return None

def build_llm_issue_context(issue_data: dict, patch_request_id: str, issue_type: str = "security"):
    """
    Builds a comprehensive context package for an LLM based on a detected issue.
    This includes the problematic code, relevant secure examples, and context.

    Args:
        issue_data (dict): The specific issue/violation detected.
                           For security issues, it should contain:
                           'file', 'line', 'matched_bad_code_snippet', 'rule_name', etc.
        patch_request_id (str): The ID of the patch request being processed.
        issue_type (str): Type of issue ('security', 'freeze_violation', etc.)
    """
    print(f"\n🧠 Building LLM context for {issue_type} issue in patch {patch_request_id}...")

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output_filename = f"llm_context_{issue_type}_{issue_data.get('rule_name', 'unknown_rule')}_{timestamp}.json"
    output_filepath = os.path.join(LLM_CONTEXT_OUTPUT_FOLDER, output_filename)

    context_payload = {
        "timestamp": datetime.datetime.now().isoformat(),
        "patch_request_id": patch_request_id,
        "issue_type": issue_type,
        "issue_details": issue_data,
        "code_context": {
            "original_file_path": issue_data.get("file"),
            "problematic_snippet": issue_data.get("matched_bad_code_snippet"),
            "snippet_line_number": issue_data.get("line"),
            "language": "unknown" # Will be determined by CodeFuzzySearch
        },
        "secure_coding_guidance": {
            "good_example_snippet": "N/A",
            "llm_skeleton_template": "N/A",
            "relevant_documentation_links": []
        }
    }

    # Use CodeFuzzySearch to get more extensive context if file is available
    if issue_data.get("file"):
        full_file_path = os.path.join(FRONTEND_SRC_FOLDER, issue_data["file"])
        if os.path.exists(full_file_path):
            code_searcher = CodeFuzzySearch(PROJECT_ROOT) # Initialize searcher
            # Perform a targeted search around the issue's line number
            # This might not find the *exact* issue_data.matched_text, but will give function context
            target_line_for_search = issue_data.get("line", 1) # Fallback to 1 if not found
            
            # Read content once for CodeFuzzySearch
            try:
                with open(full_file_path, 'r', encoding='utf-8', errors='replace') as f:
                    file_content = f.read()
                lines = file_content.split('\n')
                language = code_searcher.get_file_language(full_file_path)

                # Get the encapsulating function/class snippet from the actual codebase
                # Adjusted to use 0-indexed line for internal methods
                func_name, func_start_0_idx, func_end_0_idx = code_searcher.find_function_bounds(
                    file_content, target_line_for_search - 1, language # Pass 0-indexed line
                )

                if func_start_0_idx is not None and func_end_0_idx is not None:
                    full_extracted_snippet = "\n".join(lines[func_start_0_idx : func_end_0_idx + 1])
                    context_payload["code_context"]["full_extracted_block"] = full_extracted_snippet
                    context_payload["code_context"]["block_start_line"] = func_start_0_idx + 1
                    context_payload["code_context"]["block_end_line"] = func_end_0_idx + 1
                    context_payload["code_context"]["function_or_class_name"] = func_name
                    context_payload["code_context"]["language"] = language
                else:
                    # Fallback to lines around the issue if no function/class detected
                    start_ctx = max(0, target_line_for_search - 1 - code_searcher.context_lines)
                    end_ctx = min(len(lines) - 1, target_line_for_search - 1 + code_searcher.context_lines)
                    context_payload["code_context"]["full_extracted_block"] = "\n".join(lines[start_ctx : end_ctx + 1])
                    context_payload["code_context"]["block_start_line"] = start_ctx + 1
                    context_payload["code_context"]["block_end_line"] = end_ctx + 1
                    context_payload["code_context"]["language"] = language

            except Exception as e:
                print(f"⚠️ Error extracting full code block for LLM context from {full_file_path}: {e}")
                context_payload["code_context"]["full_extracted_block"] = "Could not extract full code block due to error."


    # If it's a security issue, get secure templates/examples
    if issue_type == "security":
        rule_name = issue_data.get("rule_name")
        if rule_name:
            skeleton_generator = SecureSkeletonGenerator(SECURITY_PATTERNS_FILE)
            llm_template = skeleton_generator.get_secure_template(rule_name)
            good_example = skeleton_generator.get_good_example(rule_name)

            if llm_template:
                context_payload["secure_coding_guidance"]["llm_skeleton_template"] = llm_template
            if good_example:
                context_payload["secure_coding_guidance"]["good_example_snippet"] = good_example
            
            # Add placeholders for documentation links based on rule_name or CWE
            # This could be expanded to pull from a mapping of rule_name to URL
            if "SQL-Injection" in rule_name:
                context_payload["secure_coding_guidance"]["relevant_documentation_links"].append("https://owasp.org/www-community/attacks/SQL_Injection")
            if "XSS" in rule_name:
                context_payload["secure_coding_guidance"]["relevant_documentation_links"].append("https://owasp.org/www-community/attacks/xss/")
            # Add more as needed


    try:
        with open(output_filepath, "w", encoding="utf-8") as f:
            json.dump(context_payload, f, indent=4)
        print(f"✅ LLM context saved to: {output_filepath}")
    except Exception as e:
        print(f"❌ Failed to save LLM context to {output_filepath}: {e}")

# This is a placeholder for where you might invoke this from apply_patches.py
# For example:
# from llm_issue_context_builder import build_llm_issue_context
# ...
# in apply_new_patches after detecting a security issue:
# for violation in security_violations_found:
#     build_llm_issue_context(violation, parent_request_id_for_patch, "security")

if __name__ == "__main__":
    # Example usage for testing this script directly
    # This assumes a mock issue_data structure
    mock_security_issue = {
        "rule_name": "SCS-PY-001-Eval",
        "description": "Eval detected in user input processing.",
        "severity": "critical",
        "file": "my_app/utils/input_processor.py", # This file must exist for fuzzy_code_search to work
        "line": 15,
        "matched_bad_code_snippet": "result = eval(user_input)",
        "relevance_score": 0.95
    }
    mock_patch_request_id = "MOCK-LLM-GEN-001"

    # Create a dummy file for the mock issue to simulate existence for fuzzy_code_search
    # In a real scenario, this file would be part of your actual codebase
    dummy_file_path = os.path.join(FRONTEND_SRC_FOLDER, mock_security_issue['file'])
    os.makedirs(os.path.dirname(dummy_file_path), exist_ok=True)
    with open(dummy_file_path, "w", encoding="utf-8") as f:
        f.write("# my_app/utils/input_processor.py\n\n"
                "def process_data(data):\n"
                "    # Some code before\n"
                "    if data.startswith('{'):\n"
                "        user_input = data # Imagine this comes from untrusted source\n"
                "        # Vulnerable line (line 6 in this string, so line 7 in file) \n"
                "        # We need to adjust mock_security_issue['line'] to match this if testing is precise\n"
                "        result = eval(user_input)\n" # This is line 7 (1-indexed) in the full file
                "        return result\n"
                "    return data\n"
                "# Some code after\n")
    # Adjust mock line number to match the dummy file precisely for testing
    mock_security_issue['line'] = 7


    print(f"Running mock LLM context generation for issue: {mock_security_issue['rule_name']}")
    build_llm_issue_context(mock_security_issue, mock_patch_request_id, "security")

    # Clean up dummy file and directory
    if os.path.exists(dummy_file_path):
        os.remove(dummy_file_path)
    if os.path.exists(os.path.dirname(dummy_file_path)) and not os.listdir(os.path.dirname(dummy_file_path)):
        os.rmdir(os.path.dirname(dummy_file_path))
    if os.path.exists(os.path.join(PROJECT_ROOT, "my_app")) and not os.listdir(os.path.join(PROJECT_ROOT, "my_app")):
        os.rmdir(os.path.join(PROJECT_ROOT, "my_app"))
    print("\nMock context generation complete. Check the 'patch_context/llm_feedback' folder.")