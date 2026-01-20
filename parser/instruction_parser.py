"""Parse extracted text into a structured transformation plan."""

import re
from typing import Any


# Regex patterns for instruction matching
PATTERNS = {
    # Pivot table operations
    'pivot_table': re.compile(
        r"(?:create\s+)?pivot\s+(?:table\s+)?['\"]?([^'\"]+?)['\"]?\s+(?:with\s+)?(?:rows?|by|group(?:ed)?\s+by)[:\s]+([^,]+(?:,\s*[^,]+)*?)(?:\s+(?:and\s+)?columns?[:\s]+([^,]+(?:,\s*[^,]+)*))?(?:\s+(?:sum(?:ming)?|aggregat(?:e|ing)|values?)[:\s]+([^,]+(?:,\s*[^,]+)*))?",
        re.IGNORECASE
    ),
    'pivot_simple': re.compile(
        r"(?:create\s+)?pivot\s+(?:table\s+)?(?:by|group(?:ed)?\s+by)\s+(.+?)(?:\s+(?:sum(?:ming)?|count(?:ing)?|averag(?:e|ing))\s+(.+))?$",
        re.IGNORECASE
    ),
    'group_by': re.compile(
        r"group\s+by\s+(.+?)(?:\s+(?:and\s+)?(?:sum|count|average|mean)\s+(.+))?$",
        re.IGNORECASE
    ),
    'summary_by': re.compile(
        r"(?:create\s+)?summary\s+(?:by|of|for)\s+(.+)",
        re.IGNORECASE
    ),
    'add_worksheet': re.compile(
        r"(?:add|create|new)\s+(?:work)?sheet\s+['\"]?([^'\"]+)['\"]?\s+(?:with\s+)?(?:pivot|summary|group)",
        re.IGNORECASE
    ),
    
    # Column operations
    'rename': re.compile(
        r"rename\s+(?:column\s+)?['\"]?(.+?)['\"]?\s+to\s+['\"]?(.+?)['\"]?$",
        re.IGNORECASE
    ),
    'drop_columns': re.compile(
        r"(?:drop|delete|remove)\s+columns?[:\s]+(.+)",
        re.IGNORECASE
    ),
    'reorder_columns': re.compile(
        r"(?:reorder|order)\s+columns?[:\s]+(.+)",
        re.IGNORECASE
    ),
    'create_column': re.compile(
        r"(?:create|add|new)\s+column\s+['\"]?(\w+)['\"]?\s*=\s*(.+)",
        re.IGNORECASE
    ),
    
    # Row operations
    'filter_equals': re.compile(
        r"filter\s+(?:rows\s+)?where\s+['\"]?(\w+)['\"]?\s*=\s*['\"]?(.+?)['\"]?$",
        re.IGNORECASE
    ),
    'filter_contains': re.compile(
        r"filter\s+(?:rows\s+)?where\s+['\"]?(\w+)['\"]?\s+contains?\s+['\"]?(.+?)['\"]?$",
        re.IGNORECASE
    ),
    'filter_comparison': re.compile(
        r"filter\s+(?:rows\s+)?where\s+['\"]?(\w+)['\"]?\s*(>|<|>=|<=|!=)\s*(.+)",
        re.IGNORECASE
    ),
    'remove_duplicates': re.compile(
        r"(?:remove|drop|delete)\s+duplicates?\s+(?:by|on|using)\s+(.+)",
        re.IGNORECASE
    ),
    
    # Data cleaning
    'trim_whitespace': re.compile(
        r"trim\s+(?:whitespace\s+)?(?:from\s+)?(?:column\s+)?['\"]?(.+?)['\"]?$|trim\s+(?:all\s+)?whitespace",
        re.IGNORECASE
    ),
    'standardize_case': re.compile(
        r"(?:standardize|convert)\s+['\"]?(\w+)['\"]?\s+to\s+(upper|lower|title)\s*case",
        re.IGNORECASE
    ),
    'format_date': re.compile(
        r"format\s+['\"]?(\w+)['\"]?\s+as\s+(.+)",
        re.IGNORECASE
    ),
    'fill_missing': re.compile(
        r"fill\s+(?:missing|empty|null|blank)\s+(?:values?\s+)?(?:in\s+)?['\"]?(\w+)['\"]?\s+with\s+['\"]?(.+?)['\"]?$",
        re.IGNORECASE
    ),
    
    # Sheet operations
    'select_sheet': re.compile(
        r"(?:select|use|work\s+on)\s+sheet\s+['\"]?(.+?)['\"]?$",
        re.IGNORECASE
    ),
    'create_sheet': re.compile(
        r"create\s+(?:new\s+)?sheet\s+['\"]?(.+?)['\"]?\s+(?:with|from|containing)\s+(.+)",
        re.IGNORECASE
    ),
    
    # Validation
    'require_columns': re.compile(
        r"require\s+columns?[:\s]+(.+)",
        re.IGNORECASE
    ),
}


