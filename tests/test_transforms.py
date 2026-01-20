"""Tests for transformation operations."""

import pytest
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from transforms.column_ops import apply_column_operations
from transforms.row_ops import apply_row_operations
from transforms.data_cleaning import apply_data_cleaning


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        'FirstName': ['John', 'Jane', 'Bob'],
        'LastName': ['Doe', 'Smith', 'Johnson'],
        'Status': ['Active', 'Inactive', 'Active'],
        'Age': [30, 25, 45],
        'Email': [' john@test.com ', 'jane@test.com', 'bob@test.com']
    })


class TestColumnOperations:
    def test_rename_column(self, sample_df):
        ops = [{'type': 'rename', 'from': 'FirstName', 'to': 'First'}]
        result, applied = apply_column_operations(sample_df, ops)
        
        assert 'First' in result.columns
        assert 'FirstName' not in result.columns
        assert len(applied) == 1
    
    def test_drop_columns(self, sample_df):
        ops = [{'type': 'drop', 'columns': ['Status', 'Age']}]
        result, applied = apply_column_operations(sample_df, ops)
        
        assert 'Status' not in result.columns
        assert 'Age' not in result.columns
        assert 'FirstName' in result.columns
    
    def test_create_concat_column(self, sample_df):
        ops = [{
            'type': 'create',
            'name': 'FullName',
            'formula': {'type': 'concat', 'parts': ['FirstName', ' ', 'LastName']}
        }]
        result, applied = apply_column_operations(sample_df, ops)
        
        assert 'FullName' in result.columns
        assert result['FullName'].iloc[0] == 'John Doe'


class TestRowOperations:
    def test_filter_equals(self, sample_df):
        ops = [{'type': 'filter', 'column': 'Status', 'operator': '==', 'value': 'Active'}]
        result, applied = apply_row_operations(sample_df, ops)
        
        assert len(result) == 2
        assert all(result['Status'] == 'Active')
    
    def test_filter_numeric(self, sample_df):
        ops = [{'type': 'filter', 'column': 'Age', 'operator': '>', 'value': '26'}]
        result, applied = apply_row_operations(sample_df, ops)
        
        assert len(result) == 2  # John (30) and Bob (45)
    
    def test_deduplicate(self):
        df = pd.DataFrame({
            'Name': ['John', 'John', 'Jane'],
            'Value': [1, 1, 2]
        })
        ops = [{'type': 'deduplicate', 'columns': ['Name']}]
        result, applied = apply_row_operations(df, ops)
        
        assert len(result) == 2


class TestDataCleaning:
    def test_trim_whitespace(self, sample_df):
        ops = [{'type': 'trim', 'column': 'Email'}]
        result, applied = apply_data_cleaning(sample_df, ops)
        
        assert result['Email'].iloc[0] == 'john@test.com'
    
    def test_case_conversion(self, sample_df):
        ops = [{'type': 'case', 'column': 'FirstName', 'case': 'upper'}]
        result, applied = apply_data_cleaning(sample_df, ops)
        
        assert result['FirstName'].iloc[0] == 'JOHN'
    
    def test_fill_missing(self):
        df = pd.DataFrame({'Name': ['John', None, 'Jane']})
        ops = [{'type': 'fill_missing', 'column': 'Name', 'value': 'Unknown'}]
        result, applied = apply_data_cleaning(df, ops)
        
        assert result['Name'].iloc[1] == 'Unknown'
