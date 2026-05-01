#!/usr/bin/env python3
"""
Syntax Error Detection and Auto-Fixing Module
Supports JavaScript/TypeScript, Python, Java, and C# with the most robust available tools.
"""

import os
import subprocess
import tempfile
import shutil
import logging
from pathlib import Path
import re # Added for whitespace normalization
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
from enum import Enum
import json
import ast
import sys

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Language(Enum):
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    PYTHON = "python"
    JAVA = "java"
    CSHARP = "csharp"
    UNKNOWN = "unknown"

@dataclass
class SyntaxError:
    file_path: str
    line: int
    column: int
    message: str
    language: Language
    severity: str = "error"

@dataclass
class FixResult:
    success: bool
    fixed_content: Optional[str] = None
    error_message: Optional[str] = None
    fixes_applied: List[str] = None
    tool_used: Optional[str] = None

class SyntaxErrorFixer:
    """
    Main class for detecting and fixing syntax errors across multiple languages
    """
    
    def __init__(self, working_dir: str = None):
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()
        self.temp_dir = None
        self.language_extensions = {
            '.js': Language.JAVASCRIPT,
            '.jsx': Language.JAVASCRIPT,
            '.ts': Language.TYPESCRIPT,
            '.tsx': Language.TYPESCRIPT,
            '.py': Language.PYTHON,
            '.java': Language.JAVA,
            '.cs': Language.CSHARP,
        }
        
    def __enter__(self):
        self.temp_dir = tempfile.mkdtemp(prefix="syntax_fixer_")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def detect_language(self, file_path: str) -> Language:
        """Detect the programming language based on file extension"""
        ext = Path(file_path).suffix.lower()
        return self.language_extensions.get(ext, Language.UNKNOWN)

    # --- Start of Missing Helper Functions from inflate_and_clean_patch.py ---
    def sanitize_string(self, content: str) -> str:
        """
        Removes common invisible/non-standard characters that can break parsers.
        Also handles some common Unicode whitespace.
        """
        if not isinstance(content, str):
            logger.debug(f"sanitize_string received non-string content: {type(content)}")
            return content
            
        # Replace non-breaking spaces, zero-width spaces, BOM
        content = content.replace('\u00a0', ' ') # Non-breaking space to regular space
        content = content.replace('\u200b', '') # Zero-width space
        content = content.replace('\u200c', '') # Zero-width non-joiner
        content = content.replace('\u200d', '') # Zero-width joiner
        content = content.replace('\ufeff', '') # BOM

        # Normalize line endings to LF
        content = content.replace('\r\n', '\n').replace('\r', '\n')
        
        # Optionally, ensure no more than two consecutive newlines (paragraph breaks)
        # This is often done by formatters, but a basic cleanup can help.
        # content = re.sub(r'\n{3,}', '\n\n', content)

        logger.debug(f"sanitize_string applied. Content length changed from {len(content)} to {len(content)}")
        return content

    def normalize_indentation_whitespace(self, content: str) -> str:
        """
        Normalizes leading whitespace: converts tabs to 4 spaces, replaces
        any mixture of spaces/tabs with canonical spaces.
        Preserves original line endings in multi-line strings.
        """
        if not isinstance(content, str):
            logger.debug(f"normalize_indentation_whitespace received non-string content: {type(content)}")
            return content

        lines = content.splitlines(keepends=True) # Keep original line endings
        normalized_lines = []
        for line in lines:
            # Handle Windows line endings if they persist, convert to LF for processing
            processed_line = line.replace('\r\n', '\n').replace('\r', '\n')
            
            # Use regex to replace leading tabs with 4 spaces and normalize existing leading whitespace
            # It identifies the leading whitespace block, converts tabs, and then ensures it's clean spaces.
            match = re.match(r"^([ \t]*)(.*)", processed_line)
            if match:
                leading_whitespace = match.group(1)
                rest_of_line = match.group(2)
                
                # Replace tabs with spaces in the leading whitespace
                normalized_leading_whitespace = leading_whitespace.replace('\t', '    ') # 4 spaces
                
                # Reconstruct the line. If `rest_of_line` ended with `\n`, it was kept by splitlines(keepends=True)
                normalized_lines.append(normalized_leading_whitespace + rest_of_line)
            else:
                normalized_lines.append(processed_line) # Should not happen if regex is fine

        return "".join(normalized_lines)

    def clean_trailing_whitespace(self, content: str) -> str:
        """
        Removes trailing whitespace from each line of the given content.
        Preserves original line endings for each line.
        """
        if not isinstance(content, str):
            logger.debug(f"clean_trailing_whitespace received non-string content: {type(content)}")
            return content

        lines = content.splitlines(keepends=True) # Keep original line endings
        cleaned_lines = []
        for line in lines:
            # rstrip() removes all trailing whitespace including spaces, tabs, and newlines
            # We add back the *original* newline characters if they existed.
            # This is robust because splitlines(keepends=True) preserves them.
            newline_match = re.search(r'(\r?\n|\r)$', line)
            if newline_match:
                newline_chars = newline_match.group(1)
                cleaned_line_without_newline_and_trailing_ws = line.rstrip('\r\n \t')
                cleaned_lines.append(cleaned_line_without_newline_and_trailing_ws + newline_chars)
            else:
                # No newline at end of line, just strip trailing whitespace
                cleaned_lines.append(line.rstrip(' \t'))
        return "".join(cleaned_lines)

    def align_snippet_indentation_to_file(self, snippet: str, target_file_path: str) -> str:
        """
        Attempts to align a raw code snippet's content to the indentation style
        found in the target file. It finds the first matching line (ignoring
        leading/trailing whitespace) and then uses the target file's indentation
        for the rest of the snippet's lines.

        Args:
            snippet (str): The code snippet to align.
            target_file_path (str): The path to the file whose indentation style to match.

        Returns:
            str: The snippet with its indentation adjusted, or the original snippet
                 if no suitable match is found or an error occurs.
        """
        logger.debug(f"Align: Entering align_snippet_indentation_to_file for {os.path.basename(target_file_path)}")

        try:
            with open(target_file_path, 'r', encoding='utf-8', errors='replace') as f:
                file_lines_raw = f.readlines()
        except Exception as e:
            logger.warning(f"Align: Could not read target file {target_file_path} for alignment: {e}. Returning original snippet.")
            return snippet

        # Sanitize and normalize file lines to find a robust match (ignoring only leading/trailing structural whitespace)
        # We need to keep *some* leading whitespace for matching, just normalize the characters.
        file_lines_processed_for_match = [
            self.normalize_indentation_whitespace(self.sanitize_string(line)).rstrip('\r\n').strip() # strip all for comparison
            for line in file_lines_raw
        ]

        # Sanitize and normalize snippet lines for robust matching
        snippet_lines_raw = snippet.splitlines()
        snippet_lines_processed_for_match = [
            self.normalize_indentation_whitespace(self.sanitize_string(line)).rstrip('\r\n').strip() # strip all for comparison
            for line in snippet_lines_raw
        ]

        if not snippet_lines_raw:
            logger.debug("Align: Snippet is empty. Returning as is.")
            return snippet

        logger.debug(f"Align: Snippet (match form): {repr(snippet_lines_processed_for_match[:3])}...")
        logger.debug(f"Align: File (match form, lines {len(file_lines_processed_for_match)}): {repr(file_lines_processed_for_match[max(0, file_lines_processed_for_match.index(snippet_lines_processed_for_match[0])) if snippet_lines_processed_for_match[0] in file_lines_processed_for_match else 0 : max(0, file_lines_processed_for_match.index(snippet_lines_processed_for_match[0])) + len(snippet_lines_processed_for_match) if snippet_lines_processed_for_match[0] in file_lines_processed_for_match else 3])}...")


        # Find the starting line of the snippet in the target file (using canonical forms for robust match)
        matched_start_index_in_file = -1
        for i in range(len(file_lines_processed_for_match) - len(snippet_lines_processed_for_match) + 1):
            window = file_lines_processed_for_match[i : i + len(snippet_lines_processed_for_match)]
            if window == snippet_lines_processed_for_match:
                matched_start_index_in_file = i
                break

        if matched_start_index_in_file != -1:
            logger.info(f"Align: Found canonical match at file line {matched_start_index_in_file + 1}.")
            reconstructed_snippet_lines = []
            
            # Determine the base indentation from the first matched line in the file
            first_matched_file_line_raw = file_lines_raw[matched_start_index_in_file]
            leading_ws_match = re.match(r"^[ \t]*", first_matched_file_line_raw)
            base_indentation = leading_ws_match.group(0) if leading_ws_match else ''
            
            # Reconstruct the snippet, applying the new base indentation
            for i, snippet_line_raw in enumerate(snippet_lines_raw):
                # Calculate the relative indentation of the snippet line
                # using a dummy marker to find actual first non-whitespace char
                temp_stripped_line = snippet_line_raw.lstrip(' \t')
                original_indent_len = len(snippet_line_raw) - len(temp_stripped_line)
                
                # Apply character canonicalization to the rest of the line's content
                sanitized_content = self.sanitize_string(temp_stripped_line).rstrip('\r\n')

                # Reconstruct line with base indentation + original relative indentation + content
                # This complex logic is to apply the *file's* chosen leading whitespace character (space vs tab)
                # and maintain the relative indentation *depth* from the snippet.
                # Since we don't know the exact tab-width of the snippet, this is an approximation.
                # A simpler approach (if the goal is consistent 4-space hard-coded indentation):
                # reconstructed_snippet_lines.append(base_indentation + self.normalize_indentation_whitespace(sanitized_content))
                
                # More robust: use the file's corresponding line if possible, otherwise use a guess
                if (matched_start_index_in_file + i) < len(file_lines_raw):
                    file_line_at_position = file_lines_raw[matched_start_index_in_file + i]
                    # Take the leading whitespace of the file's line
                    file_leading_ws_match = re.match(r"^[ \t]*", file_line_at_position)
                    file_leading_ws = file_leading_ws_match.group(0) if file_leading_ws_match else ''
                    
                    # Append the file's actual leading whitespace + the sanitized content of the snippet line
                    reconstructed_snippet_lines.append(file_leading_ws + sanitized_content)
                else:
                    # Fallback if snippet is longer than matched block (shouldn't happen often)
                    reconstructed_snippet_lines.append(base_indentation + sanitized_content)

            reconstructed_snippet = "\n".join(reconstructed_snippet_lines)
            logger.debug("Align: Reconstructed snippet based on file's indentation.")
            logger.debug(f"Align: Reconstructed snippet (repr): {repr(reconstructed_snippet)}")
            return reconstructed_snippet
        else:
            logger.warning("Align: Line-by-line canonical alignment failed. Returning original snippet.")
            return snippet # Return original snippet if no exact canonical match found

    # --- End of Missing Helper Functions ---

    def _check_python_syntax(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check Python syntax using AST"""
        errors = []
        try:
            ast.parse(content)
        except SyntaxError as e: # This is Python's built-in SyntaxError
            errors.append(SyntaxError(
                file_path=file_path,
                line=e.lineno or 0,
                column=e.offset or 0,
                message=str(e),
                language=Language.PYTHON
            ))
        except Exception as e:
            logger.error(f"Unexpected error checking Python syntax for {file_path}: {e}")
        
        return errors
    
    def _check_js_ts_syntax(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check JavaScript/TypeScript syntax using available tools"""
        errors = []
        
        # Try TypeScript compiler first for .ts/.tsx files
        if file_path.endswith(('.ts', '.tsx')):
            errors.extend(self._check_with_tsc(file_path, content))
        
        # Try ESLint for all JS/TS files
        # Only run ESLint if TSC didn't already find errors, or if it's a .js file
        if not errors or file_path.endswith(('.js', '.jsx')):
            eslint_errors = self._check_with_eslint(file_path, content)
            errors.extend(eslint_errors)
        
        # Try Prettier for basic syntax validation (it's often a good last-resort syntax checker)
        if not errors:  # Only if no other errors found so far
            prettier_errors = self._check_with_prettier(file_path, content)
            errors.extend(prettier_errors)
        
        return errors
    
    def _check_with_tsc(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check TypeScript syntax using tsc"""
        errors = []
        try:
            temp_file = os.path.join(self.temp_dir, os.path.basename(file_path))
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            result = subprocess.run(
                ['npx', 'tsc', '--noEmit', '--skipLibCheck', temp_file],
                capture_output=True,
                text=True,
                cwd=self.working_dir # Ensure working_dir is set for npx to find node_modules
            )
            
            if result.returncode != 0:
                # Parse TypeScript compiler output
                # tsc errors typically look like: path/to/file.ts(line,column): error TSxxxx: message
                for line in result.stderr.split('\n'): # tsc errors usually go to stderr
                    if '(error TS' in line: # Specific pattern for TS errors
                        try:
                            # Extract file path (before first '(')
                            file_part = line.split('(')[0].strip()
                            
                            # Extract coordinates (between first '(' and first ')')
                            coords_part = line.split('(')[1].split(')')[0]
                            line_num = 0
                            col_num = 0
                            if ',' in coords_part:
                                line_num_str, col_num_str = coords_part.split(',')
                                line_num = int(line_num_str)
                                col_num = int(col_num_str)
                            
                            # Extract message (after the first '): ')
                            message_part = line.split('): ', 1)[-1].strip()

                            errors.append(SyntaxError(
                                file_path=file_part, # Use parsed file_part for better accuracy
                                line=line_num,
                                column=col_num,
                                message=message_part,
                                language=Language.TYPESCRIPT
                            ))
                        except (ValueError, IndexError):
                            logger.warning(f"Failed to parse tsc error line: {line.strip()}")
                            errors.append(SyntaxError(
                                file_path=file_path, line=0, column=0,
                                message=f"Unparseable tsc error: {line.strip()}",
                                language=Language.TYPESCRIPT
                            ))
        except FileNotFoundError:
            logger.warning("TypeScript compiler (tsc) not found. Skipping TypeScript syntax check.")
        except Exception as e:
            logger.error(f"Error running TypeScript compiler for {file_path}: {e}")
        
        return errors
    
    def _check_with_eslint(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check JavaScript/TypeScript syntax using ESLint"""
        errors = []
        try:
            temp_file = os.path.join(self.temp_dir, os.path.basename(file_path))
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # ESLint requires a config file or --no-eslintrc
            # If `eslint.config.js` is in working_dir, it will find it.
            # Otherwise, you might need --no-eslintrc and a minimal inline config.
            # Assuming eslint.config.js is at self.working_dir
            result = subprocess.run(
                ['npx', 'eslint', '--format', 'json', temp_file],
                capture_output=True,
                text=True,
                cwd=self.working_dir # Ensure working_dir is set for npx to find node_modules
            )
            
            if result.stdout:
                try:
                    eslint_output = json.loads(result.stdout)
                    for file_result in eslint_output:
                        for message in file_result.get('messages', []):
                            if message.get('severity') == 2:  # 2 is ESLint error level
                                errors.append(SyntaxError(
                                    file_path=file_result.get('filePath', file_path),
                                    line=message.get('line', 0),
                                    column=message.get('column', 0),
                                    message=message.get('message', ''),
                                    language=Language.JAVASCRIPT if file_path.endswith(('.js', '.jsx')) else Language.TYPESCRIPT,
                                    severity="error" # ESLint severity 2 is error
                                ))
                            elif message.get('severity') == 1: # 1 is ESLint warning level
                                logger.debug(f"ESLint Warning: {file_result.get('filePath', file_path)}:{message.get('line', 0)}:{message.get('column', 0)} - {message.get('message', '')}")

                except json.JSONDecodeError:
                    logger.warning("Failed to parse ESLint output as JSON. Raw output: %s", result.stdout[:500])
                    errors.append(SyntaxError(
                        file_path=file_path, line=0, column=0,
                        message=f"ESLint output unparseable (might be syntax error): {result.stdout.strip()[:100]}...",
                        language=Language.JAVASCRIPT if file_path.endswith(('.js', '.jsx')) else Language.TYPESCRIPT
                    ))
            # If ESLint itself exits with a non-zero code due to unfixable errors,
            # its stderr might contain useful info if stdout is empty or unparseable.
            if result.returncode != 0 and result.stderr:
                 logger.error(f"ESLint exited with non-zero code: {result.returncode}. Stderr: {result.stderr.strip()}")
                 if not errors: # If no JSON errors were parsed, capture generic error
                    errors.append(SyntaxError(
                        file_path=file_path, line=0, column=0,
                        message=f"ESLint exited with errors: {result.stderr.strip()[:100]}...",
                        language=Language.JAVASCRIPT if file_path.endswith(('.js', '.jsx')) else Language.TYPESCRIPT
                    ))

        except FileNotFoundError:
            logger.warning("ESLint (npx eslint) not found. Skipping ESLint syntax check. Ensure Node.js and ESLint are installed.")
        except Exception as e:
            logger.error(f"Error running ESLint for {file_path}: {e}")
        
        return errors
    
    def _check_with_prettier(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check syntax using Prettier (--check mode)"""
        errors = []
        try:
            temp_file = os.path.join(self.temp_dir, os.path.basename(file_path))
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Prettier --check returns non-zero if formatting is needed or if syntax is bad.
            # It provides syntax errors in stderr.
            result = subprocess.run(
                ['npx', 'prettier', '--check', '--log-level', 'silent', temp_file], # Silent to avoid "Checking..." output
                capture_output=True,
                text=True,
                cwd=self.working_dir # Ensure working_dir is set for npx to find node_modules
            )
            
            if result.returncode != 0:
                if "SyntaxError" in result.stderr or "ParseError" in result.stderr:
                    # Prettier explicitly found a syntax error
                    error_message = ""
                    for line in result.stderr.split('\n'):
                        if "SyntaxError" in line or "ParseError" in line or (file_path.endswith('.tsx') and "TS" in line):
                            error_message += line.strip() + " " # Concatenate relevant error lines
                    errors.append(SyntaxError(
                        file_path=file_path,
                        line=0, # Prettier doesn't always give precise line/col for initial syntax errors in --check
                        column=0,
                        message=error_message.strip() or "Prettier reported a syntax error.",
                        language=Language.JAVASCRIPT if file_path.endswith(('.js', '.jsx')) else Language.TYPESCRIPT
                    ))
                elif "formatted" in result.stdout or "files left unchanged" in result.stdout:
                    # Prettier returned non-zero because files needed formatting, not a syntax error
                    logger.info(f"Prettier check: File {os.path.basename(file_path)} needs formatting but no syntax error detected.")
                else:
                    # Other unknown non-zero exit from prettier
                    logger.warning(f"Prettier check: Unexpected non-zero exit for {os.path.basename(file_path)}. Stderr: {result.stderr.strip()}")

        except FileNotFoundError:
            logger.warning("Prettier (npx prettier) not found. Skipping Prettier syntax check. Ensure Node.js and Prettier are installed.")
        except Exception as e:
            logger.error(f"Error running Prettier for {file_path}: {e}")
        
        return errors
    
    def _check_java_syntax(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check Java syntax using javac"""
        errors = []
        try:
            temp_file = os.path.join(self.temp_dir, os.path.basename(file_path))
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            result = subprocess.run(
                ['javac', '-d', self.temp_dir, temp_file], # -d compiles to temp_dir
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                # Parse javac error output
                # javac errors typically look like: file.java:line: error: message
                for line in result.stderr.split('\n'):
                    if temp_file in line and 'error:' in line: # Ensure it's an actual error line for our file
                        try:
                            parts = line.split(':')
                            if len(parts) >= 3:
                                # file.java:line: error: message
                                file_name_part = parts[0]
                                line_num_str = parts[1]
                                error_label = parts[2] # " error"
                                message = ':'.join(parts[3:]).strip() # Rest is the message
                                
                                errors.append(SyntaxError(
                                    file_path=file_name_part.strip(),
                                    line=int(line_num_str),
                                    column=0, # javac often doesn't give column
                                    message=message,
                                    language=Language.JAVA
                                ))
                        except (ValueError, IndexError):
                            logger.warning(f"Failed to parse javac error line: {line.strip()}")
                            errors.append(SyntaxError(
                                file_path=file_path, line=0, column=0,
                                message=f"Unparseable javac error: {line.strip()}",
                                language=Language.JAVA
                            ))
        except FileNotFoundError:
            logger.warning("Java compiler (javac) not found. Skipping Java syntax check. Ensure Java Development Kit (JDK) is installed and in PATH.")
        except Exception as e:
            logger.error(f"Error running Java compiler for {file_path}: {e}")
        
        return errors
    
    def _check_csharp_syntax(self, file_path: str, content: str) -> List[SyntaxError]:
        """Check C# syntax using dotnet build"""
        errors = []
        try:
            # Create a temporary C# project
            temp_project_dir = os.path.join(self.temp_dir, "temp_csharp_project")
            os.makedirs(temp_project_dir, exist_ok=True)
            
            # Create a minimal .csproj file
            csproj_content = """
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net6.0</TargetFramework>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
"""
            with open(os.path.join(temp_project_dir, "TempProject.csproj"), 'w') as f:
                f.write(csproj_content)
            
            # Copy the C# file
            temp_cs_file = os.path.join(temp_project_dir, os.path.basename(file_path))
            with open(temp_cs_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            result = subprocess.run(
                ['dotnet', 'build', '--verbosity', 'quiet', str(temp_project_dir)], # Pass project dir to build
                capture_output=True,
                text=True,
                cwd=self.working_dir # Use general working_dir for dotnet command
            )
            
            if result.returncode != 0:
                # Parse dotnet build error output from stdout (verbosity quiet often means errors go here)
                # Format: file.cs(line,col): error CODE: message
                for line in result.stdout.split('\n') + result.stderr.split('\n'):
                    if 'error' in line.lower() and temp_cs_file in line: # Filter for errors and our file
                        try:
                            # Split by ')' to get coordinates part, then by ':' for message
                            parts_before_msg = line.split('):', 1)
                            if len(parts_before_msg) > 1:
                                coords_part = parts_before_msg[0].split('(')[-1] # Get (line,col) part
                                message = parts_before_msg[1].strip() # The rest is the message

                                line_num = 0
                                col_num = 0
                                if ',' in coords_part:
                                    line_num_str, col_num_str = coords_part.split(',')
                                    line_num = int(line_num_str)
                                    col_num = int(col_num_str)

                                errors.append(SyntaxError(
                                    file_path=file_path, # Report original file_path
                                    line=line_num,
                                    column=col_num,
                                    message=message,
                                    language=Language.CSHARP
                                ))
                        except (ValueError, IndexError):
                            logger.warning(f"Failed to parse dotnet build error line: {line.strip()}")
                            errors.append(SyntaxError(
                                file_path=file_path, line=0, column=0,
                                message=f"Unparseable dotnet build error: {line.strip()}",
                                language=Language.CSHARP
                            ))
        except FileNotFoundError:
            logger.warning("dotnet not found. Skipping C# syntax check. Ensure .NET SDK is installed and in PATH.")
        except Exception as e:
            logger.error(f"Error running dotnet build for {file_path}: {e}")
        
        return errors
    
    def auto_fix_syntax_errors(self, file_path: str, content: str = None) -> FixResult:
        """
        Attempt to automatically fix syntax errors in the given file
        Returns the result of the fix attempt
        """
        language = self.detect_language(file_path)
        
        # Ensure content is always the latest passed content or read from file
        if content is None:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                return FixResult(success=False, error_message=f"Failed to read file for autofix: {e}")
        
        # Apply character-level sanitization before attempting any language-specific fixes
        sanitized_content = self.sanitize_string(content)

        if language == Language.PYTHON:
            return self._fix_python_syntax(file_path, sanitized_content)
        elif language in [Language.JAVASCRIPT, Language.TYPESCRIPT]:
            return self._fix_js_ts_syntax(file_path, sanitized_content)
        elif language == Language.JAVA:
            return self._fix_java_syntax(file_path, sanitized_content)
        elif language == Language.CSHARP:
            return self._fix_csharp_syntax(file_path, sanitized_content)
        else:
            return FixResult(success=False, error_message=f"Unsupported language for autofix: {file_path}")
    
    def _fix_python_syntax(self, file_path: str, content: str) -> FixResult:
        """Fix Python syntax errors using autopep8 and Black"""
        # Note: These tools primarily format, but autopep8's aggressive mode can fix some simple syntax errors.
        # Black is more for style.
        
        fixes_applied = []
        fixed_content_candidate = content
        
        # Try autopep8 first for basic fixes
        try:
            result = subprocess.run(
                ['autopep8', '--aggressive', '--aggressive', '-'],
                input=fixed_content_candidate, # Use current candidate
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0 and result.stdout:
                # Check if autopep8 made changes and if result is syntactically valid
                if result.stdout != fixed_content_candidate:
                    try:
                        ast.parse(result.stdout)
                        fixed_content_candidate = result.stdout
                        fixes_applied.append("autopep8 aggressive formatting")
                        logger.info(f"Python fix: Applied autopep8 to {os.path.basename(file_path)}.")
                    except SyntaxError:
                        logger.debug(f"Python fix: autopep8 changed content but still has syntax errors for {os.path.basename(file_path)}.")
                        pass # Still errors, continue to Black
                else:
                    logger.debug(f"Python fix: autopep8 made no changes to {os.path.basename(file_path)}.")
        except FileNotFoundError:
            logger.warning("autopep8 not found. Skipping autopep8 fix.")
        except Exception as e:
            logger.error(f"Error running autopep8 on {file_path}: {e}")
        
        # Try Black for formatting (less likely to fix syntax errors, but cleans style)
        try:
            # Write to temp file for Black as it often works better with actual files
            temp_file = Path(self.temp_dir) / os.path.basename(file_path)
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(fixed_content_candidate)

            # Black will modify the file in place or return non-zero if unable to parse (syntax error)
            result = subprocess.run(
                ['black', '--line-length', '120', str(temp_file)],
                capture_output=True,
                text=True,
                cwd=self.working_dir # Run from project root if config is there
            )
            
            # Black returns 0 for changes, 123 for no changes, non-zero for errors
            if result.returncode == 0 or result.returncode == 123:
                with open(temp_file, 'r', encoding='utf-8') as f:
                    blacked_content = f.read()

                if blacked_content != fixed_content_candidate:
                    try:
                        ast.parse(blacked_content)
                        fixed_content_candidate = blacked_content
                        fixes_applied.append("Black formatting")
                        logger.info(f"Python fix: Applied Black to {os.path.basename(file_path)}.")
                    except SyntaxError:
                        logger.debug(f"Python fix: Black changed content but introduced/still has syntax errors for {os.path.basename(file_path)}.")
                        # If Black breaks syntax, revert to previous candidate
                        fixed_content_candidate = content # Revert to original sanitized before black
                else:
                    logger.debug(f"Python fix: Black made no changes to {os.path.basename(file_path)}.")
            else:
                logger.warning(f"Python fix: Black exited with non-zero code {result.returncode} for {os.path.basename(file_path)}. Stderr: {result.stderr.strip()}")
                if "error" in result.stderr.lower(): # Black often indicates syntax error in stderr
                    # If black fails due to syntax, it means it couldn't format it.
                    pass # Don't update candidate, let final check decide.

        except FileNotFoundError:
            logger.warning("black not found. Skipping Black fix.")
        except Exception as e:
            logger.error(f"Error running Black on {file_path}: {e}")
        
        # Final check if any fixes were applied and if the content is now valid
        if fixes_applied:
            try:
                ast.parse(fixed_content_candidate)
                return FixResult(
                    success=True,
                    fixed_content=fixed_content_candidate,
                    fixes_applied=fixes_applied,
                    tool_used="Python formatter(s)"
                )
            except SyntaxError as e:
                return FixResult(success=False, error_message=f"Fixed content still has syntax errors: {e}", fixes_applied=fixes_applied)
            except Exception as e:
                return FixResult(success=False, error_message=f"Unexpected error validating fixed content: {e}", fixes_applied=fixes_applied)
        
        return FixResult(success=False, error_message="No Python syntax fixes could be applied or validated.")
    
    def _fix_js_ts_syntax(self, file_path: str, content: str) -> FixResult:
        """Fix JavaScript/TypeScript syntax errors using ESLint --fix and Prettier"""
        fixes_applied = []
        fixed_content_candidate = content
        
        # Try ESLint --fix first
        try:
            temp_file = Path(self.temp_dir) / os.path.basename(file_path)
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(fixed_content_candidate) # Write current candidate to temp file
            
            # ESLint will modify the file in place if fixes are applied.
            result = subprocess.run(
                ['npx', 'eslint', '--fix', str(temp_file)],
                capture_output=True,
                text=True,
                cwd=self.working_dir # Run from project root to find node_modules/.bin and config
            )
            
            # Read the potentially fixed file after ESLint run
            if os.path.exists(temp_file):
                with open(temp_file, 'r', encoding='utf-8') as f:
                    eslint_fixed_content = f.read()
                
                if eslint_fixed_content != fixed_content_candidate:
                    fixes_applied.append("ESLint auto-fix")
                    fixed_content_candidate = eslint_fixed_content
                    logger.info(f"JS/TS fix: Applied ESLint auto-fix to {os.path.basename(file_path)}.")
                else:
                    logger.debug(f"JS/TS fix: ESLint auto-fix made no changes to {os.path.basename(file_path)}.")

        except FileNotFoundError:
            logger.warning("ESLint (npx eslint) not found. Skipping ESLint auto-fix.")
        except Exception as e:
            logger.error(f"Error running ESLint --fix on {file_path}: {e}")
        
        # Always try Prettier for formatting and final syntax validation
        try:
            # Write current candidate to temp file for Prettier
            temp_file = Path(self.temp_dir) / os.path.basename(file_path)
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(fixed_content_candidate)

            # Prettier --write will format the file in place.
            # It will return non-zero if syntax is invalid.
            result = subprocess.run(
                ['npx', 'prettier', '--write', '--end-of-line', 'lf', str(temp_file)],
                capture_output=True,
                text=True,
                cwd=self.working_dir # Run from project root to find node_modules/.bin and config
            )
            
            if result.returncode == 0:
                # Read the formatted content from temp file
                with open(temp_file, 'r', encoding='utf-8') as f:
                    prettier_formatted_content = f.read()
                
                if prettier_formatted_content != fixed_content_candidate:
                    fixes_applied.append("Prettier formatting")
                    fixed_content_candidate = prettier_formatted_content
                    logger.info(f"JS/TS fix: Applied Prettier formatting to {os.path.basename(file_path)}.")
                else:
                    logger.debug(f"JS/TS fix: Prettier made no formatting changes to {os.path.basename(file_path)}.")
                
                # After Prettier, the content should be syntactically valid if fix was successful
                if fixes_applied: # Only return success if actual changes were made
                    # Re-check syntax after all fixes, using tsc if it's a TS file
                    remaining_errors = self._check_js_ts_syntax(file_path, fixed_content_candidate)
                    if not remaining_errors:
                        return FixResult(
                            success=True,
                            fixed_content=fixed_content_candidate,
                            fixes_applied=fixes_applied,
                            tool_used="ESLint/Prettier"
                        )
                    else:
                        # Prettier successfully ran, but other checkers still find errors
                        return FixResult(
                            success=False,
                            error_message=f"Syntax fixes applied, but remaining errors detected after formatting. First: {remaining_errors[0].message}",
                            fixed_content=fixed_content_candidate, # Return partially fixed content
                            fixes_applied=fixes_applied,
                            tool_used="ESLint/Prettier"
                        )
            else:
                # Prettier failed (non-zero exit code), likely due to syntax error
                error_message = f"Prettier failed (exit code {result.returncode}). Stderr: {result.stderr.strip()}"
                logger.error(f"JS/TS fix: {error_message} for {os.path.basename(file_path)}.")
                return FixResult(success=False, error_message=error_message, fixes_applied=fixes_applied, tool_used="Prettier")

        except FileNotFoundError:
            logger.warning("Prettier (npx prettier) not found. Skipping Prettier formatting.")
        except Exception as e:
            logger.error(f"Error running Prettier on {file_path}: {e}")
        
        return FixResult(success=False, error_message="No JavaScript/TypeScript syntax fixes could be applied or validated.", fixed_content=content) # Return original content if no fix
    
    def _fix_java_syntax(self, file_path: str, content: str) -> FixResult:
        """Fix Java syntax errors using Google Java Format"""
        fixes_applied = []
        fixed_content_candidate = content
        
        # Try Google Java Format
        try:
            temp_file = Path(self.temp_dir) / os.path.basename(file_path)
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(fixed_content_candidate)

            result = subprocess.run(
                ['java', '-jar', 'google-java-format-1.15.0-all-deps.jar', '--replace', str(temp_file)], # Path to JAR
                capture_output=True,
                text=True,
                cwd=self.working_dir # Or path to where the JAR is located
            )
            
            if result.returncode == 0:
                with open(temp_file, 'r', encoding='utf-8') as f:
                    java_formatted_content = f.read()

                if java_formatted_content != fixed_content_candidate:
                    fixes_applied.append("Google Java Format")
                    fixed_content_candidate = java_formatted_content
                    logger.info(f"Java fix: Applied Google Java Format to {os.path.basename(file_path)}.")
                    
                    # Re-check syntax after fix
                    remaining_errors = self._check_java_syntax(file_path, fixed_content_candidate)
                    if not remaining_errors:
                        return FixResult(
                            success=True,
                            fixed_content=fixed_content_candidate,
                            fixes_applied=fixes_applied,
                            tool_used="google-java-format"
                        )
                    else:
                        return FixResult(
                            success=False,
                            error_message=f"Fixed content still has syntax errors after Google Java Format: {remaining_errors[0].message}",
                            fixed_content=fixed_content_candidate,
                            fixes_applied=fixes_applied,
                            tool_used="google-java-format"
                        )
                else:
                    logger.debug(f"Java fix: Google Java Format made no changes to {os.path.basename(file_path)}.")
            else:
                error_message = f"Google Java Format failed (exit code {result.returncode}). Stderr: {result.stderr.strip()}"
                logger.error(f"Java fix: {error_message} for {os.path.basename(file_path)}.")
                return FixResult(success=False, error_message=error_message, fixes_applied=fixes_applied, tool_used="google-java-format")
                
        except FileNotFoundError:
            logger.warning("google-java-format.jar or java command not found. Skipping Java fix.")
        except Exception as e:
            logger.error(f"Error running google-java-format on {file_path}: {e}")
        
        return FixResult(success=False, error_message="No Java syntax fixes could be applied or validated.", fixed_content=content)
    
    def _fix_csharp_syntax(self, file_path: str, content: str) -> FixResult:
        """Fix C# syntax errors using dotnet format"""
        fixes_applied = []
        fixed_content_candidate = content
        
        try:
            # Create a temporary C# project
            temp_project_dir = os.path.join(self.temp_dir, "temp_csharp_project")
            os.makedirs(temp_project_dir, exist_ok=True)
            
            # Create a minimal .csproj file
            csproj_content = """
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net6.0</TargetFramework>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
"""
            with open(os.path.join(temp_project_dir, "TempProject.csproj"), 'w') as f:
                f.write(csproj_content)
            
            # Copy the C# file
            temp_cs_file = os.path.join(temp_project_dir, os.path.basename(file_path))
            with open(temp_cs_file, 'w', encoding='utf-8') as f:
                f.write(fixed_content_candidate)
            
            # Try dotnet format
            result = subprocess.run(
                ['dotnet', 'format', '--verbosity', 'quiet', str(temp_project_dir)], # Format the project
                capture_output=True,
                text=True,
                cwd=self.working_dir
            )
            
            if result.returncode == 0:
                # Read the formatted file
                with open(temp_cs_file, 'r', encoding='utf-8') as f:
                    dotnet_formatted_content = f.read()
                
                if dotnet_formatted_content != fixed_content_candidate:
                    fixes_applied.append("dotnet format")
                    fixed_content_candidate = dotnet_formatted_content
                    logger.info(f"C# fix: Applied dotnet format to {os.path.basename(file_path)}.")
                    
                    # Re-check syntax after fix
                    remaining_errors = self._check_csharp_syntax(file_path, fixed_content_candidate)
                    if not remaining_errors:
                        return FixResult(
                            success=True,
                            fixed_content=fixed_content_candidate,
                            fixes_applied=fixes_applied,
                            tool_used="dotnet format"
                        )
                    else:
                        return FixResult(
                            success=False,
                            error_message=f"Fixed content still has syntax errors after dotnet format: {remaining_errors[0].message}",
                            fixed_content=fixed_content_candidate,
                            fixes_applied=fixes_applied,
                            tool_used="dotnet format"
                        )
                else:
                    logger.debug(f"C# fix: dotnet format made no changes to {os.path.basename(file_path)}.")
            else:
                error_message = f"dotnet format failed (exit code {result.returncode}). Stderr: {result.stderr.strip()}"
                logger.error(f"C# fix: {error_message} for {os.path.basename(file_path)}.")
                return FixResult(success=False, error_message=error_message, fixes_applied=fixes_applied, tool_used="dotnet format")

        except FileNotFoundError:
            logger.warning("dotnet not found. Skipping C# fix.")
        except Exception as e:
            logger.error(f"Error running dotnet format on {file_path}: {e}")
        
        return FixResult(success=False, error_message="No C# syntax fixes could be applied or validated.", fixed_content=content)
    
    def process_file(self, file_path: str, content: str = None, auto_fix: bool = True) -> Dict:
        """
        Process a file: detect syntax errors and optionally attempt to fix them
        Returns a comprehensive result dictionary
        """
        result = {
            'file_path': file_path,
            'language': self.detect_language(file_path).value,
            'syntax_errors': [],
            'fix_attempted': False,
            'fix_result': None,
            'final_content': content
        }
        
        # Ensure content is always sanitized at the entry point of process_file
        if content is None:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content_read_from_file = f.read()
                content_to_process = self.sanitize_string(content_read_from_file)
            except Exception as e:
                logger.error(f"Failed to read and sanitize file {file_path}: {e}")
                result['fix_result'] = {'success': False, 'error_message': f"Failed to read/sanitize file: {e}"}
                return result
        else:
            content_to_process = self.sanitize_string(content)

        result['final_content'] = content_to_process # Initialize final_content with sanitized input
        
        # Check for syntax errors
        errors = self.check_syntax_errors(file_path, content_to_process)
        result['syntax_errors'] = [
            {
                'line': error.line,
                'column': error.column,
                'message': error.message,
                'severity': error.severity
            }
            for error in errors
        ]
        
        # If errors found and auto_fix is enabled, try to fix them
        if errors and auto_fix:
            result['fix_attempted'] = True
            fix_result = self.auto_fix_syntax_errors(file_path, content_to_process)
            result['fix_result'] = {
                'success': fix_result.success,
                'error_message': fix_result.error_message,
                'fixes_applied': fix_result.fixes_applied or [],
                'tool_used': fix_result.tool_used
            }
            
            if fix_result.success:
                result['final_content'] = fix_result.fixed_content
                # Re-check for errors after fix
                post_fix_errors = self.check_syntax_errors(file_path, fix_result.fixed_content)
                if post_fix_errors:
                    result['remaining_errors'] = [
                        {
                            'line': error.line,
                            'column': error.column,
                            'message': error.message,
                            'severity': error.severity
                        }
                        for error in post_fix_errors
                    ]
                    # If there are remaining errors, the overall fix attempt is considered a failure.
                    # This behavior ensures only truly clean code passes.
                    result['fix_result']['success'] = False
                    result['fix_result']['error_message'] = result['fix_result']['error_message'] or "Fixes applied, but errors remain."
                else:
                    logger.info(f"SyntaxFixer: All errors resolved for {os.path.basename(file_path)}.")
            
        return result


def main():
    """Example usage of the SyntaxErrorFixer"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Syntax Error Detection and Auto-Fixing Tool')
    parser.add_argument('file_path', help='Path to the file to check/fix')
    parser.add_argument('--no-fix', action='store_true', help='Only check for errors, do not attempt fixes')
    parser.add_argument('--working-dir', help='Working directory for tool execution')
    
    args = parser.parse_args()
    
    with SyntaxErrorFixer(working_dir=args.working_dir) as fixer:
        result = fixer.process_file(args.file_path, auto_fix=not args.no_fix)
        
        print(f"File: {result['file_path']}")
        print(f"Language: {result['language']}")
        print(f"Initial Syntax Errors Found: {len(result['syntax_errors'])}")
        
        if result['syntax_errors']:
            print("\nInitial Syntax Errors:")
            for error in result['syntax_errors']:
                print(f"  Line {error['line']}, Column {error['column']}: {error['message']} (Severity: {error['severity']})")
        
        if result['fix_attempted']:
            print(f"\nFix Attempted: {result['fix_result']['success']}")
            if result['fix_result']['success']:
                print(f"Tool Used: {result['fix_result']['tool_used']}")
                print(f"Fixes Applied: {', '.join(result['fix_result']['fixes_applied'])}")
                
                if 'remaining_errors' in result and result['remaining_errors']:
                    print(f"Remaining Errors: {len(result['remaining_errors'])}")
                    for error in result['remaining_errors']:
                        print(f"  Line {error['line']}, Column {error['column']}: {error['message']} (Severity: {error['severity']})")
                else:
                    print("All errors resolved after fix attempt.")
            else:
                print(f"Fix Failed: {result['fix_result']['error_message']}")
                if 'remaining_errors' in result and result['remaining_errors']:
                    print(f"Remaining Errors: {len(result['remaining_errors'])}")
                    for error in result['remaining_errors']:
                        print(f"  Line {error['line']}, Column {error['column']}: {error['message']} (Severity: {error['severity']})")
        else:
            if not result['syntax_errors']:
                print("\nNo initial syntax errors found.")


if __name__ == "__main__":
    main()