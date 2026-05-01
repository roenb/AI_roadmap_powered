import os
import codecs

def analyze_js_file(file_path):
    print(f"--- Analyzing File: {file_path} ---")

    if not os.path.exists(file_path):
        print("File not found.")
        return

    # 1. Detect Encoding (attempt common ones)
    encodings_to_try = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
    detected_encoding = None
    file_content = None

    for enc in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=enc) as f:
                file_content = f.read()
            detected_encoding = enc
            print(f"Detected Encoding: {detected_encoding}")
            break
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"Error trying encoding {enc}: {e}")
            continue

    if not detected_encoding:
        print("Could not reliably detect encoding. Trying binary read and 'replace' errors.")
        try:
            with open(file_path, 'rb') as f:
                raw_bytes = f.read()
            file_content = raw_bytes.decode('utf-8', errors='replace')
            detected_encoding = 'utf-8 (with replacement)'
            print(f"Detected Encoding: {detected_encoding}")
        except Exception as e:
            print(f"Failed to read file even with binary/replace: {e}")
            return

    if not file_content:
        print("Could not read file content.")
        return

    # 2. Analyze Line Endings
    crlf_count = file_content.count('\r\n')
    lf_count = file_content.count('\n') - crlf_count
    cr_count = file_content.count('\r') - crlf_count # Isolated CRs

    print(f"Line Ending Analysis:")
    print(f"  CRLF (\\r\\n): {crlf_count}")
    print(f"  LF (\\n): {lf_count}")
    print(f"  CR (\\r, isolated): {cr_count}")
    if crlf_count > 0 and lf_count == 0 and cr_count == 0:
        print("  -> Appears to be exclusively Windows (CRLF) line endings.")
    elif lf_count > 0 and crlf_count == 0 and cr_count == 0:
        print("  -> Appears to be exclusively Unix/macOS (LF) line endings.")
    elif cr_count > 0 and crlf_count == 0 and lf_count == 0:
        print("  -> Appears to be exclusively Classic Mac OS (CR) line endings (rare).")
    elif crlf_count > 0 or lf_count > 0 or cr_count > 0:
        print("  -> Mixed line endings detected!")
    else:
        print("  -> No significant line endings found (perhaps a single line file).")


    # 3. Scan for Invisible/Non-Standard Characters
    problematic_chars = {
        '\u00A0': 'Non-breaking space (NBSP)',
        '\u200B': 'Zero-width space',
        '\u200C': 'Zero-width non-joiner',
        '\u200D': 'Zero-width joiner',
        '\uFEFF': 'Byte Order Mark (BOM)', # Often at start of file
        '\u202F': 'Narrow No-Break Space',
        '\u2000': 'En Quad',
        '\u2001': 'Em Quad',
        '\u2002': 'En Space',
        '\u2003': 'Em Space',
        '\u2004': 'Three-Per-Em Space',
        '\u2005': 'Four-Per-Em Space',
        '\u2006': 'Six-Per-Em Space',
        '\u2007': 'Figure Space',
        '\u2008': 'Punctuation Space',
        '\u2009': 'Thin Space',
        '\u200A': 'Hair Space',
        '\t': 'Tab character' # Note: Tabs aren't "invisible" but can cause indentation issues
    }

    found_problematic_chars = {}
    for i, char in enumerate(file_content):
        if char in problematic_chars:
            if char not in found_problematic_chars:
                found_problematic_chars[char] = []
            
            # Find line number and column (approximate for large files)
            line_num = file_content.count('\n', 0, i) + 1
            col_num = i - file_content.rfind('\n', 0, i) if '\n' in file_content[:i] else i + 1
            
            found_problematic_chars[char].append(f"Line {line_num}, Col {col_num} (Hex: {ord(char):04X})")
            
            # Limit number of reported occurrences to avoid excessive output
            if len(found_problematic_chars[char]) > 5: # Report first 5 occurrences
                continue

    print("\nInvisible/Non-Standard Character Scan:")
    if not found_problematic_chars:
        print("  No common problematic invisible characters found.")
    else:
        for char, occurrences in found_problematic_chars.items():
            char_name = problematic_chars.get(char, f"UNKNOWN (U+{ord(char):04X})")
            print(f"  '{char.encode('unicode_escape').decode()}' ({char_name}):")
            for occ in occurrences:
                print(f"    - {occ}")
            if len(occurrences) > 5:
                print(f"    ... (more occurrences not listed)")
    
    # Check for BOM explicitly at the start
    if file_content.startswith('\ufeff'):
        print("\nBOM (Byte Order Mark) detected at the start of the file.")


# Example usage:
# If you save the script as analyze_file.py
# python analyze_file.py F:\developerfolder\linkedin-suitecrm-sales-tool\liknedin-suitecrm-sales-tool\linkedin-suitecrm\frontend\src\components\useProjectAutomation.js

# Or directly in your apply_patches.py for debugging:
# Add this function to apply_patches.py and call it before applying the patch.
# For example, at the beginning of process_patch_request or apply_patch for the target file.
if __name__ == "__main__":
    js_file_path = "F:\\developerfolder\\linkedin-suitecrm-sales-tool\\liknedin-suitecrm-sales-tool\\linkedin-suitecrm\\frontend\\src\\components\\useProjectAutomation.js"
    analyze_js_file(js_file_path)