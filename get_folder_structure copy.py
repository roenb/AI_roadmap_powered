import os
import sys
import json
import argparse
import re
from pathlib import Path

# -1- Safe print to handle emojis or special Unicode on restricted terminals
def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode('ascii', 'replace').decode('ascii'))

# --- Configuration ---
CONFIG_FILE = "patches_config.json"

DEFAULT_EXCLUDED_FOLDERS = {
    "venv", ".venv", "__pycache__", "node_modules", ".git", "ffmpeg", 
    "time_mgmt_venv", "model_cache", "search_results", "data", "cache_folder", 
    "wheels_builder", "UI-frameworks", "WorkSpace", "rdb_data", 
    "rdb_data_meta_kv", "etcd", "member", ".next", "dist", "build", "out", 
    "lib", "bin", "include", "share", "test", "tests", ".pytest_cache", 
    ".tox", ".mypy_cache", ".coverage", ".idea", ".vscode", ".DS_Store", 
    "test_results"
}
# Extensions to exclude (leading dot is important). .BAK/.bak are handled by specific logic now.
DEFAULT_EXCLUDED_EXTENSIONS = {
    ".pyc", ".pyo", ".log", ".bkp", ".tmp", ".pt", ".pth", 
    ".zip", ".tar", ".gz", ".rar", ".7z", ".data", ".csv", ".xlsx", 
    ".xls", ".db", ".sqlite", ".backup", ".egg-info", ".egg", 
    ".whl", ".tar.gz", ".tgz", ".zip.001", ".zip.002", ".zip.003", 
    ".onnx_data"
}

# Specific filenames to always exclude (lowercase for case-insensitive comparison)
DEFAULT_EXCLUDED_FILENAMES = {
    "package-lock.json", 
    "yarn.lock", 
    "pnpm-lock.yaml",
    # Add other specific files you want to exclude by full name
}

# Whitelist of filenames that should generally be included if at the root of the scan,
# unless overridden by EXCLUDED_FILENAMES.
ALWAYS_INCLUDE_ROOT_FILENAMES = {
    "dockerfile", "gemfile", "gemfile.lock", "requirements.txt", "setup.py", "pyproject.toml",
    "package.json", # package.json itself is usually wanted
    "next.config.js", "next.config.cjs", "vue.config.js", "angular.json", "svelte.config.js",
    "vite.config.js", "vite.config.ts", "tailwind.config.js", "postcss.config.js",
    ".dockerignore", "readme.md", "license", "contributing.md", "makefile", "procfile",
    "docker-compose.yml", "docker-compose.yaml", "vagrantfile", ".env.example", "favicon.ico",
    "robots.txt", "sitemap.xml", "manifest.json", "vercel.json", "netlify.toml",
    ".eslintrc.js", ".eslintrc.cjs", "eslint.config.js", ".prettierrc", ".prettierrc.json",
}

def load_config():
    excluded_folders = DEFAULT_EXCLUDED_FOLDERS.copy()
    excluded_extensions = DEFAULT_EXCLUDED_EXTENSIONS.copy()
    excluded_filenames = DEFAULT_EXCLUDED_FILENAMES.copy()

    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            try:
                config = json.load(f)
                excluded_folders.update(config.get("exclude_dirs", {}))
                excluded_extensions.update(config.get("exclude_exts", {}))
                excluded_filenames.update(config.get("exclude_filenames", {}))
            except json.JSONDecodeError:
                safe_print(f"⚠️ Warning: Could not parse {CONFIG_FILE}, using defaults.")
    return excluded_folders, excluded_extensions, excluded_filenames

EXCLUDED_FOLDERS, EXCLUDED_EXTENSIONS, EXCLUDED_FILENAMES = load_config()

# 🔥 Helper Functions
def is_backup_folder(folder_name):
    lower_name = folder_name.lower()
    return any(ind in lower_name for ind in ['-bak', '-backup', '.bak', '.backup', '_bak', '_backup', '~'])

def is_archive_folder(folder_name):
    return bool(re.search(r'\b(archive|archived|old|deprecated|legacy)\b', folder_name, re.IGNORECASE))

