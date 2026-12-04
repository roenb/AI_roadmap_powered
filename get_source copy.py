import os
import sys
import subprocess
import argparse
from datetime import datetime
from pathlib import Path

# Constants for sharding
MAX_CHAR_LIMIT = 3500000 #391680  # Approximate limit for GPT-4-32k tokens (32k tokens ≈ 131,072 characters)
MAX_LINE_LIMIT = 1000  # Logical organization guideline for readability
BUFFER_PERCENTAGE = 10  # Allow 10% buffer at the end of any file before splitting
OUTPUT_FOLDER = "extracted_source"  # Default folder for storing formatted output files

# Default project structure settings
PROJECT_ROOT = os.getcwd()
DEFAULT_EXCLUDED_FOLDERS = [
    '.venv', 'venv', '.env', 'env', '__pycache__', '.pytest_cache',
    'node_modules', '.next', '.git', '.github', 'model_cache', 'cache_folder',
    'models', 'search_results', 'data', 'wheels_builder', 'dist', 'build',
    'logs', 'log', 'time_mhmt_venv', 'ffmpeg', 'out', 'lib', 'bin', 'include', 
    'share', 'test_results', 'rdb_data', 'rdb_data_meta_kv', 'patch_requests', 
    'patch_requests_error', 'patch_request_archive', 'PATCHES', 'patch_context', 
    'patch_context_detailed', 'patch_context_manually_generated', 'patch_errors',
    'sonar-reports', 'eslint_analysis', 'onnx', 'analysis', 'full_run_output', '_vendored_wheels', '.scannerwork',
    'test_output', 'comparison_results', 'models', 'gpqa_results','steering_logs', 'docs', 'tmp', 'nltk_data', 'huggingface_cache', '.cache'
]
DEFAULT_EXCLUDED_EXTENSIONS = [
    '.log', '.lock', '.bak', '.BAK', '.pyc', '.pyo', '.DS_Store',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.ico', '.svg',
    '.mp3', '.mp4', '.wav', '.avi', '.mov', '.mkv',
    '.zip', '.tar', '.gz', '.rar', '.7z',
    '.exe', '.dll', '.so', '.dylib',
    '.db', '.sqlite', '.sqlite3',
    '.psd1', '.psm1', '.ps1xml', '.pssc', '.cdxml',
    '.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx',
    '.ttf', '.otf', '.woff', '.woff2', '.eot',
    '.webp', '.tiff', '.tif', '.eps', '.ai',
    '.webm', '.ogg', '.flac', '.wma',
    '.bz2', '.xz', '.rpm', '.deb', '.msi',
    '.sql', '.dbf', '.mdb', '.accdb',
    '.psd', '.xcf', '.indd', '.cdr',
    '.bash', '.zsh', '.ksh', '.csh', '.tcsh', '.fish',
    ".onnx", ".onnx_data", ".pt", ".pth",
    ".data", ".csv", ".backup", "package-lock.json", 
    ".whl", ".tar.gz", ".tgz", ".zip.001", ".zip.002", ".zip.003",
    ".egg-info", ".egg", ".map", ".min.js", ".min.css", ".test.js", 
    ".spec.js", ".test.ts", ".spec.ts", "tsbuildinfo", ".icns", ".cur", 
    ".key", ".csr", ".crt", ".pem", ".der", ".pfx", ".p12", ".parquet", ".stplugin",
    ".onnx", ".gguf", 
]
DEFAULT_SOURCE_EXTENSIONS = [
    '.py', '.js', '.jsx', '.ts', '.tsx', 'mjs', 'cjs',  # Python and JavaScript/TypeScript
    '.html', '.htm', '.css', '.scss', '.sass',  # Web
    '.java', '.c', '.cpp', '.h', '.hpp',  # Java/C/C++
    '.go', '.rs', '.rb', '.php', '.tf', '.mod', # Go/Rust/Ruby/PHP
    '.sh', '.bash', '.zsh',  # Shell scripts
    '.json', '.yaml', '.yml', '.toml', '.ini',  # Config files
    '.md', '.txt', '.rst',  # Documentation
    '.sql',  # SQL
    '.xml', '.xsl', '.xslt',  # XML
    '.conf', '.config',  # Configuration
    'Dockerfile', 'docker-compose.yml',  # Docker
    'Makefile', 'CMakeLists.txt',  # Build systems
    '.gitignore'  # Git config
]

