import os
import json
import datetime
import re # Import the re module for regular expressions
from pathlib import Path
from collections import defaultdict

# Paths
PROJECT_ROOT = os.getcwd()
PATCH_REQUESTS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests")
PATCH_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "patch_errors") # This seems to be for individual error files, not patch request errors
PATCH_MANUAL_FOLDER = os.path.join(PROJECT_ROOT, "patch_context_manually_generated")
PATCH_ARCHIVE_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_archive") # New archive folder
PATCH_REQUEST_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_error") # New patch request error folder

os.makedirs(PATCH_MANUAL_FOLDER, exist_ok=True)
os.makedirs(PATCH_ARCHIVE_FOLDER, exist_ok=True) # Ensure archive folder exists
os.makedirs(PATCH_REQUEST_ERRORS_FOLDER, exist_ok=True) # Ensure patch request error folder exists

def group_patches_by_file(patches, selected_files_set):
    grouped = defaultdict(list)
    for patch in patches:
        for change in patch.get("changes", []):
            file = change["file"]
            if file in selected_files_set:
                grouped[file].append({
                    "patch_id": patch.get("patch_id"),
                    "created_at": patch.get("created_at"),
                    "description": patch.get("description"),
                    "change": change
                })
    return grouped

def group_errors_by_file(errors, selected_files_set):
    grouped = defaultdict(list)
    for error in errors:
        file = error.get("file")
        if file and file in selected_files_set:
            grouped[file].append(error)
    return grouped

def save_manual_context(selected_files, grouped_data, suffix):
    output = {}
    for file_path in selected_files:
        # Sort patches for the current file by patch_id numerically
        file_patches = sorted(grouped_data["patches"].get(file_path, []),
                              key=lambda p: int(p["patch_id"]) if p.get("patch_id") and p["patch_id"].isdigit() else float('inf'))

        output[file_path] = {
            "patches": file_patches[-10:] if suffix == "last_10_patches" else file_patches,
            "errors": grouped_data["errors"].get(file_path, [])
        }

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')

    # Generate filename
    if len(selected_files) == 1:
        safe_files = os.path.basename(selected_files[0]).replace('.', '-')
    else:
        safe_files = f"{len(selected_files)}_files"

    if suffix == "all_patches":
        filename = f"manual_file_history_all_patches_{safe_files}_{timestamp}.json"
    elif suffix == "last_10_patches":
        filename = f"manual_file_history_last_10_patches_{safe_files}_{timestamp}.json"
    else:
        filename = f"manual_summary_{safe_files}_{timestamp}.json"

    path = os.path.join(PATCH_MANUAL_FOLDER, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4)

    print(f"✅ Saved manual context: {path}")

def get_patch_id_from_filename(filename):
    """Extracts a numerical patch ID from a filename."""
    match = re.search(r'(\d+)\.json$', filename)
    if match:
        return int(match.group(1))
    return float('inf') # Return a very large number if no ID is found, to place it at the end

def build_manual_patch_context(selected_files):
    all_patch_files = []
    
    # Collect files from PATCH_REQUESTS_FOLDER
    all_patch_files.extend(Path(PATCH_REQUESTS_FOLDER).glob("*.json"))
    # Collect files from PATCH_ARCHIVE_FOLDER
    all_patch_files.extend(Path(PATCH_ARCHIVE_FOLDER).glob("*.json"))
    # Collect files from PATCH_REQUEST_ERRORS_FOLDER (assuming these also contain patch data)
    all_patch_files.extend(Path(PATCH_REQUEST_ERRORS_FOLDER).glob("*.json"))

    # Sort files by the numerical patch ID extracted from the filename
    patch_files_sorted = sorted(all_patch_files, key=lambda f: get_patch_id_from_filename(f.name))

    all_patches = []
    all_errors = [] # This is for general errors, not patch request errors

    selected_files_set = set(selected_files)

    for file in patch_files_sorted:
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_patches.extend(data)
                elif isinstance(data, dict):
                    all_patches.append(data)
                else:
                    print(f"⚠️ Unsupported format in file {file.name}")
        except Exception as e:
            print(f"❌ Failed to load patch: {file.name}: {e}")
            continue

        # Try to load corresponding error files from PATCH_ERRORS_FOLDER (for general errors)
        error_files = Path(PATCH_ERRORS_FOLDER).glob(f"error_{file.stem}_*.json")
        for ef in error_files:
            try:
                with open(ef, "r", encoding="utf-8") as f:
                    err = json.load(f)
                    all_errors.append(err)
            except Exception as e:
                print(f"⚠️ Failed to read error: {ef.name}: {e}")

    grouped = {
        "patches": group_patches_by_file(all_patches, selected_files_set),
        "errors": group_errors_by_file(all_errors, selected_files_set)
    }

    save_manual_context(selected_files, grouped, "last_10_patches")
    save_manual_context(selected_files, grouped, "all_patches")
    save_manual_context(selected_files, grouped, "summary")

if __name__ == "__main__":
    user_input = input("Enter comma-separated filenames (relative paths): ")
    selected_files = [f.strip() for f in user_input.split(",") if f.strip()]
    if not selected_files:
        print("⚠️ No files provided. Exiting.")
    else:
        build_manual_patch_context(selected_files)