"""Column operations: rename, reorder, drop, create."""

import re
import pandas as pd


def apply_column_operations(df: pd.DataFrame, operations: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    """
    Apply column operations to a DataFrame.
    
    Returns:
        tuple: (modified_df, list of applied operation descriptions)
    """
    applied = []
    
    for op in operations:
        op_type = op['type']
        
        if op_type == 'rename':
            from_col = op['from']
            to_col = op['to']
            if from_col in df.columns:
                df = df.rename(columns={from_col: to_col})
                applied.append(f"Renamed column '{from_col}' to '{to_col}'")
            else:
                applied.append(f"SKIPPED: Column '{from_col}' not found for rename")
        
        elif op_type == 'drop':
            cols_to_drop = [c for c in op['columns'] if c in df.columns]
            missing = [c for c in op['columns'] if c not in df.columns]
            if cols_to_drop:
                df = df.drop(columns=cols_to_drop)
                applied.append(f"Dropped columns: {cols_to_drop}")
            if missing:
                applied.append(f"SKIPPED: Columns not found for drop: {missing}")
        
        elif op_type == 'reorder':
            requested = op['columns']
            # Keep requested columns first, then append remaining
            existing = [c for c in requested if c in df.columns]
            remaining = [c for c in df.columns if c not in existing]
            new_order = existing + remaining
            df = df[new_order]
            applied.append(f"Reordered columns: {existing} + remaining")
        
        elif op_type == 'create':
            col_name = op['name']
            formula = op['formula']
            
            try:
                if formula['type'] == 'concat':
                    # Concatenate columns and literals
                    parts = formula['parts']
                    result = None
                    for part in parts:
                        if part in df.columns:
                            part_val = df[part].astype(str)
                        else:
                            part_val = part  # Literal string
                        result = part_val if result is None else result + part_val
                    df[col_name] = result
                    applied.append(f"Created column '{col_name}' from concat: {parts}")
                
                elif formula['type'] == 'conditional':
                    col = formula['column']
                    op_str = formula['operator']
                    val = formula['value']
                    true_val = formula['true_value']
                    false_val = formula['false_value']
                    
                    if col in df.columns:
                        if op_str == '==':
                            condition = df[col].astype(str) == val
                        elif op_str == '!=':
                            condition = df[col].astype(str) != val
                        elif op_str == '>':
                            condition = pd.to_numeric(df[col], errors='coerce') > float(val)
                        elif op_str == '<':
                            condition = pd.to_numeric(df[col], errors='coerce') < float(val)
                        else:
                            condition = df[col] == val
                        
                        df[col_name] = condition.apply(lambda x: true_val if x else false_val)
                        applied.append(f"Created conditional column '{col_name}'")
                    else:
                        applied.append(f"SKIPPED: Column '{col}' not found for conditional")
                
                elif formula['type'] == 'column_ref':
                    ref_col = formula['column']
                    if ref_col in df.columns:
                        df[col_name] = df[ref_col]
                        applied.append(f"Created column '{col_name}' from '{ref_col}'")
                    else:
                        applied.append(f"SKIPPED: Column '{ref_col}' not found")
                
                elif formula['type'] == 'expression':
                    # Attempt to evaluate math expression
                    expr = formula['expr']
                    # Replace column names with df['col'] syntax
                    for col in df.columns:
                        expr = re.sub(rf'\b{re.escape(col)}\b', f"df['{col}']", expr)
                    df[col_name] = eval(expr)
                    applied.append(f"Created column '{col_name}' from expression")
                    
            except Exception as e:
                applied.append(f"ERROR creating column '{col_name}': {e}")
    
    return df, applied
