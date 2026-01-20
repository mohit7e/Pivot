"""Tests for instruction parser."""

import pytest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from parser.instruction_parser import parse_instructions, parse_column_list, parse_formula


class TestParseColumnList:
    def test_comma_separated(self):
        result = parse_column_list("Name, Age, Email")
        assert result == ['Name', 'Age', 'Email']
    
    def test_and_separated(self):
        result = parse_column_list("Name and Age and Email")
        assert result == ['Name', 'Age', 'Email']
    
    def test_quoted_columns(self):
        result = parse_column_list("'First Name', 'Last Name'")
        assert result == ['First Name', 'Last Name']


class TestParseFormula:
    def test_concat(self):
        result = parse_formula("FirstName + ' ' + LastName")
        assert result['type'] == 'concat'
        assert result['parts'] == ['FirstName', ' ', 'LastName']
    
    def test_conditional(self):
        result = parse_formula("if Status == 'Active' then 'Yes' else 'No'")
        assert result['type'] == 'conditional'
        assert result['column'] == 'Status'
        assert result['value'] == 'Active'
        assert result['true_value'] == 'Yes'
        assert result['false_value'] == 'No'
    
    def test_column_ref(self):
        result = parse_formula("OtherColumn")
        assert result['type'] == 'column_ref'
        assert result['column'] == 'OtherColumn'


class TestParseInstructions:
    def test_rename_instruction(self):
        structured = [{'type': 'bullet', 'content': "Rename column 'Cust ID' to 'CustomerID'", 'style': ''}]
        plan, ambiguous = parse_instructions(structured)
        
        assert len(plan['column_operations']) == 1
        op = plan['column_operations'][0]
        assert op['type'] == 'rename'
        assert op['from'] == 'Cust ID'
        assert op['to'] == 'CustomerID'
    
    def test_drop_columns_instruction(self):
        structured = [{'type': 'bullet', 'content': "Drop columns: Notes, Internal Use", 'style': ''}]
        plan, ambiguous = parse_instructions(structured)
        
        assert len(plan['column_operations']) == 1
        op = plan['column_operations'][0]
        assert op['type'] == 'drop'
        assert op['columns'] == ['Notes', 'Internal Use']
    
    def test_filter_instruction(self):
        structured = [{'type': 'bullet', 'content': "Filter rows where Status = 'Active'", 'style': ''}]
        plan, ambiguous = parse_instructions(structured)
        
        assert len(plan['row_operations']) == 1
        op = plan['row_operations'][0]
        assert op['type'] == 'filter'
        assert op['column'] == 'Status'
        assert op['value'] == 'Active'
    
    def test_create_column_instruction(self):
        structured = [{'type': 'bullet', 'content': "Create column FullName = FirstName + ' ' + LastName", 'style': ''}]
        plan, ambiguous = parse_instructions(structured)
        
        assert len(plan['column_operations']) == 1
        op = plan['column_operations'][0]
        assert op['type'] == 'create'
        assert op['name'] == 'FullName'
        assert op['formula']['type'] == 'concat'
    
    def test_ambiguous_instruction(self):
        structured = [{'type': 'paragraph', 'content': "Do something with the column data", 'style': ''}]
        plan, ambiguous = parse_instructions(structured)
        
        assert len(ambiguous) == 1
        assert "column" in ambiguous[0].lower()
