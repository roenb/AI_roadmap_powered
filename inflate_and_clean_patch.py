import json
import os
import sys
import subprocess # Added for git apply --check
import unidiff    # Added for structural diff validation
from typing import Tuple, Optional
import re

from fast_diff_match_patch import diff as fast_diff


# Define the root of the Git repository where patches will eventually be applied.
# This is crucial for `git apply --check`.
# You might need to adjust this if this script is run from a different context.
# For example, if your repository root is always the parent of the directory
# where inflate_and_clean_patch.py resides:
# TARGET_GIT_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# Or, if it's the current working directory from where the script is invoked:
TARGET_GIT_REPO_ROOT = os.getcwd() # Assuming this script is run from the project root



def normalize_indentation_whitespace(content: str) -> str: # Changed 'diff' parameter to 'content' for clarity
    """
    Replaces non-breaking spaces, zero-width spaces, or other unusual Unicode whitespace
    with normal spaces, ensures consistent LF line endings, and normalizes indentation.

    Args:
        content (str): The string content (e.g., diff, code snippet) to normalize.

    Returns:
        str: The normalized string.
    """
    original_len = len(content)
    print(f"DEBUG: Entering normalize_indentation_whitespace. Original content length: {original_len}")

    # 1. Normalize all line endings to LF FIRST.
    # Replace CRLF (\r\n) with LF (\n)
    content = content.replace('\r\n', '\n')
    print(f"DEBUG: After replacing CRLF to LF. Current length: {len(content)}")
    # Replace isolated CR (\r) with LF (\n)
    content = content.replace('\r', '\n')
    print(f"DEBUG: After replacing isolated CR to LF. Current length: {len(content)}")

    # 2. Replace non-standard whitespace characters with regular spaces.
    # This is critical for catching invisible differences like non-breaking spaces.
    replacements_made = 0
    # List of common problematic Unicode whitespace characters
    problematic_chars = [
        '\u00A0', # Non-breaking space
        '\u2000', # En Quad
        '\u2001', # Em Quad
        '\u2002', # En Space
        '\u2003', # Em Space
        '\u2004', # Three-per-Em Space
        '\u2005', # Four-per-Em Space
        '\u2006', # Six-per-Em Space
        '\u2007', # Figure Space
        '\u2008', # Punctuation Space
        '\u2009', # Thin Space
        '\u200A', # Hair Space
        '\u202F', # Narrow No-Break Space
        '\u205F', # Medium Mathematical Space
        '\u3000', # Ideographic Space
        '\uFEFF', # Zero Width No-Break Space (BOM - though usually handled by encoding)
        '\u200B', # Zero Width Space
        '\u200C', # Zero Width Non-Joiner
        '\u200D', # Zero Width Joiner
    ]
    for old_char in problematic_chars:
        if old_char in content:
            content = content.replace(old_char, ' ')
            replacements_made += 1
            print(f"DEBUG: Replaced '{repr(old_char)}' with space. Current length: {len(content)}")
    if replacements_made > 0:
        print(f"DEBUG: Total {replacements_made} non-standard whitespace replacements made.")

    # 3. Normalize indentation: replace tabs with 4 spaces and collapse leading whitespace.
    # This operates line by line to ensure consistent leading indentation.
    processed_lines = []
    for line in content.splitlines(): # No keepends here, add back manually to ensure single LF
        # Replace tabs with 4 spaces first (standard convention)
        line_with_spaces = line.replace('\t', '    ')
        
        # Collapse any mixed leading whitespace (spaces and tabs, now just spaces)
        # to consistent indentation. If you strictly follow 4-space indents, this regex
        # might adjust imperfect leading spaces. For robust diffing, simply stripping
        # and re-adding based on a standard might be too aggressive if the patch
        # expects a different level of indentation *that is still valid*.
        # Given your logs previously showed `After collapsing leading whitespace`,
        # I'll keep your original regex approach here, assuming it's part of your desired normalization.
        # This regex ensures all leading whitespace is canonical.
        line_processed = re.sub(r'^\s+', lambda m: ' ' * len(m.group()), line_with_spaces)
        
        processed_lines.append(line_processed)
    
    # Join lines back with LF.
    content = '\n'.join(processed_lines)
    
    print(f"DEBUG: After collapsing leading whitespace. Final content length: {len(content)}")
    return content