def parse_column_list(text: str) -> list[str]:
    """Parse a comma/and separated list of column names."""
    # Handle various separators
    text = re.sub(r'\s+and\s+', ', ', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*,\s*', ',', text)
    
    columns = []
    for col in text.split(','):
        col = col.strip().strip("'\"")
        if col:
            columns.append(col)
    return columns


def parse_formula(formula: str) -> dict:
    """Parse a simple formula expression."""
    formula = formula.strip()
    
    # Concatenation: FirstName + ' ' + LastName
    if '+' in formula:
        parts = [p.strip().strip("'\"") for p in formula.split('+')]
        return {'type': 'concat', 'parts': parts}
    
    # If/else: if Status == 'Active' then 'Yes' else 'No'
    if_match = re.match(
        r"if\s+(\w+)\s*(==|!=|>|<)\s*['\"]?(.+?)['\"]?\s+then\s+['\"]?(.+?)['\"]?\s+else\s+['\"]?(.+?)['\"]?$",
        formula, re.IGNORECASE
    )
    if if_match:
        return {
            'type': 'conditional',
            'column': if_match.group(1),
            'operator': if_match.group(2),
            'value': if_match.group(3),
            'true_value': if_match.group(4),
            'false_value': if_match.group(5)
        }
    
    # Simple column reference
    if re.match(r'^\w+$', formula):
        return {'type': 'column_ref', 'column': formula}
    
    # Math expression
    return {'type': 'expression', 'expr': formula}


def parse_instructions(structured_text: list[dict]) -> tuple[dict, list[str]]:
    """
    Parse structured text elements into a transformation plan.
    
    Returns:
        tuple: (plan, ambiguous_instructions)
    """
    plan: dict[str, Any] = {
        'target_sheet': None,
        'column_operations': [],
        'row_operations': [],
        'data_cleaning': [],
        'sheet_operations': [],
        'pivot_operations': [],
        'required_columns': []
    }
    
    ambiguous: list[str] = []
    
    pivot_counter = 1
    
    for element in structured_text:
        text = element['content']
        matched = False
        
        # Try each pattern
        
        # Pivot table with full specification
        match = PATTERNS['pivot_table'].search(text)
        if match:
            sheet_name = match.group(1).strip() if match.group(1) else f"Pivot{pivot_counter}"
            rows = parse_column_list(match.group(2)) if match.group(2) else []
            columns = parse_column_list(match.group(3)) if match.group(3) else None
            values = parse_column_list(match.group(4)) if match.group(4) else None
            
            plan['pivot_operations'].append({
                'type': 'pivot',
                'sheet_name': sheet_name,
                'rows': rows,
                'columns': columns,
                'values': values,
                'aggfunc': 'sum'
            })
            pivot_counter += 1
            matched = True
        
        # Simple pivot: "pivot by X summing Y"
        if not matched:
            match = PATTERNS['pivot_simple'].search(text)
            if match:
                rows = parse_column_list(match.group(1))
                values = parse_column_list(match.group(2)) if match.group(2) else None
                
                # Detect aggregation function from text
                aggfunc = 'sum'
                if 'count' in text.lower():
                    aggfunc = 'count'
                elif 'average' in text.lower() or 'mean' in text.lower():
                    aggfunc = 'mean'
                
                plan['pivot_operations'].append({
                    'type': 'pivot',
                    'sheet_name': f"Pivot{pivot_counter}",
                    'rows': rows,
                    'columns': None,
                    'values': values,
                    'aggfunc': aggfunc
                })
                pivot_counter += 1
                matched = True
        
        # Group by: "group by X and sum Y"
        if not matched:
            match = PATTERNS['group_by'].search(text)
            if match:
                rows = parse_column_list(match.group(1))
                values = parse_column_list(match.group(2)) if match.group(2) else None
                
                aggfunc = 'sum'
                if 'count' in text.lower():
                    aggfunc = 'count'
                elif 'average' in text.lower() or 'mean' in text.lower():
                    aggfunc = 'mean'
                
                plan['pivot_operations'].append({
                    'type': 'pivot',
                    'sheet_name': f"GroupBy_{rows[0] if rows else 'Data'}",
                    'rows': rows,
                    'columns': None,
                    'values': values,
                    'aggfunc': aggfunc
                })
                matched = True
        
        # Summary by: "create summary by X"
        if not matched:
            match = PATTERNS['summary_by'].search(text)
            if match:
                group_by = parse_column_list(match.group(1))
                plan['pivot_operations'].append({
                    'type': 'summary',
                    'sheet_name': f"Summary_{group_by[0] if group_by else 'Data'}",
                    'group_by': group_by
                })
                matched = True
        
        # Rename column
        if not matched:
            match = PATTERNS['rename'].search(text)
        if match:
            plan['column_operations'].append({
                'type': 'rename',
                'from': match.group(1).strip(),
                'to': match.group(2).strip()
            })
            matched = True
        
        # Drop columns
        if not matched:
            match = PATTERNS['drop_columns'].search(text)
            if match:
                columns = parse_column_list(match.group(1))
                plan['column_operations'].append({
                    'type': 'drop',
                    'columns': columns
                })
                matched = True
        
        # Reorder columns
        if not matched:
            match = PATTERNS['reorder_columns'].search(text)
            if match:
                columns = parse_column_list(match.group(1))
                plan['column_operations'].append({
                    'type': 'reorder',
                    'columns': columns
                })
                matched = True
        
        # Create column
        if not matched:
            match = PATTERNS['create_column'].search(text)
            if match:
                col_name = match.group(1).strip()
                formula = parse_formula(match.group(2))
                plan['column_operations'].append({
                    'type': 'create',
                    'name': col_name,
                    'formula': formula
                })
                matched = True
        
        # Filter equals
        if not matched:
            match = PATTERNS['filter_equals'].search(text)
            if match:
                plan['row_operations'].append({
                    'type': 'filter',
                    'column': match.group(1),
                    'operator': '==',
                    'value': match.group(2)
                })
                matched = True
        
        # Filter contains
        if not matched:
            match = PATTERNS['filter_contains'].search(text)
            if match:
                plan['row_operations'].append({
                    'type': 'filter',
                    'column': match.group(1),
                    'operator': 'contains',
                    'value': match.group(2)
                })
                matched = True
        
        # Filter comparison
        if not matched:
            match = PATTERNS['filter_comparison'].search(text)
            if match:
                plan['row_operations'].append({
                    'type': 'filter',
                    'column': match.group(1),
                    'operator': match.group(2),
                    'value': match.group(3).strip()
                })
                matched = True
        
        # Remove duplicates
        if not matched:
            match = PATTERNS['remove_duplicates'].search(text)
            if match:
                columns = parse_column_list(match.group(1))
                plan['row_operations'].append({
                    'type': 'deduplicate',
                    'columns': columns
                })
                matched = True
        
        # Trim whitespace
        if not matched:
            match = PATTERNS['trim_whitespace'].search(text)
            if match:
                column = match.group(1) if match.group(1) else 'all'
                plan['data_cleaning'].append({
                    'type': 'trim',
                    'column': column.strip() if column != 'all' else 'all'
                })
                matched = True
        
        # Standardize case
        if not matched:
            match = PATTERNS['standardize_case'].search(text)
            if match:
                plan['data_cleaning'].append({
                    'type': 'case',
                    'column': match.group(1),
                    'case': match.group(2).lower()
                })
                matched = True
        
        # Format date
        if not matched:
            match = PATTERNS['format_date'].search(text)
            if match:
                plan['data_cleaning'].append({
                    'type': 'date_format',
                    'column': match.group(1),
                    'format': match.group(2).strip()
                })
                matched = True
        
        # Fill missing
        if not matched:
            match = PATTERNS['fill_missing'].search(text)
            if match:
                plan['data_cleaning'].append({
                    'type': 'fill_missing',
                    'column': match.group(1),
                    'value': match.group(2)
                })
                matched = True
        
        # Select sheet
        if not matched:
            match = PATTERNS['select_sheet'].search(text)
            if match:
                plan['target_sheet'] = match.group(1).strip()
                matched = True
        
        # Create sheet
        if not matched:
            match = PATTERNS['create_sheet'].search(text)
            if match:
                plan['sheet_operations'].append({
                    'type': 'create',
                    'name': match.group(1).strip(),
                    'source': match.group(2).strip()
                })
                matched = True
        
        # Require columns
        if not matched:
            match = PATTERNS['require_columns'].search(text)
            if match:
                columns = parse_column_list(match.group(1))
                plan['required_columns'].extend(columns)
                matched = True
        
        # Unmatched instruction
        if not matched and element['type'] in ('bullet', 'numbered', 'paragraph'):
            # Check if it looks like an instruction
            instruction_keywords = ['column', 'row', 'filter', 'rename', 'drop', 'create', 
                                   'format', 'trim', 'fill', 'sheet', 'sort', 'order',
                                   'pivot', 'group', 'summary', 'aggregate', 'worksheet']
            if any(kw in text.lower() for kw in instruction_keywords):
                ambiguous.append(text)
    
    return plan, ambiguous
