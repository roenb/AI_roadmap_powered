import requests
import json
import csv
import pandas as pd
from datetime import datetime
import argparse
import sys
from typing import Dict, List, Any, Optional
import os
import base64
import yaml
import time # Ensure this is imported for polling logic
import re # Ensure this is imported if you're using it to extract task IDs

class SonarQubeExtractor:
    def __init__(self, sonar_url: str, token: str = None, username: str = None, password: str = None):
        """
        Initializes the SonarQubeExtractor with the base URL and authentication details.
        Requires either an API token or a username and password.
        """
        self.base_url = sonar_url.rstrip('/')
        self.session = requests.Session()

        # Assign constructor arguments to instance variables
        self.token = token
        self.username = username
        self.password = password

        # Set headers or auth based on which credentials are used
        self.headers = {}
        if self.token:
            # For token-based authentication, SonarQube often uses Basic Auth with token as username and empty password
            encoded = base64.b64encode(f"{self.token}:".encode()).decode()
            self.headers["Authorization"] = f"Basic {encoded}"
        elif self.username and self.password:
            self.session.auth = (self.username, self.password)
        else:
            raise ValueError("You must provide either a token or both username and password for SonarQube authentication.")

        self._test_connection()

    def _test_connection(self):
        """
        Tests the connection to the SonarQube API to ensure accessibility and authentication.
        """
        try:
            url = f"{self.base_url}/api/system/status"
            print(f"🌐 Testing SonarQube connection to {url}")
            response = self.session.get(url, headers=self.headers, timeout=10)
            response.raise_for_status() # Raise an HTTPError for bad responses (4xx or 5xx)
            print("✅ Connection to SonarQube successful.")
        except requests.exceptions.RequestException as e:
            print(f"❌ SonarQube connection test failed: {e}")
            raise # Re-raise the exception as connection is critical
        except Exception as e:
            print(f"❌ An unexpected error occurred during SonarQube connection test: {e}")
            raise

    def get_source_code_lines(self, file_key: str) -> List[str]:
        """
        Fetches the source code of a file line by line using the SonarQube API.
        'file_key' is typically the 'component' key from an issue.
        Returns a list of strings, where each string is a line of code.
        """
        url = f"{self.base_url}/api/sources/show"
        params = {'key': file_key}
        
        try:
            response = self.session.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            lines_data = response.json().get('sources', [])
            return [line_obj['code'] for line_obj in lines_data]
        except requests.exceptions.RequestException as e:
            print(f"⚠️ Warning: Could not fetch source code for file '{file_key}': {e}")
            return []
        except Exception as e:
            print(f"⚠️ An unexpected error occurred while fetching source code for '{file_key}': {e}")
            return []
            
    def get_project_metrics(self, project_key: str) -> Dict[str, Any]:
        """
        Extracts a comprehensive set of metrics for a given SonarQube project.
        Uses the /api/measures/component endpoint.
        """
        # Define a list of common and useful metrics to retrieve
        metrics = [
            'complexity', 'cognitive_complexity', 'function_complexity',
            'file_complexity', 'class_complexity',
            'ncloc', 'lines', 'statements', 'functions', 'classes',
            'files', 'directories',
            'duplicated_lines', 'duplicated_lines_density', 
            'duplicated_blocks', 'duplicated_files',
            'violations', 'blocker_violations', 'critical_violations',
            'major_violations', 'minor_violations', 'info_violations',
            'sqale_index',          # Technical Debt in minutes
            'sqale_debt_ratio',     # Technical Debt Ratio
            'sqale_rating',         # Maintainability Rating
            'code_smells', 
            'bugs', 'reliability_rating', # Reliability Rating
            'vulnerabilities', 'security_rating', 'security_hotspots', # Security Rating
            'coverage', 'line_coverage', 'branch_coverage',
            'uncovered_lines', 'uncovered_conditions',
            'comment_lines', 'comment_lines_density',
            'public_documented_api_density'
        ]
        
        url = f"{self.base_url}/api/measures/component"
        params = {
            'component': project_key,
            'metricKeys': ','.join(metrics) # Join metrics into a comma-separated string
        }
        
        try:
            response = self.session.get(url, params=params, headers=self.headers)
            response.raise_for_status() # Check for HTTP errors
            
            data = response.json()
            measures = {}
            
            # Parse the measures from the response
            for measure in data.get('component', {}).get('measures', []):
                measures[measure['metric']] = measure.get('value', '0') # Default to '0' if value is missing
            
            return measures
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching project metrics for '{project_key}': {e}")
            return {}
        except Exception as e:
            print(f"❌ An unexpected error occurred while processing metrics for '{project_key}': {e}")
            return {}
    
    def get_complexity_hotspots(self, project_key: str) -> List[Dict]:
        """
        Retrieves a list of files with the highest cyclomatic complexity,
        which are considered complexity hotspots.
        Uses the /api/measures/component_tree endpoint.
        """
        url = f"{self.base_url}/api/measures/component_tree"
        params = {
            'component': project_key,
            'metricKeys': 'complexity,cognitive_complexity,ncloc', # Metrics to retrieve for each component
            'qualifiers': 'FIL', # Filter for files only
            's': 'metric', # Sort by metric value
            'metricSort': 'complexity', # Sort by complexity metric
            'asc': 'false', # Descending order (highest complexity first)
            'ps': 100 # Page size (get top 100 files)
        }
        
        try:
            response = self.session.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            
            components = response.json().get('components', [])
            hotspots = []
            
            for comp in components:
                measures = {}
                for measure in comp.get('measures', []):
                    measures[measure['metric']] = measure.get('value', '0')
                
                # Only include files with complexity greater than 10 as hotspots
                if float(measures.get('complexity', '0')) > 10:
                    hotspots.append({
                        'file': comp.get('name'),
                        'path': comp.get('path'),
                        'complexity': measures.get('complexity', '0'),
                        'cognitive_complexity': measures.get('cognitive_complexity', '0'),
                        'lines_of_code': measures.get('ncloc', '0')
                    })
            
            return hotspots
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching complexity hotspots for '{project_key}': {e}")
            return []
        except Exception as e:
            print(f"❌ An unexpected error occurred while processing complexity hotspots for '{project_key}': {e}")
            return []
    
    def get_duplication_details(self, project_key: str) -> List[Dict]:
        """
        Retrieves detailed duplication information for a project.
        Attempts to use /api/duplications/show (direct API), falling back to
        file-level duplication metrics if the direct API fails or is unavailable.
        """
        url = f"{self.base_url}/api/duplications/show"
        params = {'key': project_key}
        
        try:
            response = self.session.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            # If the direct duplication API works, return its results
            return response.json().get('duplications', [])
        except requests.exceptions.HTTPError as e:
            # Fallback for HTTP errors (e.g., API not available in Community Edition)
            print(f"⚠️ Warning: Direct duplication API failed ({e}). Falling back to file-level duplications.")
            return self._get_files_with_duplications(project_key)
        except Exception as e:
            # Catch other unexpected errors and fall back
            print(f"An unexpected error occurred while fetching duplications: {e}. Falling back.")
            return self._get_files_with_duplications(project_key)
    
    def _get_files_with_duplications(self, project_key: str) -> List[Dict]:
        """
        Helper method to get files that have duplications based on metrics.
        Used as a fallback when /api/duplications/show is not available or fails.
        """
        url = f"{self.base_url}/api/measures/component_tree"
        params = {
            'component': project_key,
            'metricKeys': 'duplicated_lines,duplicated_lines_density,duplicated_blocks',
            'qualifiers': 'FIL', # Filter for files
            's': 'metric',
            'metricSort': 'duplicated_lines', # Sort by duplicated lines
            'asc': 'false', # Descending order
            'ps': 100 # Page size
        }
        
        try:
            response = self.session.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            
            components = response.json().get('components', [])
            duplications = []
            
            for comp in components:
                measures = {}
                for measure in comp.get('measures', []):
                    measures[measure['metric']] = measure.get('value', '0')
                
                if float(measures.get('duplicated_lines', '0')) > 0: # Only include if there are duplicated lines
                    duplications.append({
                        'file': comp.get('name'),
                        'path': comp.get('path'),
                        'duplicated_lines': measures.get('duplicated_lines', '0'),
                        'duplicated_density': measures.get('duplicated_lines_density', '0'),
                        'duplicated_blocks': measures.get('duplicated_blocks', '0')
                    })
            
            return duplications
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching file-level duplications for '{project_key}': {e}")
            return []
        except Exception as e:
            print(f"❌ An unexpected error occurred while processing file-level duplications for '{project_key}': {e}")
            return []

    def get_all_issues(self, project_key: str) -> List[Dict]:
        """
        Retrieves ALL issues for a project, handling pagination automatically.
        Requests additional fields like textRange and flows to facilitate
        code snippet extraction.
        """
        all_issues = []
        page_size = 500  # Max page size for /api/issues/search
        page_number = 1
        total_issues = -1 # Sentinel value to ensure the loop runs at least once
        
        print(f"Fetching all issues for project: {project_key}...")

        while total_issues == -1 or len(all_issues) < total_issues:
            url = f"{self.base_url}/api/issues/search"
            params = {
                'componentKeys': project_key,
                'ps': page_size,
                'p': page_number,
                'additionalFields': '_all,textRange,flows', # Request textRange and flows for snippets
                'facets': 'severities,types,rules,authors' # Include facets for summary info
            }
            
            try:
                response = self.session.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                issues_data = response.json()
                
                current_page_issues = issues_data.get('issues', [])
                all_issues.extend(current_page_issues) # Add issues from current page to the list
                
                total_issues = issues_data.get('total', 0) # Update total issues found
                
                print(f"  Fetched page {page_number}: {len(current_page_issues)} issues. Total fetched: {len(all_issues)}/{total_issues}")

                # Break if no more issues on this page or if total issues limit is reached
                if not current_page_issues or len(current_page_issues) < page_size:
                    break
                page_number += 1 # Move to the next page
            except requests.exceptions.RequestException as e:
                print(f"❌ Error fetching issues for project {project_key} (page {page_number}): {e}")
                break # Exit loop on error
            except Exception as e:
                print(f"❌ An unexpected error occurred while fetching issues for '{project_key}': {e}")
                break
        
        print(f"✅ Finished fetching issues. Total issues found: {len(all_issues)}")
        return all_issues

    def get_issues_by_severity(self, project_key: str) -> Dict[str, List]:
        """
        Retrieves issues categorized by severity. This is primarily for summary reporting
        and provides less comprehensive details per issue compared to `get_all_issues`.
        """
        severities = ['BLOCKER', 'CRITICAL', 'MAJOR', 'MINOR', 'INFO']
        all_issues_by_severity = {}
        
        for severity in severities:
            url = f"{self.base_url}/api/issues/search"
            params = {
                'componentKeys': project_key,
                'severities': severity,
                'ps': 500, # Page size, assuming not too many issues per severity for a quick summary
                'facets': 'rules,types' # Include some facets for filtering if needed
            }
            
            try:
                response = self.session.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                
                issues_data = response.json()
                issues = []
                
                for issue in issues_data.get('issues', []):
                    issues.append({
                        'rule': issue.get('rule'),
                        'severity': issue.get('severity'),
                        'type': issue.get('type'),
                        'component': issue.get('component'),
                        'line': issue.get('line'),
                        'message': issue.get('message'),
                        'effort': issue.get('effort', 'N/A') # Estimated remediation effort
                    })
                
                all_issues_by_severity[severity.lower()] = issues
            except requests.exceptions.RequestException as e:
                print(f"⚠️ Warning: Could not fetch {severity} issues for '{project_key}': {e}")
                all_issues_by_severity[severity.lower()] = [] # Return empty list on error
            except Exception as e:
                print(f"⚠️ An unexpected error occurred while fetching {severity} issues for '{project_key}': {e}")
                all_issues_by_severity[severity.lower()] = []
        
        return all_issues_by_severity

    def wait_for_task_completion(self, task_id: str, timeout_minutes: int = 5, poll_interval_seconds: int = 10) -> bool:
        """
        Polls the SonarQube Compute Engine API to wait for a specific analysis task to complete.
        Returns True if the task completes successfully within the timeout, False otherwise.
        This is crucial to ensure analysis results are ready before extraction.
        """
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60
        
        url = f"{self.base_url}/api/ce/task"
        params = {'id': task_id}
        
        while time.time() - start_time < timeout_seconds:
            try:
                response = self.session.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                task_status = response.json().get('task', {})
                
                status = task_status.get('status')
                
                if status == 'SUCCESS':
                    print(f"Task '{task_id}' finished with status: SUCCESS")
                    return True
                elif status == 'FAILED':
                    error_message = task_status.get('errorMessage', 'No error message provided.')
                    print(f"Task '{task_id}' finished with status: FAILED. Error: {error_message}")
                    return False
                elif status in ['PENDING', 'IN_PROGRESS']:
                    print(f"Task '{task_id}' status: {status}. Waiting...")
                    time.sleep(poll_interval_seconds)
                else:
                    print(f"Unknown task status '{status}' for task '{task_id}'. Waiting...")
                    time.sleep(poll_interval_seconds)

            except requests.exceptions.RequestException as e:
                print(f"Error checking task status for '{task_id}': {e}")
                time.sleep(poll_interval_seconds) # Wait before retrying on network errors
            except Exception as e:
                print(f"An unexpected error occurred while waiting for task '{task_id}': {e}")
                return False
        
        print(f"Timeout reached: Task '{task_id}' did not complete within {timeout_minutes} minutes.")
        return False


    def generate_comprehensive_report(self, project_key: str, output_dir: str = 'sonar_reports'):
        """
        Generates a comprehensive SonarQube analysis report for a given project,
        including metrics, complexity hotspots, duplications, and detailed issues with code snippets.
        Saves the report in various formats (JSON, YAML, CSV, Markdown) for different downstream uses.
        """
        print(f"\n--- Starting SonarQube Analysis for project: {project_key} ---")
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Get overall project metrics
        print("📊 Extracting overall metrics...")
        metrics = self.get_project_metrics(project_key)
        
        # 2. Get complexity hotspots
        print("🔥 Identifying complexity hotspots...")
        complexity_hotspots = self.get_complexity_hotspots(project_key)
        
        # 3. Get duplication details
        print("🔄 Analyzing code duplications...")
        duplications = self.get_duplication_details(project_key)
        
        # 4. Get ALL issues (with pagination and initial data for snippets)
        # This is the most comprehensive issue data, used for detailed analysis and LLM input.
        print("⚠️ Extracting ALL issues with snippet ranges...")
        all_raw_issues = self.get_all_issues(project_key)

        # 5. Get issues by severity (for summary in markdown, less comprehensive than all_raw_issues)
        # This is kept for the existing markdown report structure, as it provides a quick count per severity.
        print("📝 Categorizing issues by severity for summary...")
        issues_by_severity_summary = self.get_issues_by_severity(project_key)

        # --- NEW: Enrich issues with actual code snippets from SonarQube's source API ---
        print("✂️ Fetching code snippets for each issue...")
        issues_with_snippets = []
        file_source_cache = {} # Cache to avoid re-fetching the same file multiple times from API

        for issue in all_raw_issues:
            enriched_issue = issue.copy() # Start with a copy of the original issue data
            component_key = issue.get('component') # The file component key
            text_range = issue.get('textRange') # Contains startLine, endLine
            
            # Check if we have enough info to get a snippet
            if component_key and text_range and 'startLine' in text_range and 'endLine' in text_range:
                # Use cached source or fetch it from SonarQube API
                if component_key not in file_source_cache:
                    file_source_cache[component_key] = self.get_source_code_lines(component_key)
                
                file_lines = file_source_cache.get(component_key)

                if file_lines:
                    start_line_idx = text_range['startLine'] - 1 # Convert to 0-based index
                    end_line_idx = text_range['endLine'] - 1   # Convert to 0-based index

                    # Define context lines around the issue for better understanding by LLMs
                    context_lines_before = 2
                    context_lines_after = 2

                    # Calculate snippet boundaries, ensuring they are within file bounds
                    snippet_start_idx = max(0, start_line_idx - context_lines_before)
                    snippet_end_idx = min(len(file_lines) - 1, end_line_idx + context_lines_after)

                    # Extract the actual lines of code
                    snippet_lines = file_lines[snippet_start_idx : snippet_end_idx + 1]
                    
                    enriched_issue['codeSnippet'] = "\n".join(snippet_lines)
                    # Store the actual start line of the extracted snippet (1-based for display)
                    enriched_issue['snippetStartLine'] = snippet_start_idx + 1 
                else:
                    enriched_issue['codeSnippet'] = "N/A (could not retrieve source code)"
                    enriched_issue['snippetStartLine'] = text_range.get('startLine', 'N/A')
            else:
                enriched_issue['codeSnippet'] = "N/A (no textRange or component key)"
                enriched_issue['snippetStartLine'] = issue.get('line', 'N/A') # Fallback to primary line if no range

            issues_with_snippets.append(enriched_issue)
        
        # --- END NEW SNIPPET ENRICHMENT ---
        
        # Consolidate all report data into a single dictionary
        report_data = {
            'project': project_key,
            'analysis_date': datetime.now().isoformat(),
            'overall_metrics': metrics,
            'complexity_hotspots': complexity_hotspots,
            'duplications': duplications,
            'issues_by_severity_summary': issues_by_severity_summary, # For markdown summary
            'all_issues_raw': all_raw_issues, # Keep original raw issues if needed for debugging/reference
            'issues_with_snippets': issues_with_snippets # The enriched issues with snippets
        }
        
        # Save JSON report containing all issues with snippets
        print("💾 Saving comprehensive JSON report for all issues with snippets...")
        issues_json_file = f"{output_dir}/{project_key}_all_issues_with_snippets_{timestamp}.json"
        with open(issues_json_file, 'w', encoding='utf-8') as f:
            json.dump(issues_with_snippets, f, indent=2) # Save the enriched issues
        print(f"  Saved all issues with snippets JSON to: {issues_json_file}")

        # Save YAML report containing all issues with snippets
        print("💾 Saving comprehensive YAML report for all issues with snippets...")
        issues_yaml_file = f"{output_dir}/{project_key}_all_issues_with_snippets_{timestamp}.yaml"
        self._save_yaml_report(issues_with_snippets, issues_yaml_file) # Save the enriched issues
        print(f"  Saved all issues with snippets YAML to: {issues_yaml_file}")

        # Save the full comprehensive report (including metrics, hotspots, etc.)
        full_report_json_file = f"{output_dir}/{project_key}_full_analysis_{timestamp}.json"
        with open(full_report_json_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2) # This now includes issues_with_snippets
        print(f"  Saved full analysis JSON to: {full_report_json_file}")
        
        # Generate other reports in different formats
        self._generate_csv_reports(report_data, output_dir, timestamp) # This now includes snippets in CSV
        self._generate_markdown_report(report_data, output_dir, timestamp)
        self._save_llm_input_summary(project_key, report_data, output_dir, timestamp)

        print(f"✅ All reports generated in {output_dir}/")
        return report_data
    
    def _save_yaml_report(self, data: Any, output_path: str):
        """Helper to save data as YAML."""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # Use default_flow_style=False for block style, sort_keys=False to preserve order
                yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        except Exception as e:
            print(f"❌ Error saving YAML report to {output_path}: {e}")

    def _generate_csv_reports(self, data: Dict, output_dir: str, timestamp: str):
        """
        Generates CSV reports for complexity hotspots, duplications, and issues.
        The issues CSV now includes the 'codeSnippet' and 'snippetStartLine'.
        """
        project_key = data['project']
        
        # Complexity hotspots CSV
        if data['complexity_hotspots']:
            df_complexity = pd.DataFrame(data['complexity_hotspots'])
            df_complexity.to_csv(f"{output_dir}/{project_key}_complexity_hotspots_{timestamp}.csv", index=False)
            print(f"  Saved complexity hotspots CSV to: {output_dir}/{project_key}_complexity_hotspots_{timestamp}.csv")
        
        # Duplications CSV
        if data['duplications']:
            df_duplications = pd.DataFrame(data['duplications'])
            df_duplications.to_csv(f"{output_dir}/{project_key}_duplications_{timestamp}.csv", index=False)
            print(f"  Saved duplications CSV to: {output_dir}/{project_key}_duplications_{timestamp}.csv")
        
        # Issues CSV (using the comprehensive issues with snippets)
        if data['issues_with_snippets']:
            # Define columns for the CSV. 'codeSnippet' is included.
            issue_columns = [
                'key', 'rule', 'severity', 'type', 'message', 
                'component', 'line', 'snippetStartLine', 'codeSnippet', 'effort', 'tags'
                # Add other issue fields as needed
            ]
            # Filter to only include columns that exist in the DataFrame to prevent errors
            filtered_columns = [col for col in issue_columns if col in data['issues_with_snippets'][0]] if data['issues_with_snippets'] else []
            
            df_issues = pd.DataFrame(data['issues_with_snippets'], columns=filtered_columns)
            csv_output_path = f"{output_dir}/{project_key}_all_issues_with_snippets_{timestamp}.csv"
            df_issues.to_csv(csv_output_path, index=False)
            print(f"  Saved all issues with snippets CSV to: {csv_output_path}")

    def _generate_markdown_report(self, data: Dict, output_dir: str, timestamp: str):
        """
        Generates a summary report in Markdown format, now including detailed issues
        with code snippets.
        """
        project_key = data['project']
        metrics = data['overall_metrics']
        
        report = f"""# Code Quality Analysis Report
**Project:** {project_key}  
**Analysis Date:** {data['analysis_date']}

## 📊 Overall Metrics

### Code Size
- **Lines of Code:** {metrics.get('ncloc', 'N/A')}
- **Total Lines:** {metrics.get('lines', 'N/A')}
- **Files:** {metrics.get('files', 'N/A')}
- **Functions:** {metrics.get('functions', 'N/A')}
- **Classes:** {metrics.get('classes', 'N/A')}

### Complexity
- **Cyclomatic Complexity:** {metrics.get('complexity', 'N/A')}
- **Cognitive Complexity:** {metrics.get('cognitive_complexity', 'N/A')}

### Code Duplications
- **Duplicated Lines:** {metrics.get('duplicated_lines', 'N/A')}
- **Duplication Density:** {metrics.get('duplicated_lines_density', 'N/A')}%
- **Duplicated Blocks:** {metrics.get('duplicated_blocks', 'N/A')}

### Quality Issues (Summary)
- **Total Issues (Overall):** {len(data['issues_with_snippets']) if data['issues_with_snippets'] else metrics.get('violations', 'N/A')}
- **Blocker:** {metrics.get('blocker_violations', 'N/A')}
- **Critical:** {metrics.get('critical_violations', 'N/A')}
- **Major:** {metrics.get('major_violations', 'N/A')}
- **Code Smells:** {metrics.get('code_smells', 'N/A')}
- **Bugs:** {metrics.get('bugs', 'N/A')}
- **Vulnerabilities:** {metrics.get('vulnerabilities', 'N/A')}

### Maintainability
- **Technical Debt:** {metrics.get('sqale_index', 'N/A')} minutes
- **Debt Ratio:** {metrics.get('sqale_debt_ratio', 'N/A')}%
- **Maintainability Rating:** {metrics.get('sqale_rating', 'N/A')}

## 🔥 Top Complexity Hotspots
"""
        
        if data['complexity_hotspots']:
            for i, hotspot in enumerate(data['complexity_hotspots'][:10], 1): # Limit to top 10 for markdown
                report += f"\n{i}. **{hotspot.get('file', 'N/A')}**\n"
                report += f"  - Cyclomatic Complexity: {hotspot.get('complexity', 'N/A')}\n"
                report += f"  - Cognitive Complexity: {hotspot.get('cognitive_complexity', 'N/A')}\n"
                report += f"  - Lines of Code: {hotspot.get('lines_of_code', 'N/A')}\n"
        else:
            report += "No significant complexity hotspots found.\n"
        
        report += "\n## 🔄 Duplication Summary\n"
        if data['duplications']:
            report += f"Found {len(data['duplications'])} files with duplications\n\n"
            for dup in data['duplications'][:10]: # Limit to top 10 for markdown
                report += f"- **{dup.get('file', 'N/A')}**: {dup.get('duplicated_lines', 'N/A')} duplicated lines ({dup.get('duplicated_density', 'N/A')}%) - Blocks: {dup.get('duplicated_blocks', 'N/A')}\n"
        else:
            report += "No significant duplications found.\n"
        
        report += "\n## ⚠️ Issues Summary (by Severity)\n"
        # Display counts per severity based on the summary data
        if data['issues_by_severity_summary']:
            for severity_level in ['blocker', 'critical', 'major', 'minor', 'info']:
                issues_list = data['issues_by_severity_summary'].get(severity_level, [])
                if issues_list:
                    report += f"- **{severity_level.upper()}**: {len(issues_list)} issues\n"
        else:
            report += "No issues summary by severity available.\n"
        
        # --- NEW: Add detailed issues with snippets to markdown report ---
        report += "\n## 📋 Detailed Issues with Code Snippets\n"
        if data['issues_with_snippets']:
            for i, issue in enumerate(data['issues_with_snippets'][:20], 1): # Limit to top 20 issues for markdown readability
                report += f"\n### {i}. {issue.get('severity', 'N/A')} - {issue.get('message', 'No message')}\n"
                report += f"- **Rule:** {issue.get('rule', 'N/A')}\n"
                report += f"- **File:** `{issue.get('component', 'N/A')}`\n"
                report += f"- **Line:** {issue.get('line', 'N/A')}\n"
                if 'snippetStartLine' in issue and issue['snippetStartLine'] != 'N/A':
                    report += f"- **Snippet Start Line:** {issue['snippetStartLine']}\n"
                report += f"- **Type:** {issue.get('type', 'N/A')}\n"
                if 'codeSnippet' in issue and issue['codeSnippet'] != "N/A (no textRange or component key)":
                    report += f"```\n{issue['codeSnippet']}\n```\n"
                else:
                    report += "- **Snippet:** N/A\n"
        else:
            report += "No detailed issues found with snippets.\n"
        # --- END NEW ---

        report += f"""

## 🎯 Refactoring Recommendations

### High Priority
1. **Address Complexity Hotspots**: Focus on files with complexity > 15 to improve readability and maintainability.
2. **Eliminate Critical/Blocker Issues**: Prioritize fixing security vulnerabilities and major bugs as they pose significant risks.
3. **Reduce Code Duplication**: Target files with >5% duplication to reduce maintenance burden and potential for bugs.

### Medium Priority
1. **Improve Test Coverage**: Current coverage: {metrics.get('coverage', 'N/A')}% - Aim for higher coverage to ensure code reliability.
2. **Add Documentation**: Comment density: {metrics.get('comment_lines_density', 'N/A')}% - Improve code understanding by adding more comments.
3. **Fix Code Smells**: {metrics.get('code_smells', 'N/A')} issues to address - Clean up code smells to improve code quality and future maintainability.

### Maintenance
1. **Monitor Technical Debt**: Keep debt ratio below 5% to prevent accumulation of future maintenance costs.
2. **Regular Code Reviews**: Conduct regular code reviews focusing on maintainability and quality ratings.
3. **Continuous Integration**: Set up quality gates in your CI pipeline to prevent new issues from being introduced.

---
*Report generated by SonarQube Metrics Extractor*
"""
        
        markdown_output_path = f"{output_dir}/{project_key}_summary_{timestamp}.md"
        with open(markdown_output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"  Saved Markdown summary to: {markdown_output_path}")

    def _save_llm_input_summary(self, project_key: str, report_data: Dict, output_dir: str, timestamp: str):
        """
        Prepares and saves a simplified JSON summary suitable for LLM-based patch generation.
        This includes key issue details and, importantly, the extracted code snippets.
        """
        llm_issues_for_summary = []
        for issue in report_data.get("issues_with_snippets", []):
            llm_issues_for_summary.append({
                "key": issue.get("key"),
                "rule": issue.get("rule"),
                "severity": issue.get("severity"),
                "type": issue.get("type"),
                "message": issue.get("message"),
                "component": issue.get("component"), # File key
                "line": issue.get("line"), # Primary line of the issue as reported by SonarQube
                "codeSnippet": issue.get("codeSnippet", "N/A"), # The extracted code snippet
                "snippetStartLine": issue.get("snippetStartLine"), # The actual start line of the extracted snippet
                "tags": issue.get("tags", []), # Important for categorization (e.g., security, cwe)
                "debt": issue.get("effort", "0min") # Estimated remediation effort
                # Add any other fields from the issue object that are relevant for your LLM context
            })

        llm_summary = {
            "project": project_key,
            "analysis_date": report_data["analysis_date"],
            "metrics_summary": report_data.get("overall_metrics", {}),
            "complexity_hotspots": report_data.get("complexity_hotspots", []),
            "duplication_summary": report_data.get("duplications", []),
            "issues": llm_issues_for_summary # Pass the enriched issue list for LLM input
        }

        output_path = os.path.join(output_dir, f"{project_key}_llm_input_{timestamp}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(llm_summary, f, indent=2)

        print(f"📄 LLM input summary saved to: {output_path}")