def clean_trailing_whitespace(diff_content: str) -> str:
    """
    Removes trailing whitespace from each line in the diff,
    EXCEPT for valid single-space lines (used to represent blank context lines in unified diff hunks).
    """
    print(f"DEBUG: Entering clean_trailing_whitespace. Input content length: {len(diff_content)}")
    lines = diff_content.splitlines()
    cleaned_lines = [
        line if line == ' ' else line.rstrip()
        for line in lines
    ]
    final_content = '\n'.join(cleaned_lines) + '\n'
    print(f"DEBUG: Cleaned trailing whitespace. Final content length: {len(final_content)}")
    return final_content

def correct_hunk_headers(diff_content: str) -> str:
    """
    Fixes incorrect hunk headers by recalculating the number of lines being removed and added.
    """
    print("DEBUG: Entering correct_hunk_headers.")
    corrected_lines = []
    lines = diff_content.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]
        if line.startswith('@@'):
            hunk_start = i
            m = re.match(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
            if not m:
                print(f"⚠️ Invalid hunk header format at line {i+1}: {line}")
                corrected_lines.append(line)
                i += 1
                continue

            orig_start = int(m.group(1))
            orig_count = int(m.group(2) or '1')
            new_start = int(m.group(3))
            new_count = int(m.group(4) or '1')

            # Scan hunk body
            hunk_body = []
            i += 1
            while i < len(lines) and not lines[i].startswith('@@') and not lines[i].startswith(('---', '+++')):
                hunk_body.append(lines[i])
                i += 1

            # Recalculate counts
            actual_orig = sum(1 for l in hunk_body if l.startswith((' ', '-')))
            actual_new = sum(1 for l in hunk_body if l.startswith((' ', '+')))

            corrected_header = f"@@ -{orig_start},{actual_orig} +{new_start},{actual_new} @@"
            print(f"🔁 Corrected hunk header at line {hunk_start+1}: {corrected_header}")
            corrected_lines.append(corrected_header)
            corrected_lines.extend(hunk_body)
        else:
            corrected_lines.append(line)
            i += 1

    final = '\n'.join(corrected_lines) + '\n'
    print("DEBUG: correct_hunk_headers completed.")
    return final


def normalize_diff_prefixes(diff_content: str) -> str:
    """
    Ensures all lines in a unified diff are correctly prefixed:
    - ' ' for context lines
    - '+' for additions
    - '-' for deletions
    - '@@' for hunk headers
    - '---', '+++' for file headers

    Fixes blank lines inside hunks by prefixing them with a space.
    Also replaces invalid standalone '+' or '-' lines with '+ ' / '- '.
    """
    print(f"DEBUG: Entering normalize_diff_prefixes. Input content length: {len(diff_content)}")
    lines = diff_content.splitlines()
    normalized = []
    inside_hunk = False
    malformed_lines_fixed = 0

    for i, line in enumerate(lines):
        if line.startswith(('---', '+++')):
            normalized.append(line)
            inside_hunk = False
            print(f"DEBUG: Line {i+1}: File header detected, inside_hunk=False.")
        elif line.startswith('@@'):
            normalized.append(line)
            inside_hunk = True
            print(f"DEBUG: Line {i+1}: Hunk header detected, inside_hunk=True.")
        elif inside_hunk:
            if line == '':
                normalized.append(' ')
                malformed_lines_fixed += 1
                print(f"DEBUG: Line {i+1}: Empty line inside hunk prefixed with space.")
            elif line in ('+', '-'):
                # Lone + or - lines (which are invalid) → convert to '+ ' or '- '
                normalized.append(f'{line} ')
                malformed_lines_fixed += 1
                print(f"DEBUG: Line {i+1}: Lone '{line}' line inside hunk corrected to '{line} '.")
            elif line.startswith(('+', '-', ' ')):
                normalized.append(line)
                print(f"DEBUG: Line {i+1}: Valid hunk line ({line[0]}).")
            else:
                normalized.append(f' {line}')
                malformed_lines_fixed += 1
                print(f"DEBUG: Line {i+1}: Malformed hunk line prefixed with space.")
        else:
            normalized.append(line)
            print(f"DEBUG: Line {i+1}: Outside hunk, appended as-is.")

    if malformed_lines_fixed > 0:
        print(f"DEBUG: Fixed {malformed_lines_fixed} malformed lines by adding prefixes or correcting lone diff lines.")

    final_content = '\n'.join(normalized)
    if not final_content.endswith('\n'):
        final_content += '\n'
        print("DEBUG: Appended missing newline at the end of the diff.")

    print(f"DEBUG: normalize_diff_prefixes completed. Final content length: {len(final_content)}")
    return final_content


def is_patch_valid(patch_path: str, cwd: str) -> Tuple[bool, Optional[str]]:
    """
    Uses `git apply --check` to validate if a patch file is correctly formatted
    and can be applied to the repository at `cwd`.
    """
    print(f"DEBUG: Entering is_patch_valid for patch: {os.path.basename(patch_path)}")
    print(f"  🔍 Validating generated patch with 'git apply --check': {os.path.basename(patch_path)}")
    try:
        command = ['git', 'apply', '--check', '--verbose', patch_path]
        print(f"DEBUG: Running command: {' '.join(command)} in CWD: {cwd}")
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False # Do not raise exception for non-zero exit code, we handle it
        )
        print(f"DEBUG: 'git apply --check' exited with code: {result.returncode}")
        if result.stdout:
            print(f"DEBUG: 'git apply --check' STDOUT: {result.stdout.strip()}")
        if result.stderr:
            print(f"DEBUG: 'git apply --check' STDERR: {result.stderr.strip()}")

        if result.returncode == 0:
            print(f"  ✅ 'git apply --check' passed for {os.path.basename(patch_path)}")
            return True, None
        else:
            error_message = (
                f"❌ 'git apply --check' failed for {os.path.basename(patch_path)}:\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            )
            print(f"  {error_message}")
            return False, error_message
    except FileNotFoundError:
        print("ERROR: 'git' command not found during is_patch_valid.")
        return False, "❌ 'git' command not found. Please ensure Git is installed and in your PATH."
    except Exception as e:
        print(f"ERROR: An unexpected error occurred during 'git apply --check' in is_patch_valid: {type(e).__name__}: {e}")
        return False, f"❌ An unexpected error occurred during 'git apply --check': {type(e).__name__}: {e}"


def inflate_patch_json(json_file_path: str, output_dir: str = 'inflated_patches'):
    """
    Reads a patch JSON file, processes each update/diff change, cleans it,
    and writes it to a new .patch file in the output directory.
    Includes validation steps.
    """
    print(f"DEBUG: Entering inflate_patch_json for file: {os.path.basename(json_file_path)}")
    print(f"--- Processing JSON Patch File: {json_file_path} ---")
    os.makedirs(output_dir, exist_ok=True)
    print(f"DEBUG: Ensuring output directory exists: {output_dir}")

    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            patch_data = json.load(f)
        print(f"DEBUG: Successfully loaded JSON from {os.path.basename(json_file_path)}")
    except FileNotFoundError:
        print(f"❌ ERROR: File not found: {json_file_path}")
        return
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON in {json_file_path}: {e}")
        return

    # If the top-level JSON is a list (e.g., multiple patch requests in one file),
    # process the first one or iterate if needed. For now, assuming a single request or taking first.
    if isinstance(patch_data, list):
        print(f"DEBUG: Patch data is a list. Length: {len(patch_data)}")
        if patch_data:
            print("⚠️ JSON file contains a list of patch requests. Processing the first one.")
            patch_data = patch_data[0]
        else:
            print("ℹ️ JSON file contains an empty list. Nothing to process.")
            return

    changes = patch_data.get('changes', [])
    print(f"DEBUG: Found {len(changes)} changes in the patch data.")
    if not changes:
        print("ℹ️ No 'changes' found in the JSON file.")
        return

    for index, change in enumerate(changes):
        print(f"DEBUG: Processing change item #{index+1}")
        # We only care about 'update' modifications that explicitly use 'diff_content'
        if change.get('modification_type') == 'update' and 'diff_content' in change and isinstance(change['diff_content'], str):
            original_file_path = change.get('file', f'unknown_file_{index}.patch')
            print(f"DEBUG: Change is an 'update' for file: {original_file_path}")
            # Create a clean filename for the output pure diff file (using .diff extension for clarity)
            base_filename = os.path.basename(original_file_path)
            # Add request ID and index to ensure uniqueness and traceability
            request_id_prefix = patch_data.get("patch_id", "req")
            output_filename = f"{request_id_prefix}_{index:03d}_{base_filename}.diff"
            output_filepath = os.path.join(output_dir, output_filename)

            print(f"  ➕ Inflating diff for '{original_file_path}' (Change #{index+1})...")

            raw_diff_content = change['diff_content']
            print(f"DEBUG: Raw diff content length before normalization: {len(raw_diff_content)}")
            raw_diff_content = normalize_indentation_whitespace(raw_diff_content) # This now includes line ending fix
            print(f"DEBUG: Raw diff content length after normalize_indentation_whitespace: {len(raw_diff_content)}")
            
            non_ascii_found = False
            for i, line in enumerate(raw_diff_content.splitlines(), 1):
                if any(ord(c) > 127 for c in line):
                    print(f"⚠️ Line {i} has non-ASCII characters: {[hex(ord(c)) for c in line if ord(c) > 127]}")
                    non_ascii_found = True
            if not non_ascii_found:
                print("DEBUG: No non-ASCII characters found in raw diff content after initial normalization.")

            
            # --- Step 1: Optional Unidiff structural validation (pre-cleaning) ---
            print("DEBUG: Running Unidiff initial structural validation (pre-cleaning).")
            try:
                # Attempt to parse raw diff content. If it fails here, it's structurally malformed.
                _ = unidiff.PatchSet(raw_diff_content.splitlines(), encoding='utf-8', error_handling='strict')
                print("  ✅ Unidiff initial structural validation passed (raw content).")
            except Exception as e:
                print(f"  ❌ Unidiff structural validation FAILED (raw content): {type(e).__name__}: {e}")
                print("  ⚠️ Patch might be severely malformed. Attempting to clean anyway.")

            # --- Apply cleaning and normalization steps ---
            print("DEBUG: Applying normalize_diff_prefixes.")
            normalized_prefixes_and_blank_lines = normalize_diff_prefixes(raw_diff_content)
            print(f"DEBUG: Content length after normalize_diff_prefixes: {len(normalized_prefixes_and_blank_lines)}")
            print("DEBUG: Applying clean_trailing_whitespace.")
            cleaned_and_fixed = clean_trailing_whitespace(normalized_prefixes_and_blank_lines)
            print(f"DEBUG: Content length after clean_trailing_whitespace: {len(cleaned_and_fixed)}")


            # --- Write the processed content to the new .diff file ---
            try:
                print(f"DEBUG: Attempting to write processed diff to: {output_filepath}")
                with open(output_filepath, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(cleaned_and_fixed)
                print(f"  📝 Saved processed patch to: {output_filepath}")

                # --- Step 2: Unidiff structural validation (post-cleaning) ---
                print("DEBUG: Running Unidiff structural validation (post-cleaning).")
                try:
                    # Attempt to parse the cleaned and normalized diff content
                    _ = unidiff.PatchSet(normalized_prefixes_and_blank_lines.splitlines(), encoding='utf-8', error_handling='strict')
                    print("  ✅ Unidiff structural validation passed (cleaned content).")
                except Exception as e:
                    print(f"  ❌ Unidiff structural validation FAILED (cleaned content): {type(e).__name__}: {e}")
                    print("  ⚠️ Even after cleaning, patch structure might be problematic.")

                # --- Step 3: Git apply --check validation (final check) ---
                is_git_valid, git_error = is_patch_valid(output_filepath, TARGET_GIT_REPO_ROOT)
                if is_git_valid:
                    print(f"✅ Successfully generated and validated clean diff: {output_filepath}")
                else:
                    print(f"❌ Generated diff '{output_filepath}' failed 'git apply --check'. Error: {git_error}")
                    print("DEBUG: Calling try_fast_diff_diagnostics due to git apply --check failure.")
                    try_fast_diff_diagnostics(cleaned_and_fixed, original_file_path)
            except Exception as e_write:
                print(f"❌ ERROR: Failed to write or validate output file '{output_filepath}': {e_write}")
        elif 'new_code' in change:
            # FULL FILE REPLACEMENT — DO NOT normalize indentation or whitespace!
            file_path = change.get('file', f'unknown_file_{index}')
            print(f"  Applying FULL FILE REPLACEMENT: {file_path}")

            code = change['new_code']

            # Only fix line endings — preserve all indentation and formatting
            code = code.replace('\r\n', '\n').replace('\r', '\n')
            if not code.endswith('\n'):
                code += '\n'

            # Resolve full path
            full_path = os.path.join(TARGET_GIT_REPO_ROOT, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            try:
                with open(full_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(code)
                print(f"  SUCCESS: Wrote full file: {file_path}")
            except Exception as e:
                print(f"  ERROR writing full file {file_path}: {e}")

        else:
            print(f"  Skipping change #{index + 1} — no diff_content or new_code")
            if 'modification_type' in change:
                print(f"DEBUG: Change type: {change['modification_type']}")


def try_fast_diff_diagnostics(cleaned_diff: str, original_file_path: str):
    print(f"DEBUG: Entering try_fast_diff_diagnostics for {os.path.basename(original_file_path)}")
    print("🔍 Running fallback fast diff diagnostics...")

    # Extract file path from unified diff headers (e.g., --- a/file.js)
    m = re.search(r'^\-\-\- a/(.+)$', cleaned_diff, re.MULTILINE)
    if not m:
        print("⚠️ Could not extract file path from diff headers.")
        print(f"DEBUG: Cleaned diff content (first 100 chars): {repr(cleaned_diff[:100])}")
        return

    try:
        extracted_file_path = m.group(1).strip()
        target_path = os.path.join(TARGET_GIT_REPO_ROOT, extracted_file_path)
        print(f"DEBUG: Extracted target file path from diff: {extracted_file_path}")
        print(f"DEBUG: Absolute target path: {target_path}")
        if not os.path.isfile(target_path):
            print(f"⚠️ Target file not found: {target_path}")
            return

        with open(target_path, 'r', encoding='utf-8', errors='replace') as f:
            actual_file = f.read()
        print(f"DEBUG: Read actual_file content. Length: {len(actual_file)}")
        print(f"DEBUG: Actual file content (first 100 chars): {repr(actual_file[:100])}")


        # Extract only the "hunk" code (diff lines starting with ' ', '+', '-')
        hunk_lines = []
        inside_hunk = False
        for i, line in enumerate(cleaned_diff.splitlines()):
            if line.startswith('@@'):
                inside_hunk = True
                print(f"DEBUG: Line {i+1}: Hunk start '@@' detected.")
                continue
            elif inside_hunk:
                if line.startswith(('---', '+++')):
                    print(f"DEBUG: Line {i+1}: End of hunk boundary detected. Breaking.")
                    break
                if line.startswith((' ', '+', '-')):
                    hunk_lines.append(line[1:])
                else:
                    print(f"DEBUG: Line {i+1}: Skipping line in hunk not starting with ' ', '+', '-': {repr(line)}")
        hunk_code = '\n'.join(hunk_lines)
        print(f"DEBUG: Extracted hunk_code length: {len(hunk_code)}")
        print(f"DEBUG: Hunk code (first 100 chars): {repr(hunk_code[:100])}")


        # Perform fast diff comparison
        changes = fast_diff(actual_file, hunk_code, cleanup="Semantic", counts_only=False)
        print("DEBUG: fast_diff comparison completed.")

        print("\n🔬 fast_diff_match_patch analysis:")
        debug_path = f"patch_debug_diff_{os.path.basename(original_file_path)}.txt"
        with open(debug_path, "w", encoding="utf-8") as out:
            out.write("EXPECTED vs ACTUAL (using fast_diff_match_patch):\n\n")
            for op, segment in changes:
                symbol = {'=': ' ', '+': '+', '-': '-'}[op]
                snippet = segment.replace('\n', '⏎')[:80]
                out.write(f"{symbol} {repr(segment)}\n") # Using repr to show exact strings including newlines/escapes
                print(f"DEBUG: Diff segment: {symbol} {snippet}")

        print(f"📝 Saved fast diff debug output to: {debug_path}")
        
    except Exception as e:
        print(f"❌ Error during fast diff analysis: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc() # Print full traceback for deep debugging



if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python inflate_and_clean_patch.py <path_to_patch_request.json>")
        sys.exit(1)
    
    json_path = sys.argv[1]
    inflate_patch_json(json_path)