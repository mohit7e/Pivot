#!/usr/bin/env python3
"""
Excel Transformer CLI - Transform Excel datasets using DOCX instructions.
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
from openpyxl import load_workbook

from parser.docx_extractor import extract_docx_text
from parser.instruction_parser import parse_instructions
from transforms.column_ops import apply_column_operations
from transforms.row_ops import apply_row_operations
from transforms.data_cleaning import apply_data_cleaning
from transforms.sheet_ops import apply_sheet_operations


def setup_logging(log_path: Path):
    """Initialize the transform log file."""
    with open(log_path, 'w') as f:
        f.write(f"Transform Log - {datetime.now().isoformat()}\n")
        f.write("=" * 60 + "\n\n")
    return log_path


def append_log(log_path: Path, section: str, content: str):
    """Append content to the transform log."""
    with open(log_path, 'a') as f:
        f.write(f"\n## {section}\n")
        f.write("-" * 40 + "\n")
        f.write(content + "\n")


def load_excel(xlsx_path: Path) -> dict[str, pd.DataFrame]:
    """Load all sheets from an Excel file into DataFrames."""
    workbook = load_workbook(xlsx_path, data_only=True)
    sheets = {}
    for sheet_name in workbook.sheetnames:
        sheets[sheet_name] = pd.read_excel(xlsx_path, sheet_name=sheet_name)
    return sheets


def save_excel(sheets: dict[str, pd.DataFrame], output_path: Path):
    """Save all DataFrames to an Excel file."""
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)


def validate_plan(plan: dict, sheets: dict[str, pd.DataFrame], log_path: Path) -> list[str]:
    """Validate the transformation plan against the data."""
    warnings = []
    
    # Check target sheet exists
    target_sheet = plan.get('target_sheet')
    if target_sheet and target_sheet not in sheets:
        available = list(sheets.keys())
        warnings.append(f"Sheet '{target_sheet}' not found. Available: {available}")
    
    # Validate required columns
    for req_col in plan.get('required_columns', []):
        for sheet_name, df in sheets.items():
            if req_col not in df.columns:
                warnings.append(f"Required column '{req_col}' missing from sheet '{sheet_name}'")
    
    if warnings:
        append_log(log_path, "Validation Warnings", "\n".join(f"⚠ {w}" for w in warnings))
    
    return warnings


def execute_plan(sheets: dict[str, pd.DataFrame], plan: dict, log_path: Path) -> dict[str, pd.DataFrame]:
    """Execute the transformation plan on the sheets."""
    applied = []
    
    # Determine which sheet to work on
    target_sheet = plan.get('target_sheet')
    if not target_sheet:
        target_sheet = list(sheets.keys())[0]  # Default to first sheet
    
    if target_sheet not in sheets:
        append_log(log_path, "Error", f"Target sheet '{target_sheet}' not found")
        return sheets
    
    df = sheets[target_sheet].copy()
    
    # Apply column operations
    if plan.get('column_operations'):
        df, ops_applied = apply_column_operations(df, plan['column_operations'])
        applied.extend(ops_applied)
    
    # Apply row operations
    if plan.get('row_operations'):
        df, ops_applied = apply_row_operations(df, plan['row_operations'])
        applied.extend(ops_applied)
    
    # Apply data cleaning
    if plan.get('data_cleaning'):
        df, ops_applied = apply_data_cleaning(df, plan['data_cleaning'])
        applied.extend(ops_applied)
    
    sheets[target_sheet] = df
    
    # Apply sheet operations (may create new sheets)
    if plan.get('sheet_operations'):
        sheets, ops_applied = apply_sheet_operations(sheets, plan['sheet_operations'])
        applied.extend(ops_applied)
    
    append_log(log_path, "Transformations Applied", "\n".join(f"✓ {a}" for a in applied))
    
    return sheets


def main():
    parser = argparse.ArgumentParser(
        description='Transform Excel datasets using DOCX instructions'
    )
    parser.add_argument('--xlsx', required=True, help='Input Excel file')
    parser.add_argument('--docx', required=True, help='Instructions DOCX file')
    parser.add_argument('--out', default='output.xlsx', help='Output Excel file')
    parser.add_argument('--log', default='transform_log.txt', help='Log file path')
    
    args = parser.parse_args()
    
    xlsx_path = Path(args.xlsx)
    docx_path = Path(args.docx)
    output_path = Path(args.out)
    log_path = Path(args.log)
    
    # Validate inputs exist
    if not xlsx_path.exists():
        print(f"Error: Excel file not found: {xlsx_path}")
        sys.exit(1)
    if not docx_path.exists():
        print(f"Error: DOCX file not found: {docx_path}")
        sys.exit(1)
    
    # Initialize logging
    setup_logging(log_path)
    
    try:
        # Step 1: Load Excel
        print(f"Loading Excel: {xlsx_path}")
        sheets = load_excel(xlsx_path)
        append_log(log_path, "Input Data", 
                   f"Loaded {len(sheets)} sheet(s): {list(sheets.keys())}")
        
        # Step 2: Extract DOCX text
        print(f"Extracting instructions from: {docx_path}")
        raw_text, structured_text = extract_docx_text(docx_path)
        append_log(log_path, "Extracted Instructions", raw_text)
        
        # Step 3: Parse instructions into plan
        print("Parsing transformation plan...")
        plan, ambiguous = parse_instructions(structured_text)
        append_log(log_path, "Parsed Plan", json.dumps(plan, indent=2))
        
        if ambiguous:
            append_log(log_path, "Needs Clarification", 
                      "\n".join(f"? {a}" for a in ambiguous))
        
        # Step 4: Validate
        warnings = validate_plan(plan, sheets, log_path)
        
        # Step 5: Execute transformations
        print("Applying transformations...")
        sheets = execute_plan(sheets, plan, log_path)
        
        # Step 6: Save output
        print(f"Saving output: {output_path}")
        save_excel(sheets, output_path)
        
        append_log(log_path, "Output", f"Saved to {output_path}")
        print(f"\n✓ Complete! See {log_path} for details.")
        
    except Exception as e:
        error_msg = f"Error: {type(e).__name__}: {e}"
        append_log(log_path, "Fatal Error", error_msg)
        print(error_msg)
        sys.exit(1)


if __name__ == '__main__':
    main()