def is_excluded_folder(folder_path):
    folder_name = os.path.basename(folder_path).lower()
    if folder_name in EXCLUDED_FOLDERS:
        return True
    if is_backup_folder(folder_name) or is_archive_folder(folder_name):
        return True
    return False

def is_excluded_file(filename, current_dir_path, scan_root_path):
    file_basename_lower = filename.lower()

    # Priority 1: Whitelist for essential root files
    if os.path.abspath(current_dir_path) == os.path.abspath(scan_root_path):
        if file_basename_lower in ALWAYS_INCLUDE_ROOT_FILENAMES:
            # But still allow explicit exclusion to override whitelist
            if file_basename_lower in EXCLUDED_FILENAMES:
                return True 
            return False 

    # Priority 2: Explicitly excluded filenames
    if file_basename_lower in EXCLUDED_FILENAMES:
        return True

    # Priority 3: Backup file patterns (e.g., file.BAK, file.anything.BAK.anotherthing)
    try:
        # Path().suffixes returns all "extensions" like ['.tar', '.gz'] or ['.bak']
        # We check if '.bak' (lowercase) is one of them.
        suffixes = [s.lower() for s in Path(file_basename_lower).suffixes]
        if '.bak' in suffixes:
            return True
    except Exception: # Fallback for any unexpected issue with Path
        if file_basename_lower.endswith(".bak"): # Simple check
            return True

    # Priority 4: General excluded extensions (from EXCLUDED_EXTENSIONS set)
    # This set should NOT contain '.bak' as it's handled above.
    _name_part, ext_part = os.path.splitext(file_basename_lower)
    if ext_part and ext_part in EXCLUDED_EXTENSIONS: # e.g., .log, .tmp, .pyc
        return True
        
    # Priority 5: Other common temporary file patterns
    if file_basename_lower.startswith('~$') or file_basename_lower.endswith('~'):
        return True

    return False

def verify_folder_structure(folder_path, focus_path=None, debug=False):
    # ... (no changes in this function) ...
    results = {
        'root_exists': os.path.exists(folder_path),
        'root_is_dir': os.path.isdir(folder_path),
        'root_readable': os.access(folder_path, os.R_OK),
        'focus_exists': False,
        'focus_is_dir': False,
        'focus_readable': False,
    }

    if focus_path:
        results.update({
            'focus_exists': os.path.exists(focus_path),
            'focus_is_dir': os.path.isdir(focus_path),
            'focus_readable': os.access(focus_path, os.R_OK),
        })

    if debug:
        safe_print(f"\n🔍 VERIFICATION:")
        for key, value in results.items():
            safe_print(f"   - {key.replace('_', ' ').capitalize()}: {value}")
    return results

