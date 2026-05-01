import os
import json

def merge_jsons_to_txt(root_folder, output_file='merged_jsons.txt'):
    with open(output_file, 'w', encoding='utf-8') as outfile:
        for dirpath, _, filenames in os.walk(root_folder):
            for filename in filenames:
                if filename.endswith('.json'):
                    full_path = os.path.join(dirpath, filename)
                    rel_path = os.path.relpath(full_path, root_folder)
                    try:
                        with open(full_path, 'r', encoding='utf-8') as f:
                            content = json.load(f)
                            # Writing metadata header
                            outfile.write("\n" + "=" * 80 + "\n")
                            outfile.write(f"FILE: {rel_path}\n")
                            outfile.write("=" * 80 + "\n")
                            # Writing JSON content as pretty string
                            json.dump(content, outfile, indent=2, ensure_ascii=False)
                            outfile.write("\n")
                    except Exception as e:
                        print(f"Skipping {rel_path}: {e}")

    print(f"\n✅ Merged JSON files written to: {output_file}")

# Example usage:
merge_jsons_to_txt('linkedin-suitecrm/frontend/public/tool_manifests')