def save_file_list(file_paths, output_path):
    """Save a list of file paths to a .txt file."""
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for path in file_paths:
                f.write(f"{path}\n")
        print(f"Saved file list to {output_path} ({len(file_paths)} entries)")
    except Exception as e:
        print(f"Error saving file list to {output_path}: {e}")

def save_file_sizes(file_paths, output_folder, output_filename="file_sizes.txt"):
    """Creates a file containing a list of all included file paths and their sizes."""
    os.makedirs(output_folder, exist_ok=True)
    output_path = os.path.join(output_folder, output_filename)

    print(f"Creating file size report at {output_path}...")
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("File Size Report (in bytes) sorted by size (largest first)\n")
            f.write("-" * 50 + "\n")

            file_size_list = []
            for file_path in file_paths:
                try:
                    size = os.path.getsize(file_path)
                    file_size_list.append((size, file_path))
                except FileNotFoundError:
                    print(f"Warning: File not found when checking size: {file_path}")
                except Exception as e:
                    print(f"Error getting size for {file_path}: {e}")

            file_size_list.sort(key=lambda x: x[0], reverse=True)

            for size, path in file_size_list:
                f.write(f"{size:15,} bytes | {path}\n")

        print(f"Successfully created file size report: {output_path}")
    except Exception as e:
        print(f"Error creating file size report: {e}")

def is_backup_file(filename):
    """Check if a file is a backup file by examining its name/extension."""
    basename = os.path.basename(filename)
    return (
        '.BAK' in basename or
        '.bak' in basename or
        basename.endswith('~') or
        basename.startswith('~$')
    )

def save_git_file_list(project_root, output_folder, output_filename="git_files.txt"):
    """Safely execute 'git ls-files' if the repository exists."""
    os.makedirs(output_folder, exist_ok=True)
    output_path = os.path.join(output_folder, output_filename)
    
    git_dir = os.path.abspath(project_root)
    
    if not os.path.isdir(os.path.join(git_dir, ".git")):
        print(f"Note: {git_dir} is not a valid Git repository. Skipping git file list generation.")
        return

    print(f"Generating Git tracked file list at {output_path}...")
    try:
        result = subprocess.run(
            ['git', 'ls-files'],
            cwd=git_dir,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8'
        )
        with open(output_path, 'w', encoding='utf-8') as f:
            for line in result.stdout.splitlines():
                f.write(f"{project_root}/{line.strip()}\n")
        print(f"Successfully exported Git tracked paths to: {output_path}")
    except Exception as e:
        print(f"Git processing skipped: {e}")

def should_exclude(file_path, excluded_folders_by_name, excluded_folders_by_path, 
                   excluded_extensions, source_extensions, included_files, source_only_mode):
    """Determine if a file or folder should be excluded."""
    file_path = os.path.normpath(file_path)

    if os.path.isdir(file_path):
        return f"Skipping directory: {file_path}"

    if included_files and file_path not in included_files:
        return f"Skipping {file_path} - not in include list."

    path_parts = Path(file_path).parts
    
    for part in path_parts:
        part_lower = part.lower()
        if part_lower in [f.lower() for f in excluded_folders_by_name]:
            return f"Excluding {file_path} (exact folder match: {part})"
        if part_lower.startswith('venv_'):
            return f"Excluding {file_path} (detected venv wildcard: {part})"

    for excluded_path in excluded_folders_by_path:
        if os.path.commonpath([os.path.abspath(file_path), os.path.abspath(excluded_path)]) == os.path.abspath(excluded_path):
            return f"Excluding {file_path} due to excluded path: {excluded_path}"

    if is_backup_file(file_path):
        return f"Excluding {file_path} (backup file)."

    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    filename = os.path.basename(file_path)

    if source_only_mode:
        if not ext and filename in [os.path.basename(e) for e in source_extensions if not e.startswith('.')]:
            return None 
        if ext not in source_extensions:
            return f"Excluding {file_path} (non-source)."

    for excluded_ext in excluded_extensions:
        if file_path.lower().endswith(excluded_ext.lower()):
            return f"Excluding {file_path} (excluded extension: {excluded_ext})"

    return None

