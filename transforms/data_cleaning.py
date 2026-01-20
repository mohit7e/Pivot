"""Data cleaning operations: trim, case, date format, fill missing."""

import pandas as pd


# Common date format mappings
DATE_FORMATS = {
    'YYYY-MM-DD': '%Y-%m-%d',
    'MM/DD/YYYY': '%m/%d/%Y',
    'DD/MM/YYYY': '%d/%m/%Y',
    'YYYY/MM/DD': '%Y/%m/%d',
    'MM-DD-YYYY': '%m-%d-%Y',
    'DD-MM-YYYY': '%d-%m-%Y',
}


def apply_data_cleaning(df: pd.DataFrame, operations: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    """
    Apply data cleaning operations to a DataFrame.
    
    Returns:
        tuple: (modified_df, list of applied operation descriptions)
    """
    applied = []
    
    for op in operations:
        op_type = op['type']
        
        if op_type == 'trim':
            col = op['column']
            if col == 'all':
                # Trim all string columns
                for c in df.columns:
                    if df[c].dtype == 'object':
                        df[c] = df[c].astype(str).str.strip()
                applied.append("Trimmed whitespace from all text columns")
            elif col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                applied.append(f"Trimmed whitespace from '{col}'")
            else:
                applied.append(f"SKIPPED: Column '{col}' not found for trim")
        
        elif op_type == 'case':
            col = op['column']
            case_type = op['case']
            
            if col not in df.columns:
                applied.append(f"SKIPPED: Column '{col}' not found for case conversion")
                continue
            
            if case_type == 'upper':
                df[col] = df[col].astype(str).str.upper()
            elif case_type == 'lower':
                df[col] = df[col].astype(str).str.lower()
            elif case_type == 'title':
                df[col] = df[col].astype(str).str.title()
            
            applied.append(f"Converted '{col}' to {case_type} case")
        
        elif op_type == 'date_format':
            col = op['column']
            target_format = op['format'].strip()
            
            if col not in df.columns:
                applied.append(f"SKIPPED: Column '{col}' not found for date formatting")
                continue
            
            # Map common format strings
            strftime_fmt = DATE_FORMATS.get(target_format.upper(), target_format)
            
            try:
                # Try to parse and reformat dates
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime(strftime_fmt)
                applied.append(f"Formatted '{col}' as {target_format}")
            except Exception as e:
                applied.append(f"ERROR formatting dates in '{col}': {e}")
        
        elif op_type == 'fill_missing':
            col = op['column']
            fill_value = op['value']
            
            if col not in df.columns:
                applied.append(f"SKIPPED: Column '{col}' not found for fill")
                continue
            
            # Handle special fill values
            if fill_value.lower() == 'empty':
                fill_value = ''
            elif fill_value.lower() == 'zero' or fill_value == '0':
                fill_value = 0
            
            count = df[col].isna().sum()
            df[col] = df[col].fillna(fill_value)
            applied.append(f"Filled {count} missing values in '{col}' with '{fill_value}'")
    
    return df, applied