def create_file_tree(folder_path, tree_output, path_output, focus_folder=None, debug=False):
    # ... (structure of this function, path calculations, and loop are mostly the same) ...
    # ... (ensure is_excluded_file is called with all three arguments: f_name, current_dir, current_scan_root_abs) ...

    folder_path_abs = os.path.abspath(folder_path)
    
    if focus_folder:
        current_scan_root_abs = os.path.abspath(os.path.join(folder_path_abs, focus_folder))
        if not os.path.isdir(current_scan_root_abs):
            safe_print(f"⚠️ Focus folder '{focus_folder}' not found or not a directory within '{folder_path_abs}'. Walking from root '{folder_path_abs}' instead.")
            current_scan_root_abs = folder_path_abs
    else:
        current_scan_root_abs = folder_path_abs

    if debug:
        safe_print(f"\n📂 Base Script Path: {folder_path_abs}")
        safe_print(f"🎯 Focus Path (if any): {os.path.join(folder_path_abs, focus_folder) if focus_folder else 'N/A'}")
        safe_print(f"🚶 Actual Walking Root: {current_scan_root_abs}")

    verify_folder_structure(folder_path_abs, current_scan_root_abs if focus_folder else None, debug)
    
    with open(tree_output, 'w', encoding='utf-8') as tree_file, \
         open(path_output, 'w', encoding='utf-8') as path_file:
        
        total_folders_walked = 0
        total_files_considered = 0
        excluded_folders_count = 0
        excluded_files_count = 0
        included_folders_count = 0
        included_files_count = 0

        scan_root_display_name = os.path.basename(current_scan_root_abs)
        if focus_folder and current_scan_root_abs != folder_path_abs:
            tree_file.write(f"{scan_root_display_name}/ (Focused Scan Root)\n")
            path_file.write(f"{os.path.relpath(current_scan_root_abs, folder_path_abs)}/\n")
        else:
            tree_file.write(f"{scan_root_display_name}/ (Scan Root)\n")
            path_file.write(f"./\n") # Path relative to folder_path_abs

        for current_dir, dirnames, filenames in os.walk(current_scan_root_abs, topdown=True):
            total_folders_walked += 1
            
            original_dir_count = len(dirnames)
            dirnames[:] = [d for d in dirnames if not is_excluded_folder(os.path.join(current_dir, d))]
            excluded_folders_count += original_dir_count - len(dirnames)
            included_folders_count += len(dirnames)

            rel_path_from_scan_root = os.path.relpath(current_dir, current_scan_root_abs)
            rel_path_from_script_root = os.path.relpath(current_dir, folder_path_abs)

            # Indentation level relative to the displayed scan root in the tree
            indent_level = rel_path_from_scan_root.count(os.sep) +1 if rel_path_from_scan_root != "." else 1
            
            if current_dir != current_scan_root_abs:
                tree_file.write(f"{'    ' * indent_level}{os.path.basename(current_dir)}/\n")
                # path_file always relative to original folder_path
                path_file.write(f"{rel_path_from_script_root}/\n")

            total_files_considered += len(filenames)
            valid_files = []
            for f_name in filenames:
                if not is_excluded_file(f_name, current_dir, current_scan_root_abs): # Pass correct args
                    valid_files.append(f_name)
                else:
                    excluded_files_count += 1
            
            included_files_count += len(valid_files)

            for f_name in sorted(valid_files):
                tree_file.write(f"{'    ' * (indent_level + 1)}{f_name}\n")
                # Construct the absolute path
                abs_file_path = os.path.join(current_dir, f_name)
                path_file.write(f"{abs_file_path}\n")
        
        if debug:
            safe_print(f"\n📊 Summary for scan starting at: {current_scan_root_abs}")
            safe_print(f"   📁 Folders Walked (total in scan path): {total_folders_walked}")
            safe_print(f"   -1- Included Sub-Folders: {included_folders_count}")
            safe_print(f"   -F- Excluded Sub-Folders: {excluded_folders_count}")
            safe_print(f"   📄 Files Considered (total in scan path): {total_files_considered}")
            safe_print(f"   -1- Included Files: {included_files_count}")
            safe_print(f"   -F- Excluded Files: {excluded_files_count}")

def main():
    # ... (main function remains largely the same) ...
    parser = argparse.ArgumentParser(description="Generate file/folder structure for source code extraction.")
    parser.add_argument("--root", default=os.getcwd(), help="Root folder of the project to analyze (default: current working directory)")
    parser.add_argument("--focus", help="Focus on a specific subfolder relative to --root (e.g., 'frontend' or 'src/api')")
    parser.add_argument("--tree-output", default="file_folder_tree.txt", help="Indented tree structure output file")
    parser.add_argument("--path-output", default="file_folder_path.txt", help="Flat file path list output file")
    parser.add_argument("--debug", action="store_true", help="Enable verbose debug output")

    args = parser.parse_args()
    
    root_path_arg = os.path.abspath(args.root)

    create_file_tree(
        folder_path=root_path_arg,
        tree_output=args.tree_output,
        path_output=args.path_output,
        focus_folder=args.focus,
        debug=args.debug
    )

    safe_print(f"\n-1- Directory tree saved to {args.tree_output}")
    safe_print(f"-1- Full path file list saved to {args.path_output}")

if __name__ == "__main__":
    sys.exit(main())