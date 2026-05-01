import os
import json
import datetime
import re
from pathlib import Path
from collections import defaultdict

# Paths
PROJECT_ROOT = os.getcwd()
PATCH_REQUESTS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests")
PATCH_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "patch_errors")
PATCH_MANUAL_FOLDER = os.path.join(PROJECT_ROOT, "patch_context_manually_generated")
PATCH_ARCHIVE_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_archive")
PATCH_REQUEST_ERRORS_FOLDER = os.path.join(PROJECT_ROOT, "PATCHES", "patch_requests_error")

os.makedirs(PATCH_MANUAL_FOLDER, exist_ok=True)
os.makedirs(PATCH_ARCHIVE_FOLDER, exist_ok=True)
os.makedirs(PATCH_REQUEST_ERRORS_FOLDER, exist_ok=True)

def get_patch_id_from_filename(filename):
    """Extracts a numerical patch ID from a filename."""
    match = re.search(r'(\d+)', filename)
    if match:
        return int(match.group(1))
    return None

def parse_patch_range(range_str):
    """
    Parse patch range string. Supports formats:
    - Single number: "350"
    - Range: "350-400"
    Returns tuple (start, end) or None if invalid
    """
    range_str = range_str.strip()
    if '-' in range_str:
        parts = range_str.split('-')
        if len(parts) == 2:
            try:
                start = int(parts[0].strip())
                end = int(parts[1].strip())
                if start <= end:
                    return (start, end)
            except ValueError:
                pass
    else:
        try:
            num = int(range_str)
            return (num, num)
        except ValueError:
            pass
    return None

def is_patch_in_range(patch_id, patch_range):
    """Check if a patch_id falls within the specified range."""
    if patch_range is None:
        return True
    start, end = patch_range
    try:
        pid = int(patch_id) if isinstance(patch_id, str) else patch_id
        return start <= pid <= end
    except (ValueError, TypeError):
        return False

def group_patches_by_file(patches, selected_files_set, patch_range=None):
    """Group patches by file, optionally filtering by patch range."""
    grouped = defaultdict(list)
    for patch in patches:
        patch_id = patch.get("patch_id")
        
        # Skip if patch_id doesn't fall in range
        if patch_range and not is_patch_in_range(patch_id, patch_range):
            continue
            
        for change in patch.get("changes", []):
            file = change["file"]
            if file in selected_files_set:
                grouped[file].append({
                    "patch_id": patch_id,
                    "created_at": patch.get("created_at"),
                    "description": patch.get("description"),
                    "change": change
                })
    return grouped

def group_errors_by_file(errors, selected_files_set, patch_range=None):
    """Group errors by file, optionally filtering by patch range."""
    grouped = defaultdict(list)
    for error in errors:
        file = error.get("file")
        
        # Try to extract patch_id from error if it has one
        error_patch_id = error.get("patch_id")
        if patch_range and error_patch_id and not is_patch_in_range(error_patch_id, patch_range):
            continue
            
        if file and file in selected_files_set:
            grouped[file].append(error)
    return grouped

def save_manual_context(selected_files, grouped_data, suffix, patch_range=None):
    """Save manual context with optional patch range information."""
    output = {}
    for file_path in selected_files:
        # Sort patches for the current file by patch_id numerically
        file_patches = sorted(grouped_data["patches"].get(file_path, []),
                              key=lambda p: int(p["patch_id"]) if p.get("patch_id") and str(p["patch_id"]).isdigit() else float('inf'))

        # Apply limiting only for last_10_patches suffix
        if suffix == "last_10_patches":
            file_patches = file_patches[-10:]
        
        output[file_path] = {
            "patches": file_patches,
            "errors": grouped_data["errors"].get(file_path, [])
        }

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')

    # Generate filename
    if len(selected_files) == 1:
        safe_files = os.path.basename(selected_files[0]).replace('.', '-')
    else:
        safe_files = f"{len(selected_files)}_files"

    # Add patch range to filename if specified
    range_suffix = ""
    if patch_range:
        start, end = patch_range
        if start == end:
            range_suffix = f"_patch_{start}"
        else:
            range_suffix = f"_patches_{start}-{end}"

    if suffix == "all_patches":
        filename = f"manual_file_history_all_patches{range_suffix}_{safe_files}_{timestamp}.json"
    elif suffix == "last_10_patches":
        filename = f"manual_file_history_last_10_patches{range_suffix}_{safe_files}_{timestamp}.json"
    elif suffix == "patch_range":
        filename = f"manual_file_history{range_suffix}_{safe_files}_{timestamp}.json"
    else:
        filename = f"manual_summary{range_suffix}_{safe_files}_{timestamp}.json"

    path = os.path.join(PATCH_MANUAL_FOLDER, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4)

    print(f"✅ Saved manual context: {path}")
    
    # Print summary statistics
    total_patches = sum(len(data["patches"]) for data in output.values())
    total_errors = sum(len(data["errors"]) for data in output.values())
    print(f"   📊 Total patches: {total_patches}, Total errors: {total_errors}")

