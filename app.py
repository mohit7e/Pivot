#!/usr/bin/env python3
"""
Excel Transformer Web App - Upload DOCX instructions and XLSX data via browser.
"""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, request, send_file, jsonify
import pandas as pd
from openpyxl import load_workbook

from parser.docx_extractor import extract_docx_text
from parser.instruction_parser import parse_instructions
from transforms.column_ops import apply_column_operations
from transforms.row_ops import apply_row_operations
from transforms.data_cleaning import apply_data_cleaning
from transforms.sheet_ops import apply_sheet_operations
from transforms.pivot_ops import apply_pivot_operations

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size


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


def validate_plan(plan: dict, sheets: dict[str, pd.DataFrame]) -> list[str]:
    """Validate the transformation plan against the data."""
    warnings = []
    
    target_sheet = plan.get('target_sheet')
    if target_sheet and target_sheet not in sheets:
        available = list(sheets.keys())
        warnings.append(f"Sheet '{target_sheet}' not found. Available: {available}")
    
    for req_col in plan.get('required_columns', []):
        for sheet_name, df in sheets.items():
            if req_col not in df.columns:
                warnings.append(f"Required column '{req_col}' missing from sheet '{sheet_name}'")
    
    return warnings


def execute_plan(sheets: dict[str, pd.DataFrame], plan: dict, preserve_original: bool = True) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Execute the transformation plan on the sheets."""
    applied = []
    
    target_sheet = plan.get('target_sheet')
    if not target_sheet:
        target_sheet = list(sheets.keys())[0]
    
    if target_sheet not in sheets:
        return sheets, [f"Target sheet '{target_sheet}' not found"]
    
    # Store original data if we need to preserve it
    original_df = sheets[target_sheet].copy()
    
    df = sheets[target_sheet].copy()
    
    if plan.get('column_operations'):
        df, ops_applied = apply_column_operations(df, plan['column_operations'])
        applied.extend(ops_applied)
    
    if plan.get('row_operations'):
        df, ops_applied = apply_row_operations(df, plan['row_operations'])
        applied.extend(ops_applied)
    
    if plan.get('data_cleaning'):
        df, ops_applied = apply_data_cleaning(df, plan['data_cleaning'])
        applied.extend(ops_applied)
    
    # If we have pivot operations, keep original data and create pivot tables
    if plan.get('pivot_operations'):
        # Use original data for pivots (before any transformations)
        sheets, ops_applied = apply_pivot_operations(
            sheets, 
            plan['pivot_operations'],
            source_sheet=target_sheet
        )
        applied.extend(ops_applied)
        
        # Preserve original data sheet
        if preserve_original:
            sheets[target_sheet] = original_df
            applied.append(f"Preserved original data in '{target_sheet}'")
    else:
        sheets[target_sheet] = df
    
    if plan.get('sheet_operations'):
        sheets, ops_applied = apply_sheet_operations(sheets, plan['sheet_operations'])
        applied.extend(ops_applied)
    
    return sheets, applied


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/transform', methods=['POST'])
def transform():
    if 'xlsx_file' not in request.files or 'docx_file' not in request.files:
        return jsonify({'error': 'Both XLSX and DOCX files are required'}), 400
    
    xlsx_file = request.files['xlsx_file']
    docx_file = request.files['docx_file']
    
    if xlsx_file.filename == '' or docx_file.filename == '':
        return jsonify({'error': 'Please select both files'}), 400
    
    try:
        # Save uploaded files temporarily
        with tempfile.TemporaryDirectory() as tmpdir:
            xlsx_path = Path(tmpdir) / 'input.xlsx'
            docx_path = Path(tmpdir) / 'instructions.docx'
            output_path = Path(tmpdir) / 'output.xlsx'
            
            xlsx_file.save(xlsx_path)
            docx_file.save(docx_path)
            
            # Process
            log_entries = []
            
            # Load Excel
            sheets = load_excel(xlsx_path)
            log_entries.append({
                'section': 'Input Data',
                'content': f"Loaded {len(sheets)} sheet(s): {list(sheets.keys())}"
            })
            
            # Get original data preview
            first_sheet = list(sheets.keys())[0]
            original_preview = sheets[first_sheet].head(10).to_html(classes='data-table', index=False)
            original_shape = sheets[first_sheet].shape
            original_sheets = list(sheets.keys())
            
            # Extract DOCX
            raw_text, structured_text = extract_docx_text(docx_path)
            log_entries.append({
                'section': 'Extracted Instructions',
                'content': raw_text
            })
            
            # Parse instructions
            plan, ambiguous = parse_instructions(structured_text)
            log_entries.append({
                'section': 'Parsed Plan',
                'content': json.dumps(plan, indent=2)
            })
            
            if ambiguous:
                log_entries.append({
                    'section': 'Needs Clarification',
                    'content': '\n'.join(f"? {a}" for a in ambiguous)
                })
            
            # Validate
            warnings = validate_plan(plan, sheets)
            if warnings:
                log_entries.append({
                    'section': 'Validation Warnings',
                    'content': '\n'.join(f"⚠ {w}" for w in warnings)
                })
            
            # Execute
            sheets, applied = execute_plan(sheets, plan, preserve_original=True)
            log_entries.append({
                'section': 'Transformations Applied',
                'content': '\n'.join(f"✓ {a}" for a in applied)
            })
            
            # Get output preview - show all sheets
            output_sheets = list(sheets.keys())
            new_sheets = [s for s in output_sheets if s not in original_sheets]
            
            # Build preview for all sheets (first sheet + new pivot tables)
            output_previews = {}
            for sheet_name in output_sheets:
                output_previews[sheet_name] = {
                    'html': sheets[sheet_name].head(10).to_html(classes='data-table', index=False),
                    'rows': len(sheets[sheet_name]),
                    'cols': len(sheets[sheet_name].columns),
                    'is_new': sheet_name in new_sheets
                }
            
            output_preview = output_previews[first_sheet]['html']
            output_shape = sheets[first_sheet].shape
            
            # Save output
            save_excel(sheets, output_path)
            
            # Read output file for download
            with open(output_path, 'rb') as f:
                output_data = f.read()
            
            # Store in session/memory for download
            import base64
            output_b64 = base64.b64encode(output_data).decode('utf-8')
            
            return jsonify({
                'success': True,
                'log': log_entries,
                'original_preview': original_preview,
                'original_shape': {'rows': original_shape[0], 'cols': original_shape[1]},
                'output_preview': output_preview,
                'output_shape': {'rows': output_shape[0], 'cols': output_shape[1]},
                'output_file': output_b64,
                'transformations_count': len(applied),
                'sheets': output_previews,
                'sheet_names': output_sheets,
                'new_sheets': new_sheets
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/download', methods=['POST'])
def download():
    import base64
    data = request.json
    if not data or 'file_data' not in data:
        return jsonify({'error': 'No file data'}), 400
    
    file_bytes = base64.b64decode(data['file_data'])
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    
    return send_file(
        tmp_path,
        as_attachment=True,
        download_name='output.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )


if __name__ == '__main__':
    # Create templates directory if needed
    os.makedirs('templates', exist_ok=True)
    app.run(host='0.0.0.0', debug=True, port=8080)
