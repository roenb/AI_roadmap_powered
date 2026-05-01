import os
import sys
import subprocess
import argparse
from pathlib import Path

# Constants for sharding
MAX_CHAR_LIMIT = 327680  # Approximate limit for GPT-4-32k tokens (32k tokens ≈ 131,072 characters)
MAX_LINE_LIMIT = 1000  # Logical organization guideline for readability
BUFFER_PERCENTAGE = 10  # Allow 10% buffer at the end of any file before splitting
OUTPUT_FOLDER = "extracted_source"  # Default folder for storing formatted output files

# Default project structure settings
PROJECT_ROOT = os.getcwd()

# Surgical Whitelist for IAIso Integration
# This prevents the script from wandering into GUI or database bloat
WHITELIST_FOLDERS = [
    'src/consensus', 
    'src/policy', 
    'src/rpc', 
    'src/script', 
    'src/interfaces'
]
DEFAULT_EXCLUDED_FOLDERS = [
    '.venv', 'venv', '.env', 'env',  # Virtual environments
    '__pycache__', '.pytest_cache',  # Python cache
    'node_modules', '.next',  # JavaScript/Node.js
    '.git', '.github',  # Git
    'model_cache', 'cache_folder',  # Caches
    'models', 'search_results', 'data',  # Data folders
    'wheels_builder', 'dist', 'build',  # Build artifacts
    'logs', 'log'  # Log folders
    'time_mhmt_venv', 'ffmpeg',  # Miscellaneous
    '.next', 'out', 'lib', 'bin', 'include', 'share',  # Miscellaneous
    'test_results', 'rdb_data', 'rdb_data_meta_kv',  # Test results
    'patch_requests', 'patch_requests_error', 'patch_request_archive', 'PATCHES', 'patch_context', 'patch_context_detailed', 'patch_context_manually_generated', 'patch_errors',
    'sonar-reports', 'eslint_analysis', 'test_results', 'onnx',
    'src/qt', 'src/leveldb', 'src/secp256k1', 'src/crypto', # Native Ravencoin bloat
    'src/test', 'test', 'bench', # Testing takes too much context
    'doc', 'depends', 'build-aux', 'contrib', # Non-code artifacts
    'venv', '.git', 'node_modules', 'extracted_source', 'PATCHES'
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
    '.ico', '.webp', '.tiff', '.tif', '.bmp', '.svg', '.eps', '.ai',
    '.mp3', '.mp4', '.webm', '.ogg', '.flac', '.wav', '.wma',
    '.zip', '.tar', '.gz', '.bz2', '.xz', '.7z', '.rar',
    '.exe', '.dll', '.so', '.dylib', '.rpm', '.deb', '.msi',
    '.db', '.sql', '.sqlite', '.sqlite3', '.dbf', '.mdb', '.accdb',
    '.psd', '.xcf', '.indd', '.ai', '.cdr', '.svg', '.eps',
    '.bash', '.zsh', '.ksh', '.csh', '.tcsh', '.fish',
    ".onnx", ".onnx_data", ".pt", ".pth", ".zip", ".tar", ".gz", ".rar", ".7z",
    ".data", ".csv", ".xlsx", ".xls", ".db", ".sqlite", ".bak",
    ".backup", "package-lock.json", ".egg-info", ".egg", ".whl",
    ".tar.gz", ".tgz", ".zip.001", ".zip.002", ".zip.003",
    ".egg", ".egg-info", ".whl", ".tar.gz", ".tgz", ".zip.001",
    ".zip.002", ".zip.003", ".egg-info", ".whl", ".tar.gz", ".DS_Store", ".txt",
    ".map", ".min.js", ".min.css", ".test.js", ".spec.js", ".test.ts", ".spec.ts",
    "tsbuildinfo", ".min.js", ".map", ".test.js", ".spec.js", ".test.ts", ".spec.ts",
    ".icns", ".ico", ".cur", ".db", ".sqlite", ".sqlite3", ".bak", ".BAK",
    ".key", ".csr", ".crt", ".pem", ".der", ".pfx", ".p12"
]
DEFAULT_SOURCE_EXTENSIONS = [
    '.py', '.js', '.jsx', '.ts', '.tsx', 'mjs', 'cjs'  # Python and JavaScript/TypeScript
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
    """
    Creates a file containing a list of all included file paths and their sizes.

    Args:
        file_paths: A list of absolute file paths to analyze.
        output_folder: The folder where the file_sizes.txt will be saved.
        output_filename: The name of the output file.
    """
    os.makedirs(output_folder, exist_ok=True)
    output_path = os.path.join(output_folder, output_filename)

    print(f"Creating file size report at {output_path}...")
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            # Write header
            f.write("File Size Report (in bytes) sorted by size (largest first)\n")
            f.write("-" * 50 + "\n")

            # Get file sizes and sort the list
            file_size_list = []
            for file_path in file_paths:
                try:
                    size = os.path.getsize(file_path)
                    file_size_list.append((size, file_path))
                except FileNotFoundError:
                    # Handle case where file was deleted between getting list and checking size
                    print(f"Warning: File not found when checking size: {file_path}")
                except Exception as e:
                    print(f"Error getting size for {file_path}: {e}")

            file_size_list.sort(key=lambda x: x[0], reverse=True)

            # Write sorted data to file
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

def should_exclude(file_path,
                   excluded_folders_by_name,
                   excluded_folders_by_path,
                   excluded_extensions,
                   source_extensions,
                   included_files,
                   source_only_mode):
    """Determine if a file or folder should be excluded based on various criteria."""
    # Normalize path
    file_path = os.path.normpath(file_path)

    # If it's a directory, exclude it
    if os.path.isdir(file_path):
        return f"Skipping directory: {file_path}"

    # If we have a specific list of files to include, check against that first
    if included_files and file_path not in included_files:
        return f"Skipping {file_path} as it's not in the included files list."

    # Check if the file is in an excluded folder (by name)
    path_parts = Path(file_path).parts
    if any(folder.lower() in [part.lower() for part in path_parts] for folder in excluded_folders_by_name):
        return f"Excluding {file_path} due to being in an excluded folder."

    # Check if the file is in an excluded folder (by path)
    for excluded_path in excluded_folders_by_path:
        if os.path.commonpath([os.path.abspath(file_path), os.path.abspath(excluded_path)]) == os.path.abspath(excluded_path):
            return f"Excluding {file_path} due to being in excluded path: {excluded_path}"

    # Check if it's a backup file
    if is_backup_file(file_path):
        return f"Excluding {file_path} as it appears to be a backup file."

    # Check file extension
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    # Handle files without extensions (like 'Dockerfile')
    filename = os.path.basename(file_path)

    # In source-only mode, only include files with source extensions
    if source_only_mode:
        # Special handling for files without extensions (Dockerfile, etc.)
        if not ext and filename in [os.path.basename(ext) for ext in source_extensions if not ext.startswith('.')]:
            return None  # Include the file

        if ext not in source_extensions:
            return f"Excluding {file_path} in source-only mode - not a recognized source file."

    # Check against excluded extensions, handling multi-level extensions
    for excluded_ext in excluded_extensions:
        if file_path.lower().endswith(excluded_ext.lower()):
            return f"Excluding {file_path} due to excluded extension: {excluded_ext}"

    # File passes all checks, should be included
    return None

def run_folder_structure_script(args):
    """
    Run the get_folder_structure.py script with the appropriate arguments.

    Args:
        args: The parsed command line arguments from get_source.py

    Returns:
        True if successful, False otherwise
    """
    # Build command for get_folder_structure.py with appropriate arguments
    cmd = [sys.executable, "get_folder_structure.py"]

    # Add root folder
    if args.root:
        cmd.extend(["--root", args.root])

    # Add focus folder
    if args.focus:
        cmd.extend(["--focus", args.focus])

    # Add excluded folders
    if args.exclude_folders:
        cmd.extend(["--exclude-folders"])
        cmd.extend(args.exclude_folders)

    # Add excluded extensions
    if args.exclude_ext:
        cmd.extend(["--exclude-ext"])
        cmd.extend(args.exclude_ext)

    # Add custom output paths if specified
    if args.tree_output:
        cmd.extend(["--tree-output", args.tree_output])

    if args.path_output:
        cmd.extend(["--path-output", args.path_output])

    print(f"Running folder structure script: {' '.join(cmd)}")
    result = subprocess.run(cmd)

    return result.returncode == 0

def read_file_paths_from_file(file_path):
    """
    Read the list of file paths from the output of get_folder_structure.py.

    Args:
        file_path: Path to the file containing the full paths

    Returns:
        List of file paths
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            paths = [line.strip() for line in f.readlines()]

        # Filter out directory entries (ending with /)
        file_paths = [path for path in paths if not path.endswith('/')]
        return file_paths
    except Exception as e:
        print(f"Error reading file paths from {file_path}: {e}")
        return []

def clean_output_folder(output_folder):
    """
    Clean the output folder by removing all existing source code text files.

    Args:
        output_folder: The folder to clean
    """
    if os.path.exists(output_folder):
        print(f"Cleaning output folder: {output_folder}")
        file_count = 0
        for filename in os.listdir(output_folder):
            if filename.startswith("source_code_part") and filename.endswith(".txt"):
                file_path = os.path.join(output_folder, filename)
                try:
                    os.remove(file_path)
                    file_count += 1
                except Exception as e:
                    print(f"Error removing file {file_path}: {e}")

        print(f"Removed {file_count} previous source code files")

def shard_and_merge_source(files, output_folder=OUTPUT_FOLDER, max_char_limit=MAX_CHAR_LIMIT):
    """
    Read source files and merge them into sharded output files that stay under the token limit.

    Args:
        files: List of file paths to process
        output_folder: Folder to save the output files
        max_char_limit: Maximum characters per output file

    Returns:
        List of created output file paths
    """
    # Create output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)

    # Clean the output folder first to remove previous extractions
    clean_output_folder(output_folder)

    # Sort files by size to optimize packing
    files.sort(key=lambda f: os.path.getsize(f) if os.path.exists(f) else 0)

    current_shard = []
    current_char_count = 0
    file_count = 1
    output_files = []

    def save_shard(content, shard_number):
        """Helper to save a shard to disk."""
        output_file = os.path.join(output_folder, f"source_code_part{shard_number}.txt")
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

            # Get file extension for syntax highlighting
            _, ext = os.path.splitext(file_path)
            ext = ext.lstrip('.')

            # Map file extensions to markdown code block language
            lang_map = {
                'py': 'python',
                'js': 'javascript',
                'jsx': 'jsx',
                'ts': 'typescript',
                'tsx': 'tsx',
                'html': 'html',
                'css': 'css',
                'java': 'java',
                'c': 'c',
                'cpp': 'cpp',
                'go': 'go',
                'rs': 'rust',
                'rb': 'ruby',
                'php': 'php',
                'sh': 'bash',
                'bash': 'bash',
                'json': 'json',
                'yaml': 'yaml',
                'yml': 'yaml',
                'toml': 'toml',
                'md': 'markdown',
                'sql': 'sql',
                'xml': 'xml'
            }

            lang = lang_map.get(ext.lower(), '')

            # Read the file content
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                file_content = f.read()

            # Format the file with markdown code block
            rel_path = os.path.relpath(file_path, PROJECT_ROOT)

            # we are notw adding line numbers
            # formatted_content = f"### {rel_path}\n```{lang}\n{file_content}\n```\n\n"
            # Add line numbers
            lines_with_numbers = [
                f"{str(i+1).rjust(4)} | {line.rstrip()}"
                for i, line in enumerate(file_content.splitlines())
            ]
            numbered_content = '\n'.join(lines_with_numbers)

            formatted_content = f"### {rel_path}\n```{lang}\n{numbered_content}\n```\n\n"


            # Check if this would exceed the character limit
            if current_char_count + len(formatted_content) > max_char_limit:
                # Save current shard and start a new one
                save_shard(''.join(current_shard), file_count)
                file_count += 1
                current_shard = []
                current_char_count = 0

            # Add file to current shard
            current_shard.append(formatted_content)
            current_char_count += len(formatted_content)

        except Exception as e:
            print(f"Error processing file {file_path}: {e}")

    # Save any remaining content
    if current_shard:
        save_shard(''.join(current_shard), file_count)

    return output_files

def get_files_from_tree_or_direct(args):
    """
    Get the list of files to process, either from the file structure file or directly.

    Args:
        args: The parsed command line arguments

    Returns:
        List of file paths to process
    """
    # If specific files are provided, use those directly
    if args.files:
        # Convert to absolute paths
        return [os.path.abspath(os.path.join(args.root, f)) for f in args.files]

    # If we need to run the folder structure script
    if args.rebuild_tree or not os.path.exists(args.path_output):
        success = run_folder_structure_script(args)
        if not success:
            print("Error: Failed to run get_folder_structure.py")
            return []

    # Read files from the folder structure output
    return read_file_paths_from_file(args.path_output)

def main():
    """Main function to parse arguments and execute the script."""
    parser = argparse.ArgumentParser(description="Extract source code from a project.")

    # Add version information
    parser.add_argument('--version', action='version', version='Source Code Extractor v1.1.0')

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
    parser.add_argument("--max-chars", type=int, default=MAX_CHAR_LIMIT, help="Maximum characters per output file")

    # get_folder_structure.py specific options
    parser.add_argument("--rebuild-tree", action="store_true", help="Force rebuild of the folder structure")
    parser.add_argument("--tree-output", default="file_folder_tree.txt", help="Output file for tree structure")
    parser.add_argument("--path-output", default="file_folder_path.txt", help="Output file for path list")

    args = parser.parse_args()

    # Process excluded extensions
    excluded_extensions = DEFAULT_EXCLUDED_EXTENSIONS.copy()
    if args.exclude_ext:
        for ext in args.exclude_ext:
            if not ext.startswith('.'):
                ext = f".{ext}"
            excluded_extensions.append(ext.lower())

    # Process excluded folders
    excluded_folders = DEFAULT_EXCLUDED_FOLDERS.copy()
    if args.exclude_folders:
        excluded_folders.extend(args.exclude_folders)

    # Get the list of files to process
    files = get_files_from_tree_or_direct(args)

    if not files:
        print("No files found to process.")
        return 1

    # Apply additional filtering to files from the folder structure
    if not args.files:  # Only filter if we're not using explicitly provided files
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

        # Save to TXT files before proceeding
        save_file_list(included_files_list, os.path.join(args.output_folder, "included_files.txt"))
        save_file_list(excluded_files_list, os.path.join(args.output_folder, "excluded_files.txt"))

        files = included_files_list

        # NEW: Create the file size report
        save_file_sizes(files, args.output_folder)

    if not files:
        print("No files remain after filtering.")
        return 1

    # Create the sharded output files
    output_files = shard_and_merge_source(
        files,
        output_folder=args.output_folder,
        max_char_limit=args.max_chars
    )

    print(f"\nExtracted {len(files)} source files into {len(output_files)} output files.")
    print(f"Output saved to '{args.output_folder}' folder.")
    return 0

if __name__ == "__main__":
    sys.exit(main())