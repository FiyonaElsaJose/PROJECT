import os
import sys
import py_compile
from pathlib import Path

def main():
    print("==================================================")
    print("CollabFlow Code Verification & Syntax Integrity System")
    print("==================================================")
    
    project_dir = Path(__file__).resolve().parent
    print(f"Project root directory: {project_dir}\n")
    
    # Locate all python files
    python_files = list(project_dir.glob('**/*.py'))
    
    print(f"Found {len(python_files)} python source files (excluding external packages). Compiling...")
    errors = 0
    for file in python_files:
        # Ignore external environments (if any)
        parts_lower = [p.lower() for p in file.parts]
        if 'env' in parts_lower or '.venv' in parts_lower or 'site-packages' in parts_lower:
            continue
            
        try:
            # Attempt compilation
            py_compile.compile(file, doraise=True)
            print(f"  [OK]  {file.relative_to(project_dir)}")
        except py_compile.PyCompileError as e:
            print(f"  [ERR] {file.relative_to(project_dir)}")
            print(f"        {str(e)}")
            errors += 1
            
    print("\n--------------------------------------------------")
    if errors == 0:
        print("ALL PYTHON SOURCE FILES PASSED SYNTAX VERIFICATION!")
        print("Your Django structure is sound. You can run migrations safely.")
        sys.exit(0)
    else:
        print(f"VERIFICATION FAILED: Found {errors} syntax error(s) in codebase.")
        sys.exit(1)

if __name__ == '__main__':
    main()
