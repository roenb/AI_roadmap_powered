import os
import re
import json
import argparse
import datetime
import fnmatch
from typing import List, Dict, Tuple, Optional, Any, Union
import glob
from dataclasses import dataclass, field, asdict
from difflib import SequenceMatcher
import logging
from pathlib import Path
from functools import lru_cache
import concurrent.futures
from collections import defaultdict
import ast # Added for Python AST parsing

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('CodeFuzzySearch')

# Supported file extensions by language
SUPPORTED_EXTENSIONS = {
    'python': ['.py'],
    'javascript': ['.js', '.jsx', '.ts', '.tsx'],
    'java': ['.java'],
    'c': ['.c', '.h'],
    'cpp': ['.cpp', '.hpp', '.cc', '.hh'],
    'csharp': ['.cs'],
    'go': ['.go'],
    'ruby': ['.rb'],
    'php': ['.php'],
    'swift': ['.swift'],
    'rust': ['.rs'],
    'text': ['.txt', '.md', '.markdown'],
    'json': ['.json'],
    'yaml': ['.yml', '.yaml'],
    'html': ['.html', '.htm'],
    'css': ['.css', '.scss', '.sass'],
    'shell': ['.sh', '.bash']
}

# Flatten extensions list for easy lookups
ALL_SUPPORTED_EXTENSIONS = [ext for exts in SUPPORTED_EXTENSIONS.values() for ext in exts]

# Fix for Windows path issues with glob patterns
def fix_windows_path_pattern(pattern):
    """Convert glob pattern to work correctly on Windows."""
    # Replace forward slashes with backslashes for Windows
    if os.name == 'nt':  # Windows
        # Ensure double backslashes for escaping in Windows paths
        return pattern.replace('/', '\\\\')
    return pattern

# Regular expressions for identifying function/method definitions in various languages
FUNCTION_PATTERNS = {
    'python': r'(async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(.*?\)(\s*->.*?)?:',
    'javascript': r'(async\s+)?(function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)|([a-zA-Z_$][a-zA-Z0-9_$]*)\s*=\s*(async\s+)?\(.*?\)\s*=>|([a-zA-Z_$][a-zA-Z0-9_$]*)\s*:\s*(async\s+)?\(.*?\)\s*=>|([a-zA-Z_$][a-zA-Z0-9_$]*)\s*\(.*?\))\s*\{',
    'java': r'(public|protected|private|static|\s)+[\w\<\>\[\]]+\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*\([^\)]*\)\s*(\{|[^;])',
    'c': r'[\w\*]+\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^;]*\)\s*\{',
    'cpp': r'(public|protected|private|static|\s)*[\w\<\>\[\]]+\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^\)]*\)\s*(\{|const\s*\{|:[^;]*\{)',
    'csharp': r'(public|protected|private|static|virtual|override|\s)+[\w\<\>\[\]]+\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^\)]*\)\s*(\{|[^;])',
    'go': r'func\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^\)]*\)\s*(\(.*\)\s*)?\{',
    'ruby': r'def\s+([a-zA-Z_][a-zA-Z0-9_]*)((\(.*\))|(\s+.*)|())\s*($|;)',
    'php': r'(public|protected|private|static|\s)*function\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^\)]*\)\s*\{',
    'swift': r'func\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^\)]*\)\s*(->\s*.*\s*)?{',
    'rust': r'fn\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*(<.*>)?\s*\([^\)]*\)\s*(->\s*.*\s*)?(\{|where)',
    'shell': r'function\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(\s*\)\s*\{|([a-zA-Z_][a-zA-Z0-9_]*)\s*\(\s*\)\s*\{'
}

# For files that don't have functions like JSON or plain text
DEFAULT_PATTERN = r'^.*$'

