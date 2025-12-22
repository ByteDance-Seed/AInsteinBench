#!/usr/bin/env python3
"""
Convert Einstein Toolkit Cactus dataset to seed.swalm.multi_swe_rl format.

Reads: einsteintoolkit__Cactus_dataset.jsonl
Outputs: Properly formatted dataset with workdir, json_dump, and resolved_issues
"""
import json
import re
from pathlib import Path
from typing import Any, Dict, List


def read_jsonl(p: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception as e:
                rows.append({"_raw_line": line, "_parse_error": str(e)})
    return rows


def extract_patch_info(patch_text: str) -> tuple:
    """Extract file information and line counts from a git diff patch."""
    changed_files = []
    added_lines = 0
    deleted_lines = 0
    new_files = 0
    
    if not patch_text:
        return changed_files, 0, 0, 0
    
    file_sections = re.split(r'\ndiff --git ', patch_text)
    
    for section in file_sections:
        if not section.strip():
            continue
            
        file_match = re.search(r'a/(.*?)\s+b/(.*?)(?:\n|$)', section)
        if file_match:
            filename = file_match.group(2)
            if filename and filename not in changed_files:
                changed_files.append(filename)
        
        if 'new file mode' in section or '\n--- /dev/null' in section:
            new_files += 1
        
        for line in section.split('\n'):
            if line.startswith('+') and not line.startswith('+++'):
                added_lines += 1
            elif line.startswith('-') and not line.startswith('---'):
                deleted_lines += 1
    
    return changed_files, added_lines + deleted_lines, new_files


def create_image_key(org: str, repo: str, number: int) -> Dict[str, Any]:
    """Create image_key for Einstein Toolkit."""
    return {
        "nydus_image": None,
        "oci_image": f"__masked_for_sensitive_information__/{org.lower()}_{repo.lower()}:pr-{number}",
        "volcanic_image": None,
    }


def create_json_dump(row: Dict[str, Any]) -> str:
    """Create comprehensive json_dump following pyscf format."""
    org = row.get('org', 'einsteintoolkit')
    repo = row.get('repo', 'Cactus')
    number = row.get('number', 1)
    
    # Extract patch info
    fix_files, fix_lines, new_files = extract_patch_info(row.get('fix_patch', ''))
    test_files, test_lines, _ = extract_patch_info(row.get('test_patch', ''))
    
    # Valid suffixes for C++/Fortran/Python files
    valid_suffixes = ['.c', '.cc', '.cpp', '.h', '.hh', '.hpp', '.F', '.f', '.f90', '.py']
    fix_files_not_in_suffix = [f for f in fix_files if not any(f.endswith(ext) for ext in valid_suffixes)]
    test_files_not_in_suffix = [f for f in test_files if not any(f.endswith(ext) for ext in valid_suffixes + ['.txt', '.md'])]
    
    json_dump_obj = {
        "org": org,
        "repo": repo,
        "number": number,
        "state": row.get('state', 'open'),
        "title": row.get('title', ''),
        "body": row.get('body', ''),
        "base": row.get('base', {"label": f"{org}:main", "ref": "main", "sha": row.get('base_commit', 'HEAD')}),
        "resolved_issues": row.get('resolved_issues', []),
        "fix_patch": row.get('fix_patch', ''),
        "test_patch": row.get('test_patch', ''),
        "tag": row.get('tag', ''),
        "number_interval": row.get('number_interval', ''),
        "lang": row.get('lang', row.get('language', 'cpp')),
        "language": row.get('language', row.get('lang', 'cpp')),
        "instance_id": f"{org}__{repo}_{number}".lower(),
        "fixed_tests": row.get('fixed_tests', {}),
        "p2p_tests": row.get('p2p_tests', {}),
        "f2p_tests": row.get('f2p_tests', {}),
        "s2p_tests": row.get('s2p_tests', {}),
        "n2p_tests": row.get('n2p_tests', {}),
        "run_result": row.get('run_result', {
            "passed_count": 0, "failed_count": 0, "skipped_count": 0,
            "passed_tests": [], "failed_tests": [], "skipped_tests": []
        }),
        "test_patch_result": row.get('test_patch_result', {
            "passed_count": 0, "failed_count": 0, "skipped_count": 0,
            "passed_tests": [], "failed_tests": [], "skipped_tests": []
        }),
        "fix_patch_result": row.get('fix_patch_result', {
            "passed_count": 0, "failed_count": 0, "skipped_count": 0,
            "passed_tests": [], "failed_tests": [], "skipped_tests": []
        }),
        "hints": row.get('hints', ''),
        "doc_patch": row.get('doc_patch', ''),
        "count_new_files": new_files,
        "count_new_entities": row.get('count_new_entities', 0),
        "workdir": "/opt/Cactus",
        "fix_meta_info": {
            "count_changed_files": len(fix_files),
            "changed_files": fix_files,
            "count_change_files_not_in_FileSuffix": len(fix_files_not_in_suffix),
            "change_files_not_in_FileSuffix": fix_files_not_in_suffix,
            "changed_lines": fix_lines
        },
        "test_meta_info": {
            "count_changed_files": len(test_files),
            "changed_files": test_files,
            "count_change_files_not_in_FileSuffix": len(test_files_not_in_suffix),
            "change_files_not_in_FileSuffix": test_files_not_in_suffix,
            "changed_lines": test_lines
        },
        "doc_meta_info": {
            "count_changed_files": 0,
            "changed_files": [],
            "changed_lines": 0
        },
        "meta_info": row.get('meta_info', {
            "issue_resolving": {
                "env_ready": "N/A", "eval_time": "N/A", "issue_type": "N/A",
                "q_2_1": "N/A", "q_2_2": "N/A", "q_3_1": "N/A", "q_3_2": "N/A",
                "q_4_1": "N/A", "q_4_2": "N/A", "q_5_1": "N/A", "q_5_2": "N/A",
                "result": {}
            }
        }),
        "pre_commands": row.get('pre_commands', {
            "prepare_patch": {},
            "execute_command": {
                "commands": ["rm -rf /home/fix.patch", "rm -rf /home/test.patch"]
            }
        })
    }
    
    return json.dumps(json_dump_obj, ensure_ascii=False)


def extract_problem_statement(row: Dict[str, Any]) -> str:
    """Extract problem statement from title, body. Use existing if available."""
    title = row.get('title', '')
    body = row.get('body', '')
    
    # Use existing title + body if they exist
    if title and body:
        return f"{title}\n\n{body}"
    elif title:
        return title
    elif body:
        return body
    else:
        return "Please implement the required functionality."


def create_resolved_issues(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create resolved_issues array. Always use template from issue_body.txt."""
    import re
    
    number = row.get('number', 1)
    thorn_name = 'UnknownThorn'
    src_filename = 'unknown_file'
    
    # Strategy 1: Extract from PR title/body
    # Title format: "Add missing {filename} in {thorn_path}"
    # Body format: "This PR adds the missing source file {filename} to complete the {thorn_path} thorn implementation."
    pr_title = row.get('title', '')
    pr_body = row.get('body', '')
    
    if pr_title:
        # Try: "Add missing {filename} in {thorn_path}"
        match = re.search(r'Add missing (.+?) in (.+)$', pr_title)
        if match:
            src_filename = match.group(1).strip()
            # thorn_path could be "Carpet/Carpet" or "EinsteinInitialData/IDAnalyticBH"
            thorn_path = match.group(2).strip()
            # Extract the actual thorn name (last part of the path)
            thorn_parts = thorn_path.split('/')
            thorn_name = thorn_parts[-1] if thorn_parts else thorn_path
    
    # Strategy 2: Fallback to fix_patch if PR parsing didn't work
    if thorn_name == 'UnknownThorn' or src_filename == 'unknown_file':
        fix_patch = row.get('fix_patch', '')
        if fix_patch:
            # Extract filename from the first file in the patch
            match = re.search(r'\+\+\+ [ab]/(.*?)$', fix_patch, re.MULTILINE)
            if match:
                full_path = match.group(1)
                if src_filename == 'unknown_file':
                    src_filename = full_path.split('/')[-1]  # Get just the filename
                # Try to extract thorn name from path (e.g., arrangements/Carpet/Carpet/)
                parts = full_path.split('/')
                if len(parts) >= 3 and parts[0] == 'arrangements' and thorn_name == 'UnknownThorn':
                    thorn_name = parts[2]  # e.g., Carpet, IDAnalyticBH, etc.
    
    # Use the template from issue_body.txt
    title = f"Implement the full functionality of {thorn_name}"
    body = f"""Please implement the full functionality of `{thorn_name}` by finishing the code in `{src_filename}`.

## Thorn Information:
- Name: {thorn_name}
- Target file: {src_filename}

## Interface Definition in interface.ccl:

## Schedule Definition in schedule.ccl:

## Parameters Definition in param.ccl:

## Configuration Definition in configuration.ccl:

## Documentation Context in readme.md and doc/documentation.tex

## Related Code Context in src folder

"""
    
    return [{
        "number": number,
        "title": title,
        "body": body
    }]


def convert_cactus_dataset(input_path: Path, output_path: Path):
    """Convert Einstein Toolkit Cactus dataset to proper format."""
    rows = read_jsonl(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Reading from: {input_path}")
    print(f"Found {len(rows)} entries to convert")
    
    with output_path.open("w", encoding="utf-8") as f:
        for i, row in enumerate(rows, start=1):
            org = row.get('org', 'einsteintoolkit')
            repo = row.get('repo', 'Cactus')
            number = row.get('number', i)
            
            # Generate instance_id (lowercase)
            instance_id = f"{org}__{repo}_{number}".lower()
            
            # Extract base_commit
            base_commit = row.get('base_commit', '')
            if not base_commit and 'base' in row and isinstance(row['base'], dict):
                base_commit = row['base'].get('sha', 'HEAD')
            if not base_commit:
                base_commit = 'HEAD'
            
            # Extract language
            language = row.get('language') or row.get('lang', 'cpp')
            
            # Create resolved_issues FIRST (before problem_statement and json_dump)
            resolved_issues = create_resolved_issues(row)
            
            # Update row with resolved_issues so it's included in json_dump
            row['resolved_issues'] = resolved_issues
            
            # Extract problem statement (after resolved_issues is set)
            problem_statement = extract_problem_statement(row)
            
            # Create json_dump (now with resolved_issues included)
            json_dump = create_json_dump(row)
            
            # Create output entry
            out = {
                "instance_id": instance_id,
                "base_commit": base_commit,
                "fix_patch": row.get('fix_patch', ''),
                "image_key": create_image_key(org, repo, number),
                "language": language,
                "problem_statement": problem_statement,
                "test_patch": row.get('test_patch', ''),
                "resolved_issues": resolved_issues,
                "workdir": "/opt/Cactus",
                "json_dump": json_dump,
            }
            
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
            print(f"Converted entry {i}/{len(rows)}: {instance_id}")
    
    print(f"\nWriting to: {output_path}")
    print(f"Successfully converted {len(rows)} entries")


def main():
    input_path = Path("__masked_for_sensitive_information__")
    output_path = Path("__masked_for_sensitive_information__")
    
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        return
    
    convert_cactus_dataset(input_path, output_path)
    print(f"\n{'='*80}")
    print(f"Conversion complete!")
    print(f"{'='*80}")
    print(f"Input:  {input_path}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
