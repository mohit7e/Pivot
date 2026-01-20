"""Sheet operations: select, create new sheets."""

import re
import pandas as pd


def apply_sheet_operations(
    sheets: dict[str, pd.DataFrame], 
    operations: list[dict]
) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """
    Apply sheet-level operations.
    
    Returns:
        tuple: (modified_sheets_dict, list of applied operation descriptions)
    """
    applied = []
    
    for op in operations:
        op_type = op['type']
        
        if op_type == 'create':
            new_name = op['name']
            source_desc = op['source'].lower()
            
            # Get the first/main sheet as source
            source_sheet = list(sheets.keys())[0]
            source_df = sheets[source_sheet]
            
            # Parse source description
            if 'summary' in source_desc:
                # Create a summary sheet
                summary_data = {
                    'Column': source_df.columns.tolist(),
                    'Non-Null Count': [source_df[c].notna().sum() for c in source_df.columns],
                    'Dtype': [str(source_df[c].dtype) for c in source_df.columns]
                }
                sheets[new_name] = pd.DataFrame(summary_data)
                applied.append(f"Created summary sheet '{new_name}'")
            
            elif 'subset' in source_desc or 'columns' in source_desc:
                # Extract column names from description
                col_match = re.findall(r"['\"](\w+)['\"]", source_desc)
                if col_match:
                    valid_cols = [c for c in col_match if c in source_df.columns]
                    if valid_cols:
                        sheets[new_name] = source_df[valid_cols].copy()
                        applied.append(f"Created sheet '{new_name}' with columns: {valid_cols}")
                    else:
                        applied.append(f"SKIPPED: No valid columns found for new sheet '{new_name}'")
                else:
                    applied.append(f"SKIPPED: Could not parse columns for new sheet '{new_name}'")
            
            elif 'copy' in source_desc or 'duplicate' in source_desc:
                sheets[new_name] = source_df.copy()
                applied.append(f"Created copy of data as sheet '{new_name}'")
            
            else:
                # Default: copy the source
                sheets[new_name] = source_df.copy()
                applied.append(f"Created sheet '{new_name}' (copy of source)")
    
    return sheets, applied