@dataclass
class CodeSnippet:
    """Represents a code snippet found in a search."""
    file_path: str
    language: str
    line_number: int
    function_name: Optional[str] = None
    function_start_line: Optional[int] = None
    function_end_line: Optional[int] = None
    matched_text: str = ""
    context_before: List[str] = field(default_factory=list)
    context_after: List[str] = field(default_factory=list)
    snippet: str = ""
    snippet_start_line: Optional[int] = None # New field
    snippet_end_line: Optional[int] = None   # New field
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the snippet to a dictionary for JSON serialization."""
        return asdict(self)

class CodeFuzzySearch:
    """Main class for fuzzy searching source code."""
    
    def __init__(self, base_dir: str, context_lines: int = 2, max_workers: int = os.cpu_count()):
        """
        Initialize the fuzzy search engine.
        
        Args:
            base_dir: The base directory to search in
            context_lines: Number of context lines to include before and after matches
            max_workers: Maximum number of worker threads for parallel processing
        """
        self.base_dir = os.path.abspath(base_dir)
        self.context_lines = context_lines
        self.max_workers = max_workers
        logger.info(f"Initialized CodeFuzzySearch with base directory: {self.base_dir}")
    
    def get_file_language(self, file_path: str) -> str:
        """Determine the language of a file based on its extension."""
        ext = os.path.splitext(file_path)[1].lower()
        for lang, extensions in SUPPORTED_EXTENSIONS.items():
            if ext in extensions:
                return lang
        # Default to text for unknown extensions
        return "text"
    
    def get_function_pattern(self, language: str) -> str:
        """Get the regular expression pattern for functions in the given language."""
        return FUNCTION_PATTERNS.get(language, DEFAULT_PATTERN)

    def _get_python_function_or_class_bounds(self, file_content: str, target_line_idx: int) -> Tuple[Optional[str], Optional[int], Optional[int]]:
        """
        Uses AST to find the enclosing function or class for a given line in Python code.
        Also attempts to extend the snippet to include top-level imports.
        """
        try:
            tree = ast.parse(file_content)
            lines = file_content.split('\n')
            
            function_name = None
            function_start_line = None
            function_end_line = None
            
            # Find the smallest enclosing function/class
            enclosing_node = None
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    # Check if the target line falls within this node's lines
                    # AST line numbers are 1-based
                    if node.lineno -1 <= target_line_idx <= (node.end_lineno -1 if node.end_lineno else target_line_idx):
                        if enclosing_node is None or \
                           (node.lineno > enclosing_node.lineno and node.end_lineno < enclosing_node.end_lineno):
                            enclosing_node = node
            
            if enclosing_node:
                function_name = enclosing_node.name
                function_start_line = enclosing_node.lineno - 1 # Convert to 0-indexed
                function_end_line = (enclosing_node.end_lineno - 1) if enclosing_node.end_lineno else len(lines) - 1
                
                # Extend to include preceding decorators for functions/methods
                if hasattr(enclosing_node, 'decorator_list') and enclosing_node.decorator_list:
                    function_start_line = min(function_start_line, enclosing_node.decorator_list[0].lineno - 1)
                
                # Extend to include top-level imports before the function/class
                # Only if the function/class is near the top
                if function_start_line < 10: # Arbitrary heuristic for "near the top"
                    for i in range(function_start_line - 1, -1, -1):
                        line = lines[i].strip()
                        if line.startswith(('import ', 'from ')):
                            function_start_line = i
                        elif line and not line.startswith('#'): # Stop if non-import code is encountered
                            break

            return function_name, function_start_line, function_end_line

        except SyntaxError as e:
            logger.warning(f"Syntax error in Python file for AST parsing: {e}")
            return None, None, None
        except Exception as e:
            logger.warning(f"Error during Python AST parsing: {e}")
            return None, None, None
    
    @lru_cache(maxsize=1000)
    def find_function_bounds(self, file_content: str, line_number: int, language: str) -> Tuple[Optional[str], Optional[int], Optional[int]]:
        """
        Find the function containing the given line number.
        
        Args:
            file_content: The content of the file
            line_number: The line number (0-indexed) to find the enclosing function for
            language: The programming language of the file
            
        Returns:
            A tuple of (function_name, start_line_0_indexed, end_line_0_indexed)
        """
        if language == 'python':
            return self._get_python_function_or_class_bounds(file_content, line_number)

        # For other languages, use regex-based approach (existing logic)
        if language not in FUNCTION_PATTERNS:
            return None, None, None
            
        pattern = self.get_function_pattern(language)
        lines = file_content.split('\n')
        
        # Find all function definitions
        functions = []
        line_idx = 0
        while line_idx < len(lines):
            line = lines[line_idx]
            match = re.search(pattern, line)
            if match:
                function_name = None
                # Extract function name based on the pattern groups
                for group_idx in range(1, len(match.groups()) + 1):
                    if match.group(group_idx) and not match.group(group_idx).startswith(('async', 'function', '{')):
                        potential_name = match.group(group_idx).strip()
                        if potential_name and potential_name not in ['public', 'private', 'protected', 'static', 'virtual', 'override']:
                            function_name = potential_name
                            break
                
                # If we still don't have a function name, use a default
                if not function_name:
                    function_name = f"anonymous_function_at_line_{line_idx + 1}"
                
                # Find the end of the function by tracking braces
                start_line = line_idx
                end_line = None
                
                # For brace-based languages
                if language != 'python': # Already handled python above
                    brace_count = line.count('{') - line.count('}')
                    curr_idx = line_idx + 1
                    while curr_idx < len(lines) and brace_count > 0:
                        curr_line = lines[curr_idx]
                        brace_count += curr_line.count('{') - curr_line.count('}')
                        if brace_count == 0:
                            end_line = curr_idx
                            break
                        curr_idx += 1
                    
                    if end_line is None:
                        # If we couldn't find the end with braces, use a heuristic
                        end_line = min(line_idx + 50, len(lines) - 1) # Heuristic for end
                
                functions.append((function_name, start_line, end_line))
            line_idx += 1
        
        # Find which function contains our line
        for function_name, start_line, end_line in functions:
            if start_line <= line_number <= (end_line or len(lines)):
                return function_name, start_line, end_line
                
        return None, None, None
    
    def calculate_relevance(self, query: str, text: str) -> float:
        """Calculate relevance score between query and text using SequenceMatcher."""
        # Use difflib's SequenceMatcher for fuzzy matching
        matcher = SequenceMatcher(None, query.lower(), text.lower())
        return matcher.ratio()
    
    def search_file(self, file_path: str, query: str, threshold: float = 0.6) -> List[CodeSnippet]:
        """
        Search a single file for the query.
        
        Args:
            file_path: Path to the file to search
            query: The search query
            threshold: Minimum relevance score threshold
            
        Returns:
            List of CodeSnippet objects matching the query
        """
        try:
            logger.debug(f"Searching file: {file_path}")
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
                logger.debug(f"Read {len(content)} characters from {file_path}")
                if len(content) < 10:  # Arbitrary small size to check for empty/minimal files
                    logger.debug(f"File content is very small: {content}")
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return []
            
        lines = content.split('\n')
        language = self.get_file_language(file_path)
        results = []
        
        # Direct filename match boost
        filename = os.path.basename(file_path).lower()
        query_terms = query.lower().split()
        filename_match = any(term.lower() in filename for term in query_terms)
        
        if filename_match:
            logger.debug(f"Filename match boost for: {filename}")
            # Filename matches query - give it a boost
            filename_boost = 0.2
        else:
            filename_boost = 0
        
        # Simple sliding window approach
        window_size = min(10, len(lines))  # Adjust window size based on file size
        
        for i in range(len(lines) - window_size + 1):
            window_text = '\n'.join(lines[i:i+window_size])
            relevance = self.calculate_relevance(query, window_text) + filename_boost
            
            if relevance >= threshold:
                logger.debug(f"Match in {file_path} at line {i+1}, relevance: {relevance}")
                
                # Find the best line within the window
                best_line_idx = i
                best_line_score = 0
                
                for j in range(i, i+window_size):
                    line_score = self.calculate_relevance(query, lines[j])
                    if line_score > best_line_score:
                        best_line_score = line_score
                        best_line_idx = j
                
                # Get function information
                function_name, function_start_0_indexed, function_end_0_indexed = self.find_function_bounds(
                    content, best_line_idx, language
                )
                
                # Determine the actual snippet lines to capture
                snippet_start_line = None
                snippet_end_line = None
                
                if function_start_0_indexed is not None and function_end_0_indexed is not None:
                    # If a function/class is found, use its bounds for the snippet
                    snippet_lines_content = lines[function_start_0_indexed:function_end_0_indexed+1]
                    snippet_start_line = function_start_0_indexed
                    snippet_end_line = function_end_0_indexed
                else:
                    # If no function is found, just show the context around the matched line
                    # context lines are 0-indexed relative to matched line index
                    start_ctx = max(0, best_line_idx - self.context_lines)
                    end_ctx = min(len(lines) - 1, best_line_idx + self.context_lines)
                    snippet_lines_content = lines[start_ctx:end_ctx+1]
                    snippet_start_line = start_ctx
                    snippet_end_line = end_ctx
                
                snippet = CodeSnippet(
                    file_path=os.path.relpath(file_path, self.base_dir),
                    language=language,
                    line_number=best_line_idx + 1,  # 1-indexed for display
                    function_name=function_name,
                    function_start_line=None if function_start_0_indexed is None else function_start_0_indexed + 1,
                    function_end_line=None if function_end_0_indexed is None else function_end_0_indexed + 1,
                    matched_text=lines[best_line_idx],
                    context_before=lines[max(0, best_line_idx - self.context_lines):best_line_idx],
                    context_after=lines[best_line_idx+1:min(len(lines), best_line_idx + self.context_lines + 1)],
                    snippet='\n'.join(snippet_lines_content),
                    snippet_start_line=snippet_start_line + 1 if snippet_start_line is not None else None,
                    snippet_end_line=snippet_end_line + 1 if snippet_end_line is not None else None,
                    relevance_score=relevance
                )
                
                results.append(snippet)
                
                # Skip ahead to avoid duplicate matches
                i += window_size // 2
        
        # Sort by relevance
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Remove duplicate hits (same function)
        unique_results = []
        seen_functions = set()
        
        for result in results:
            key = f"{result.file_path}:{result.function_name}"
            if key not in seen_functions:
                seen_functions.add(key)
                unique_results.append(result)
        
        return unique_results
    
    def find_files(self, file_patterns: Optional[List[str]] = None, exclude_patterns: Optional[List[str]] = None) -> List[str]:
        """
        Find all files matching the given patterns.
        
        Args:
            file_patterns: List of glob patterns to include
            exclude_patterns: List of glob patterns to exclude
            
        Returns:
            List of file paths
        """
        if not file_patterns:
            # Default to all supported files
            patterns = [f"**/*{ext}" for ext in ALL_SUPPORTED_EXTENSIONS]
        else:
            patterns = file_patterns
            
        all_files = set()
        
        # Alternative path walking approach for Windows compatibility
        if os.name == 'nt' and any('**' in pattern for pattern in patterns):
            logger.debug("Using manual path walking for Windows compatibility")
            for root, dirs, files in os.walk(self.base_dir):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, self.base_dir)
                    
                    # Check if file matches any of the patterns
                    for pattern in patterns:
                        # Remove ** and convert to simple wildcard pattern for fnmatch
                        simple_pattern = pattern.replace('**/', '')
                        if fnmatch.fnmatch(file, simple_pattern):
                            logger.debug(f"  - Match: {full_path} (pattern: {pattern})")
                            all_files.add(full_path)
                            break
        else:
            # Standard glob approach
            for pattern in patterns:
                # Make the pattern relative to base_dir if it's not absolute
                if not os.path.isabs(pattern):
                    pattern = os.path.join(self.base_dir, pattern)
                
                logger.debug(f"Searching with pattern: {pattern}")
                
                try:
                    # Use glob to find files
                    glob_files = glob.glob(pattern, recursive=True)
                    logger.debug(f"Found {len(glob_files)} files for pattern {pattern}")
                    for file in glob_files:
                        logger.debug(f"  - Found: {file}")
                    
                    all_files.update(glob_files)
                except Exception as e:
                    logger.error(f"Error with glob pattern {pattern}: {e}")
                
                # Try direct file match if no results and pattern looks like a filename
                if '/' in pattern or '\\' in pattern:
                    potential_file = os.path.join(self.base_dir, os.path.basename(pattern))
                    if os.path.isfile(potential_file):
                        logger.debug(f"Direct file match: {potential_file}")
                        all_files.add(potential_file)
        
        # Apply exclusions
        if exclude_patterns:
            for pattern in exclude_patterns:
                if not os.path.isabs(pattern):
                    pattern = os.path.join(self.base_dir, pattern)
                
                exclude_files = set(glob.glob(pattern, recursive=True))
                all_files -= exclude_files
        
        # Filter to only include files we can process
        valid_files = []
        for file_path in all_files:
            if os.path.isfile(file_path) and os.access(file_path, os.R_OK):
                ext = os.path.splitext(file_path)[1].lower()
                filename = os.path.basename(file_path)
                
                # Check if any pattern matches exactly with the filename
                exact_filename_match = any(os.path.basename(pattern) == filename for pattern in patterns)
                
                if ext in ALL_SUPPORTED_EXTENSIONS or exact_filename_match:
                    valid_files.append(file_path)
                    logger.debug(f"Including file: {file_path}")
                else:
                    logger.debug(f"Skipping file with unsupported extension: {file_path}")
            else:
                if not os.path.isfile(file_path):
                    logger.debug(f"Not a file: {file_path}")
                else:
                    logger.debug(f"No read access: {file_path}")
        
        logger.info(f"Found {len(valid_files)} files to search")
        return valid_files
        return valid_files
    
    def search(self, 
               query: str, 
               file_patterns: Optional[List[str]] = None, 
               exclude_patterns: Optional[List[str]] = None,
               languages: Optional[List[str]] = None,
               threshold: float = 0.6,
               max_results: int = 100) -> List[CodeSnippet]:
        """
        Search for code matching the query.
        
        Args:
            query: The search query
            file_patterns: List of glob patterns for files to include
            exclude_patterns: List of glob patterns for files to exclude
            languages: List of languages to search in
            threshold: Minimum relevance score threshold
            max_results: Maximum number of results to return
            
        Returns:
            List of CodeSnippet objects matching the query
        """
        # Find all files to search
        files = self.find_files(file_patterns, exclude_patterns)
        
        # Filter by language if specified
        if languages:
            filtered_files = []
            for file_path in files:
                language = self.get_file_language(file_path)
                if language in languages:
                    filtered_files.append(file_path)
            files = filtered_files
        
        # Search files in parallel
        all_results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self.search_file, file_path, query, threshold): file_path
                for file_path in files
            }
            
            for future in concurrent.futures.as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    results = future.result()
                    all_results.extend(results)
                except Exception as e:
                    logger.error(f"Error searching file {file_path}: {e}")
        
        # Sort by relevance and limit results
        all_results.sort(key=lambda x: x.relevance_score, reverse=True)
        return all_results[:max_results]

    def search_and_print(self, 
                         query: str, 
                         file_patterns: Optional[List[str]] = None, 
                         exclude_patterns: Optional[List[str]] = None,
                         languages: Optional[List[str]] = None,
                         threshold: float = 0.6,
                         max_results: int = 100,
                         output_format: str = "text",
                         save_context: bool = False) -> None:
        """
        Search and print results to console.
        
        Args:
            query: The search query
            file_patterns: List of glob patterns for files to include
            exclude_patterns: List of glob patterns for files to exclude
            languages: List of languages to search in
            threshold: Minimum relevance score threshold
            max_results: Maximum number of results to return
            output_format: Output format (text or json)
            save_context: Whether to save context to a file
        """
        results = self.search(query, file_patterns, exclude_patterns, languages, threshold, max_results)
        
        if output_format == "json":
            print(json.dumps([r.to_dict() for r in results], indent=2))
            if save_context:
                self.save_context_to_file(query, results)
            return
        
        # Text output
        if not results:
            print(f"No results found for query: '{query}'")
            return
            
        print(f"Found {len(results)} results for query: '{query}'\n")
        
        for i, result in enumerate(results, 1):
            print(f"Result {i} - Relevance: {result.relevance_score:.2f}")
            print(f"File: {result.file_path}")
            print(f"Language: {result.language}")
            print(f"Line: {result.line_number}")
            
            if result.function_name:
                print(f"Function: {result.function_name} (Lines {result.function_start_line}-{result.function_end_line})")
            
            print("\nContext:")
            for line in result.context_before:
                print(f"  {line}")
            print(f"→ {result.matched_text}")
            for line in result.context_after:
                print(f"  {line}")
            
            print("\nSnippet (Lines {result.snippet_start_line}-{result.snippet_end_line}):")
            print("```")
            print(result.snippet)
            print("```")
            print("-" * 80)
            
        if save_context:
            self.save_context_to_file(query, results)
            
    def save_context_to_file(self, query: str, results: List[CodeSnippet]) -> None:
        """
        Save search results to a context file with timestamp for sorting.
        
        Args:
            query: The search query
            results: List of CodeSnippet results
        """
        # Create context directory if it doesn't exist
        context_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "context")
        os.makedirs(context_dir, exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        # Sanitize query for filename
        safe_query = re.sub(r'[\\/*?:"<>|]', "_", query)
        filename = f"{timestamp}_{safe_query[:50]}.txt"
        filepath = os.path.join(context_dir, filename)
        
        # Write results to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"Search Query: {query}\n")
            f.write(f"Timestamp: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Results: {len(results)}\n")
            f.write("=" * 80 + "\n\n")
            
            for i, result in enumerate(results, 1):
                f.write(f"Result {i} - Relevance: {result.relevance_score:.2f}\n")
                f.write(f"File: {result.file_path}\n")
                f.write(f"Language: {result.language}\n")
                f.write(f"Line: {result.line_number}\n")
                
                if result.function_name:
                    f.write(f"Function: {result.function_name} (Lines {result.function_start_line}-{result.function_end_line})\n")
                
                f.write("\nContext:\n")
                for line in result.context_before:
                    f.write(f"  {line}\n")
                f.write(f"→ {result.matched_text}\n")
                for line in result.context_after:
                    f.write(f"  {line}\n")
                
                f.write("\nSnippet (Lines {result.snippet_start_line}-{result.snippet_end_line}):\n")
                f.write("```\n")
                f.write(result.snippet)
                f.write("\n```\n")
                f.write("-" * 80 + "\n\n")
                
        logger.info(f"Context saved to {filepath}")


# API for integration with other tools
class CodeSearchAPI:
    """API wrapper for the CodeFuzzySearch class."""
    
    def __init__(self, base_dir: str, context_lines: int = 2):
        """Initialize the API with a base directory."""
        self.searcher = CodeFuzzySearch(base_dir, context_lines)
    
    def search(self, 
               query: str, 
               file_patterns: Optional[List[str]] = None, 
               exclude_patterns: Optional[List[str]] = None,
               languages: Optional[List[str]] = None,
               threshold: float = 0.6,
               max_results: int = 100,
               save_context: bool = False) -> List[Dict[str, Any]]:
        """
        API method to search for code.
        
        Args:
            query: The search query
            file_patterns: List of glob patterns for files to include
            exclude_patterns: List of glob patterns for files to exclude
            languages: List of languages to search in
            threshold: Minimum relevance score threshold
            max_results: Maximum number of results to return
            save_context: Whether to save context to a file
            
        Returns:
            List of dictionaries representing search results
        """
        results = self.searcher.search(
            query, file_patterns, exclude_patterns, languages, threshold, max_results
        )
        
        if save_context:
            self.searcher.save_context_to_file(query, results)
            
        return [r.to_dict() for r in results]


def main():
    """Command-line interface for the code fuzzy search tool."""
    parser = argparse.ArgumentParser(description="Fuzzy search source code across multiple languages")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--dir", "-d", default=".", help="Base directory to search in")
    parser.add_argument("--include", "-i", action="append", help="File patterns to include (glob)")
    parser.add_argument("--exclude", "-e", action="append", help="File patterns to exclude (glob)")
    parser.add_argument("--languages", "-l", action="append", help="Languages to search in")
    parser.add_argument("--context", "-c", type=int, default=2, help="Number of context lines")
    parser.add_argument("--threshold", "-t", type=float, default=0.6, help="Relevance threshold (0-1)")
    parser.add_argument("--max-results", "-m", type=int, default=100, help="Maximum number of results")
    parser.add_argument("--format", "-f", choices=["text", "json"], default="text", help="Output format")
    parser.add_argument("--workers", "-w", type=int, default=os.cpu_count(), help="Maximum worker threads")
    parser.add_argument("--save-context", "-s", action="store_true", help="Save context to file")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--list-files", action="store_true", help="Only list files that would be searched, don't perform search")
    
    args = parser.parse_args()
    
    if args.debug:
        logger.setLevel(logging.DEBUG)
        # Also add a console handler for better visibility
        console = logging.StreamHandler()
        console.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        console.setFormatter(formatter)
        logger.addHandler(console)
    
    searcher = CodeFuzzySearch(args.dir, args.context, args.workers)
    
    if args.list_files:
        files = searcher.find_files(args.include, args.exclude)
        print(f"Found {len(files)} files to search:")
        for file in files:
            print(f"  {file}")
        return
    
    searcher.search_and_print(
        args.query,
        args.include,
        args.exclude,
        args.languages,
        args.threshold,
        args.max_results,
        args.format,
        args.save_context
    )


if __name__ == "__main__":
    main()