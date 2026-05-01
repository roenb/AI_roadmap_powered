import os
import json
import glob

PROJECT_ROOT = os.getcwd()
FREEZE_SPECS_FOLDER = os.path.join(PROJECT_ROOT, "freeze_specs")
MANUAL_FREEZES_FOLDER = os.path.join(FREEZE_SPECS_FOLDER, "manual_freezes")

def load_freeze_specs():
    """Loads all automatic freeze specs."""
    freeze_specs = []
    if os.path.exists(FREEZE_SPECS_FOLDER):
        for file in glob.glob(os.path.join(FREEZE_SPECS_FOLDER, "*.json")):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    freeze_specs.append(json.load(f))
            except Exception as e:
                print(f"⚠️ Failed to load freeze spec {file}: {e}")
    return freeze_specs

def load_manual_freezes():
    """Loads all manual freeze override files."""
    manual_freezes = []
    if os.path.exists(MANUAL_FREEZES_FOLDER):
        for file in glob.glob(os.path.join(MANUAL_FREEZES_FOLDER, "*.json")):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    manual_freezes.append(json.load(f))
            except Exception as e:
                print(f"⚠️ Failed to load manual freeze {file}: {e}")
    return manual_freezes


def check_patch_against_freeze(patch_data):
    """
    Main function that combines auto and manual freezes to validate patches.
    This version consolidates all logic and ensures a dictionary is always returned.
    """
    if not patch_data or "file" not in patch_data:
        return {"passed": True, "reason": "No file to check in patch data."}

    freeze_specs = load_freeze_specs()
    manual_freezes = load_manual_freezes()

    # Flatten all freeze rules into a single list
    all_freeze_rules = []
    for spec in freeze_specs:
        scope = spec.get("freeze_scope") or spec.get("freeze_scope", [])
        if isinstance(scope, list):
            all_freeze_rules.extend(scope)
        elif isinstance(scope, dict):
            all_freeze_rules.append(scope)

    for manual in manual_freezes:
        rules = manual.get("rules", [])
        all_freeze_rules.extend(rules)

    patch_target_file = patch_data["file"]

    # Loop through the rules and check for violations directly
    for rule in all_freeze_rules:
        frozen_file = rule.get("file") or rule.get("target")
        if not frozen_file:
            continue

        # Check if the patch target matches a frozen file path
        if patch_target_file.replace("\\", "/").endswith(frozen_file.replace("\\", "/")):
            reason = f"Hard freeze rule violation for file '{patch_target_file}'."
            print(f"🚫 {reason}")
            # If a match is found, it's a violation. Return the failure dictionary immediately.
            return {"passed": False, "reason": reason}

    # If the loop completes without finding any violations, the patch is approved.
    return {"passed": True, "reason": None}