"""Row operations: filter, deduplicate."""

import pandas as pd


def apply_row_operations(df: pd.DataFrame, operations: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    """
    Apply row operations to a DataFrame.
    
    Returns:
        tuple: (modified_df, list of applied operation descriptions)
    """
    applied = []
    
    for op in operations:
        op_type = op['type']
        
        if op_type == 'filter':
            col = op['column']
            operator = op['operator']
            value = op['value']
            
            if col not in df.columns:
                applied.append(f"SKIPPED: Column '{col}' not found for filter")
                continue
            
            before = len(df)
            
            if operator == '==':
                df = df[df[col].astype(str) == str(value)]
            elif operator == '!=':
                df = df[df[col].astype(str) != str(value)]
            elif operator == 'contains':
                df = df[df[col].astype(str).str.contains(str(value), case=False, na=False)]
            elif operator == '>':
                df = df[pd.to_numeric(df[col], errors='coerce') > float(value)]
            elif operator == '<':
                df = df[pd.to_numeric(df[col], errors='coerce') < float(value)]
            elif operator == '>=':
                df = df[pd.to_numeric(df[col], errors='coerce') >= float(value)]
            elif operator == '<=':
                df = df[pd.to_numeric(df[col], errors='coerce') <= float(value)]
            
            after = len(df)
            applied.append(f"Filtered '{col}' {operator} '{value}': {before} → {after} rows")
        
        elif op_type == 'deduplicate':
            columns = op['columns']
            valid_cols = [c for c in columns if c in df.columns]
            
            if not valid_cols:
                applied.append(f"SKIPPED: No valid columns for deduplication: {columns}")
                continue
            
            before = len(df)
            df = df.drop_duplicates(subset=valid_cols, keep='first')
            after = len(df)
            applied.append(f"Deduplicated by {valid_cols}: {before} → {after} rows")
    
    return df, applied
