"""Pivot table operations: create pivot tables as new worksheets."""

import pandas as pd
from typing import Any, Optional, List, Dict, Tuple


def create_pivot_table(
    df: pd.DataFrame,
    rows: List[str],
    columns: Optional[List[str]] = None,
    values: Optional[List[str]] = None,
    aggfunc: str = 'sum'
) -> pd.DataFrame:
    """
    Create a pivot table from a DataFrame.
    
    Args:
        df: Source DataFrame
        rows: Columns to use as row index
        columns: Columns to use as column headers (optional)
        values: Columns to aggregate (optional, defaults to numeric columns)
        aggfunc: Aggregation function ('sum', 'mean', 'count', 'min', 'max')
    
    Returns:
        Pivot table as DataFrame
    """
    # Map string aggfunc to actual function
    agg_map = {
        'sum': 'sum',
        'average': 'mean',
        'mean': 'mean',
        'count': 'count',
        'min': 'min',
        'max': 'max',
        'std': 'std',
    }
    agg = agg_map.get(aggfunc.lower(), 'sum')
    
    # Validate row columns exist
    valid_rows = [r for r in rows if r in df.columns]
    if not valid_rows:
        raise ValueError(f"None of the specified row columns exist: {rows}")
    
    # Validate column columns if specified
    valid_cols = None
    if columns:
        valid_cols = [c for c in columns if c in df.columns]
        if not valid_cols:
            valid_cols = None
    
    # Determine value columns
    if values:
        valid_values = [v for v in values if v in df.columns]
    else:
        # Default to numeric columns
        valid_values = df.select_dtypes(include=['number']).columns.tolist()
        # Exclude row/column fields from values
        valid_values = [v for v in valid_values if v not in valid_rows and (not valid_cols or v not in valid_cols)]
    
    if not valid_values:
        # If no numeric columns, do a count
        agg = 'count'
        valid_values = valid_rows[0]
    
    # Create pivot table
    pivot = pd.pivot_table(
        df,
        index=valid_rows,
        columns=valid_cols,
        values=valid_values if isinstance(valid_values, list) and len(valid_values) > 1 else (valid_values[0] if isinstance(valid_values, list) else valid_values),
        aggfunc=agg,
        fill_value=0,
        margins=True,
        margins_name='Total'
    )
    
    # Reset index to make it a regular DataFrame
    pivot = pivot.reset_index()
    
    return pivot


def apply_pivot_operations(
    sheets: Dict[str, pd.DataFrame],
    operations: List[Dict],
    source_sheet: Optional[str] = None
) -> Tuple[Dict[str, pd.DataFrame], List[str]]:
    """
    Apply pivot table operations, creating new sheets.
    
    Args:
        sheets: Dictionary of sheet name -> DataFrame
        operations: List of pivot operation dictionaries
        source_sheet: Name of source sheet (defaults to first sheet)
    
    Returns:
        tuple: (updated sheets dict, list of applied operation descriptions)
    """
    applied = []
    
    # Get source data
    if not source_sheet:
        source_sheet = list(sheets.keys())[0]
    
    if source_sheet not in sheets:
        return sheets, [f"ERROR: Source sheet '{source_sheet}' not found"]
    
    source_df = sheets[source_sheet]
    
    for op in operations:
        op_type = op.get('type', 'pivot')
        
        if op_type == 'pivot':
            sheet_name = op.get('sheet_name', f"Pivot_{len(sheets)}")
            rows = op.get('rows', [])
            columns = op.get('columns')
            values = op.get('values')
            aggfunc = op.get('aggfunc', 'sum')
            
            try:
                pivot_df = create_pivot_table(
                    source_df,
                    rows=rows,
                    columns=columns,
                    values=values,
                    aggfunc=aggfunc
                )
                
                # Ensure unique sheet name
                base_name = sheet_name
                counter = 1
                while sheet_name in sheets:
                    sheet_name = f"{base_name}_{counter}"
                    counter += 1
                
                sheets[sheet_name] = pivot_df
                applied.append(f"Created pivot table '{sheet_name}' grouped by {rows}" + 
                             (f" with columns {columns}" if columns else "") +
                             f" ({aggfunc})")
                
            except Exception as e:
                applied.append(f"ERROR creating pivot '{sheet_name}': {e}")
        
        elif op_type == 'summary':
            sheet_name = op.get('sheet_name', 'Summary')
            group_by = op.get('group_by', [])
            
            if not group_by:
                applied.append(f"SKIPPED: No group_by columns specified for summary")
                continue
            
            valid_group = [g for g in group_by if g in source_df.columns]
            if not valid_group:
                applied.append(f"SKIPPED: None of {group_by} found in data")
                continue
            
            try:
                # Create summary with counts and sums
                summary = source_df.groupby(valid_group).agg({
                    col: ['count', 'sum'] if source_df[col].dtype in ['int64', 'float64'] else 'count'
                    for col in source_df.columns if col not in valid_group
                }).reset_index()
                
                # Flatten column names
                summary.columns = [
                    f"{col[0]}_{col[1]}" if isinstance(col, tuple) and col[1] else col[0] if isinstance(col, tuple) else col
                    for col in summary.columns
                ]
                
                sheets[sheet_name] = summary
                applied.append(f"Created summary sheet '{sheet_name}' grouped by {valid_group}")
                
            except Exception as e:
                applied.append(f"ERROR creating summary '{sheet_name}': {e}")
    
    return sheets, applied