def run_folder_structure_script(args):
    """Run the get_folder_structure.py script with the appropriate arguments."""
    cmd = [sys.executable, "get_folder_structure.py"]

    if args.root:
        cmd.extend(["--root", args.root])
    if args.focus:
        cmd.extend(["--focus", args.focus])
    if args.exclude_folders:
        cmd.extend(["--exclude-folders"])
        cmd.extend(args.exclude_folders)
    if args.exclude_ext:
        cmd.extend(["--exclude-ext"])
        cmd.extend(args.exclude_ext)
    if args.tree_output:
        cmd.extend(["--tree-output", args.tree_output])
    if args.path_output:
        cmd.extend(["--path-output", args.path_output])

    print(f"Running folder structure script: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode == 0

def read_file_paths_from_file(file_path):
    """Read the list of file paths from the output of get_folder_structure.py."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            paths = [line.strip() for line in f.readlines()]
        return [path for path in paths if not path.endswith('/')]
    except Exception as e:
        print(f"Error reading file paths from {file_path}: {e}")
        return []

def get_files_from_tree_or_direct(args):
    """Get the list of files to process, either from the file structure file or directly."""
    if args.files:
        return [os.path.abspath(os.path.join(args.root, f)) for f in args.files]

    if args.rebuild_tree or not os.path.exists(args.path_output):
        success = run_folder_structure_script(args)
        if not success:
            print("Error: Failed to run get_folder_structure.py")
            return []

    return read_file_paths_from_file(args.path_output)

def clean_output_folder(output_folder, prefix=""):
    """Clean the output folder by removing existing matching source code text files."""
    if os.path.exists(output_folder):
        print(f"Cleaning output folder: {output_folder}")
        file_count = 0
        for filename in os.listdir(output_folder):
            is_sharded_file = filename.startswith(f"{prefix}source_code_part") and filename.endswith(".txt")
            if is_sharded_file:
                file_path = os.path.join(output_folder, filename)
                try:
                    os.remove(file_path)
                    file_count += 1
                except Exception as e:
                    print(f"Error removing file {file_path}: {e}")
        print(f"Removed {file_count} previous matching source code files")

def shard_and_merge_source(files, output_folder=OUTPUT_FOLDER, max_char_limit=MAX_CHAR_LIMIT, prefix="", timestamp=""):
    """Read source files and merge them into sharded output files under the character limit."""
    os.makedirs(output_folder, exist_ok=True)
    clean_output_folder(output_folder, prefix=prefix)

    files.sort(key=lambda f: os.path.getsize(f) if os.path.exists(f) else 0)

    current_shard = []
    current_char_count = 0
    file_count = 1
    output_files = []

    time_suffix = f"_{timestamp}" if timestamp else ""

    def save_shard(content, shard_number):
        filename = f"{prefix}source_code_part{shard_number}{time_suffix}.txt"
        output_file = os.path.join(output_folder, filename)
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Saved shard: {output_file} ({len(content):,} characters)")
            output_files.append(output_file)
        except Exception as e:
            print(f"Error saving shard {shard_number}: {e}")

    for file_path in files:
        try:
            if not os.path.exists(file_path):
                print(f"Warning: File does not exist: {file_path}")
                continue

            _, ext = os.path.splitext(file_path)
            ext = ext.lstrip('.')

            lang_map = {
                'py': 'python', 'js': 'javascript', 'jsx': 'jsx', 'ts': 'typescript', 'tsx': 'tsx',
                'html': 'html', 'css': 'css', 'java': 'java', 'c': 'c', 'cpp': 'cpp', 'go': 'go',
                'rs': 'rust', 'rb': 'ruby', 'php': 'php', 'sh': 'bash', 'bash': 'bash', 'json': 'json',
                'yaml': 'yaml', 'yml': 'yaml', 'toml': 'toml', 'md': 'markdown', 'sql': 'sql', 'xml': 'xml'
            }
            lang = lang_map.get(ext.lower(), '')

            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                file_content = f.read()

            rel_path = os.path.relpath(file_path, PROJECT_ROOT)

            lines_with_numbers = [
                f"{str(i+1).rjust(4)} | {line.rstrip()}"
                for i, line in enumerate(file_content.splitlines())
            ]
            numbered_content = '\n'.join(lines_with_numbers)
            formatted_content = f"### {rel_path}\n```{lang}\n{numbered_content}\n```\n\n"

            if current_char_count + len(formatted_content) > max_char_limit:
                save_shard(''.join(current_shard), file_count)
                file_count += 1
                current_shard = []
                current_char_count = 0

            current_shard.append(formatted_content)
            current_char_count += len(formatted_content)

        except Exception as e:
            print(f"Error processing file {file_path}: {e}")

    if current_shard:
        save_shard(''.join(current_shard), file_count)

    return output_files

def main():
    parser = argparse.ArgumentParser(description="Extract source code from a project.")
    parser.add_argument('--version', action='version', version='Source Code Extractor v1.2.0')

    # File selection options
    parser.add_argument("--root", default=PROJECT_ROOT, help="Root folder of the project")
    parser.add_argument("--files", nargs="*", help="Specific files to include")
    parser.add_argument("--focus", help="Focus on a specific subfolder")

    # Filter options
    parser.add_argument("--source-only", action="store_true", help="Only include recognized source files")
    parser.add_argument("--exclude-ext", nargs="*", help="File extensions to exclude")
    parser.add_argument("--exclude-folders", nargs="*", help="Folder names to exclude")
    parser.add_argument("--exclude-paths", nargs="*", help="Specific folder paths to exclude")

    # Output options
    parser.add_argument("--output-folder", default=OUTPUT_FOLDER, help="Output folder for extracted source")
    parser.add_argument("--prefix", default="", help="Prefix string prepended to all generated output files")
    parser.add_argument("--max-chars", type=int, default=MAX_CHAR_LIMIT, help="Maximum characters per output file")

    # get_folder_structure.py specific options
    parser.add_argument("--rebuild-tree", action="store_true", help="Force rebuild of the folder structure")
    parser.add_argument("--tree-output", default="file_folder_tree.txt", help="Output file for tree structure")
    parser.add_argument("--path-output", default="file_folder_path.txt", help="Output file for path list")

    args = parser.parse_args()

    execution_timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    os.makedirs(args.output_folder, exist_ok=True)

    excluded_extensions = DEFAULT_EXCLUDED_EXTENSIONS.copy()
    if args.exclude_ext:
        for ext in args.exclude_ext:
            if not ext.startswith('.'):
                ext = f".{ext}"
            excluded_extensions.append(ext.lower())

    excluded_folders = DEFAULT_EXCLUDED_FOLDERS.copy()
    if args.exclude_folders:
        excluded_folders.extend(args.exclude_folders)

    files = get_files_from_tree_or_direct(args)

    if not files:
        print("No files found to process.")
        return 1

    if not args.files:
        included_files_list = []
        excluded_files_list = []

        for file_path in files:
            abs_path = os.path.abspath(os.path.join(args.root, file_path))

            exclusion_reason = should_exclude(
                abs_path,
                excluded_folders_by_name=excluded_folders,
                excluded_folders_by_path=args.exclude_paths or [],
                excluded_extensions=excluded_extensions,
                source_extensions=DEFAULT_SOURCE_EXTENSIONS,
                included_files=None,
                source_only_mode=args.source_only
            )

            if not exclusion_reason:
                included_files_list.append(abs_path)
                print(f"Including: {abs_path}")
            else:
                excluded_files_list.append(abs_path)
                print(exclusion_reason)

        save_file_list(included_files_list, os.path.join(args.output_folder, f"{args.prefix}included_files_{execution_timestamp}.txt"))
        save_file_list(excluded_files_list, os.path.join(args.output_folder, f"{args.prefix}excluded_files_{execution_timestamp}.txt"))
        save_git_file_list(args.root, args.output_folder, f"{args.prefix}git_files_{execution_timestamp}.txt")

        files = included_files_list
        save_file_sizes(files, args.output_folder, output_filename=f"{args.prefix}file_sizes_{execution_timestamp}.txt")

    if not files:
        print("No files remain after filtering.")
        return 1

    output_files = shard_and_merge_source(
        files,
        output_folder=args.output_folder,
        max_char_limit=args.max_chars,
        prefix=args.prefix,
        timestamp=execution_timestamp
    )

    print(f"\nExtracted {len(files)} source files into {len(output_files)} output files.")
    print(f"Output saved to '{args.output_folder}' folder.")
    return 0

if __name__ == "__main__":
    sys.exit(main())