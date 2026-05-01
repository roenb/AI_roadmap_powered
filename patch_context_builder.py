import os
import json
import datetime
import re # Import the re module for regular expressions
from pathlib import Path
from collections import defaultdict

# Paths
PROJECT_ROOT = os.getcwd()
PATCH_REQUESTS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests")
PATCH_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "patch_errors") # This is for individual error files, not patch request errors
PATCH_CONTEXT_FOLDER = os.path.join(PROJECT_ROOT, "patch_context")
PATCH_DETAILED_FOLDER = os.path.join(PROJECT_ROOT, "patch_context_detailed")
PATCH_ARCHIVE_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_archive") # New archive folder
PATCH_REQUEST_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_error") # New patch request error folder

os.makedirs(PATCH_CONTEXT_FOLDER, exist_ok=True)
os.makedirs(PATCH_DETAILED_FOLDER, exist_ok=True)
os.makedirs(PATCH_ARCHIVE_FOLDER, exist_ok=True) # Ensure archive folder exists
os.makedirs(PATCH_REQUEST_ERRORS_FOLDER, exist_ok=True) # Ensure patch request error folder exists

def group_patches_by_file(patches):
    grouped = defaultdict(list)
    for patch in patches:
        for change in patch.get("changes", []):
            file = change["file"]
            grouped[file].append({
                "patch_id": patch.get("patch_id"),
                "created_at": patch.get("created_at"),
                "description": patch.get("description"),
                "change": change
            })
    return grouped

def group_errors_by_file(errors):
    grouped = defaultdict(list)
    for error in errors:
        file = error.get("file")
        if file:
            grouped[file].append(error)
    return grouped

def save_detailed_context(grouped_data, suffix, target_folder):
    output = {}
    for file_path, file_patches in grouped_data["patches"].items():
        # Sort patches for the current file by patch_id numerically
        sorted_file_patches = sorted(file_patches,
                                     key=lambda p: int(p["patch_id"]) if p.get("patch_id") and p["patch_id"].isdigit() else float('inf'))

        output[file_path] = {
            "patches": sorted_file_patches[-10:] if suffix == "last_10_patches" else sorted_file_patches,
            "errors": grouped_data["errors"].get(file_path, [])
        }

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')

    if suffix == "all_patches":
        filename = f"file_history_all_patches_{len(output)}files_{timestamp}.json"
    else:
        # Use top 3 most patched files in filename
        top_files = sorted(output.keys(), key=lambda k: len(output[k]["patches"]), reverse=True)[:3]
        shortnames = "_".join(os.path.basename(f).replace('.', '-') for f in top_files)
        filename = f"file_history_last_10_per_file_{shortnames}_{timestamp}.json"

    path = os.path.join(target_folder, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4)
    print(f"✅ Saved context: {path}")

def get_patch_id_from_filename(filename):
    """Extracts a numerical patch ID from a filename."""
    match = re.search(r'(\d+)\.json$', filename)
    if match:
        return int(match.group(1))
    return float('inf') # Return a very large number if no ID is found, to place it at the end

def build_patch_context():
    all_patch_files = []
    
    # Collect files from PATCH_REQUESTS_FOLDER
    all_patch_files.extend(Path(PATCH_REQUESTS_FOLDER).glob("*.json"))
    # Collect files from PATCH_ARCHIVE_FOLDER
    all_patch_files.extend(Path(PATCH_ARCHIVE_FOLDER).glob("*.json"))
    # Collect files from PATCH_REQUEST_ERRORS_FOLDER (assuming these also contain patch data)
    all_patch_files.extend(Path(PATCH_REQUEST_ERRORS_FOLDER).glob("*.json"))

    # Sort files by the numerical patch ID extracted from the filename
    patch_files_sorted = sorted(all_patch_files, key=lambda f: get_patch_id_from_filename(f.name))

    all_patches, all_errors = [], []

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

    # For the 'summary_last_5_requests' file, we need the last 5 patches *after* sorting all patches.
    # We re-evaluate `last_5_patches` from the globally collected and sorted `all_patches`.
    # Note: `last_5_patches` here refers to the last 5 patch *requests* based on their patch ID,
    # not necessarily the last 5 files created by modification time.
    last_5_patches_for_summary = all_patches[-5:] if len(all_patches) >= 5 else all_patches
    
    # Filter errors to only include those related to the last 5 patches selected for summary
    last_5_patch_ids = {p.get("patch_id") for p in last_5_patches_for_summary if p.get("patch_id")}
    last_errors_for_summary = [err for err in all_errors if err.get("patch_id") in last_5_patch_ids]

    # 1. Save original summary (last 5)
    context = {
        "timestamp": datetime.datetime.now().isoformat(),
        "patches": last_5_patches_for_summary,
        "errors": last_errors_for_summary,
        "metadata": {
            "patch_count": len(last_5_patches_for_summary),
            "error_count": len(last_errors_for_summary),
            # This part is tricky as `file.name` is from the original loop.
            # For accurate filenames, we might need to store them during `all_patches` collection.
            # For simplicity, I'll use patch_ids for filename in summary.
            "patch_ids_in_summary": sorted(list(last_5_patch_ids))
        }
    }

    summary_name = f"last_{len(last_5_patch_ids)}_patches" if last_5_patch_ids else "no_patch"
    summary_file = f"summary_last_5_requests_{summary_name}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
    summary_path = os.path.join(PATCH_CONTEXT_FOLDER, summary_file)
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(context, f, indent=4)
    print(f"📦 Summary context saved: {summary_path}")

    # 2. Save detailed contexts
    grouped = {
        "patches": group_patches_by_file(all_patches),
        "errors": group_errors_by_file(all_errors)
    }
    save_detailed_context(grouped, "last_10_patches", PATCH_DETAILED_FOLDER)
    save_detailed_context(grouped, "all_patches", PATCH_DETAILED_FOLDER)

if __name__ == "__main__":
    build_patch_context()