def build_manual_patch_context(selected_files, patch_range=None):
    """
    Build manual patch context for selected files.
    
    Args:
        selected_files: List of file paths to include
        patch_range: Tuple of (start, end) patch IDs, or None for all patches
    """
    all_patch_files = []
    
    # Collect files from all patch folders
    all_patch_files.extend(Path(PATCH_REQUESTS_FOLDER).glob("*.json"))
    all_patch_files.extend(Path(PATCH_ARCHIVE_FOLDER).glob("*.json"))
    all_patch_files.extend(Path(PATCH_REQUEST_ERRORS_FOLDER).glob("*.json"))

    # Sort files by the numerical patch ID extracted from the filename
    patch_files_sorted = sorted(all_patch_files, key=lambda f: get_patch_id_from_filename(f.name) or float('inf'))

    all_patches = []
    all_errors = []

    selected_files_set = set(selected_files)

    # If patch range specified, filter files by their patch ID in filename
    if patch_range:
        start_range, end_range = patch_range
        print(f"🔍 Filtering patches in range: {start_range}-{end_range}")
        filtered_files = []
        for file in patch_files_sorted:
            file_patch_id = get_patch_id_from_filename(file.name)
            if file_patch_id and start_range <= file_patch_id <= end_range:
                filtered_files.append(file)
        patch_files_sorted = filtered_files
        print(f"   Found {len(patch_files_sorted)} patch files in range")

    # Load patch data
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

        # Load corresponding error files
        error_files = Path(PATCH_ERRORS_FOLDER).glob(f"*{file.stem}*.json")
        for ef in error_files:
            try:
                with open(ef, "r", encoding="utf-8") as f:
                    err = json.load(f)
                    # Try to associate error with patch_id from filename
                    error_patch_id = get_patch_id_from_filename(file.name)
                    if error_patch_id and "patch_id" not in err:
                        err["patch_id"] = error_patch_id
                    all_errors.append(err)
            except Exception as e:
                print(f"⚠️ Failed to read error: {ef.name}: {e}")

    # Group patches and errors by file, applying patch range filter
    grouped = {
        "patches": group_patches_by_file(all_patches, selected_files_set, patch_range),
        "errors": group_errors_by_file(all_errors, selected_files_set, patch_range)
    }

    # Save different versions based on mode
    if patch_range:
        # For patch range mode, just save the range-specific context
        save_manual_context(selected_files, grouped, "patch_range", patch_range)
    else:
        # Original behavior: save multiple versions
        save_manual_context(selected_files, grouped, "last_10_patches")
        save_manual_context(selected_files, grouped, "all_patches")
        save_manual_context(selected_files, grouped, "summary")

if __name__ == "__main__":
    print("=" * 60)
    print("Patch Range Context Builder")
    print("=" * 60)
    
    # Get file selection
    user_input = input("\n📁 Enter comma-separated filenames (relative paths): ").strip()
    selected_files = [f.strip() for f in user_input.split(",") if f.strip()]
    
    if not selected_files:
        print("⚠️ No files provided. Exiting.")
        exit(1)
    
    print(f"\n✓ Selected {len(selected_files)} file(s)")
    
    # Get patch range (optional)
    range_input = input("\n🔢 Enter patch range (e.g., '350-400' or '350' or press Enter for all): ").strip()
    
    patch_range = None
    if range_input:
        patch_range = parse_patch_range(range_input)
        if patch_range:
            start, end = patch_range
            if start == end:
                print(f"✓ Using single patch: {start}")
            else:
                print(f"✓ Using patch range: {start}-{end}")
        else:
            print("⚠️ Invalid range format. Using all patches.")
    else:
        print("✓ Using all patches (no range filter)")
    
    print("\n🔨 Building context...\n")
    build_manual_patch_context(selected_files, patch_range)