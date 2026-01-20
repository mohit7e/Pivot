# Excel Transformer

Transform Excel datasets using human-readable instructions from Word documents.

## Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
python main.py --xlsx data.xlsx --docx instructions.docx --out output.xlsx
```

### Options

| Flag | Description | Default |
|------|-------------|---------|
| `--xlsx` | Input Excel file (required) | - |
| `--docx` | Instructions Word document (required) | - |
| `--out` | Output Excel file | `output.xlsx` |
| `--log` | Log file path | `transform_log.txt` |

## Supported Instruction Formats

### Column Operations

```
Rename column 'OldName' to 'NewName'
Drop columns: Column1, Column2
Reorder columns: Name, Email, Phone
Create column FullName = FirstName + ' ' + LastName
Create column IsActive = if Status == 'Active' then 'Yes' else 'No'
```

### Row Operations

```
Filter rows where Status = 'Active'
Filter rows where Age > 18
Filter rows where Name contains 'Smith'
Remove duplicates by Email
```

### Data Cleaning

```
Trim whitespace from Email
Trim all whitespace
Standardize Name to upper case
Format OrderDate as YYYY-MM-DD
Fill missing values in Status with 'Unknown'
```

### Sheet Operations

```
Select sheet 'DataSheet'
Create new sheet 'Summary' with summary
```

### Validation

```
Require columns: Name, Email, Phone
```

## Output Files

- **output.xlsx**: Transformed Excel workbook
- **transform_log.txt**: Detailed log including:
  - Extracted instructions
  - Parsed transformation plan
  - Applied transformations
  - Warnings and errors

## Example Instructions Document

```
# Data Transformation Instructions

## Column Changes
- Rename column 'Cust ID' to 'CustomerID'
- Drop columns: Notes, Internal Use
- Create column FullName = FirstName + ' ' + LastName

## Filtering
- Filter rows where Status = 'Active'
- Remove duplicates by Email

## Data Cleanup
- Trim all whitespace
- Format OrderDate as YYYY-MM-DD
- Fill missing values in Region with 'Unknown'
```

## Running Tests

```bash
pytest tests/ -v
```

## Limitations

- Formula expressions are basic (concat, conditionals, simple math)
- Date parsing relies on pandas' inference
- Complex conditional logic not supported
- No formatting preservation (data-focused)

## Next Steps

- [ ] Add LLM-based instruction parsing for natural language
- [ ] Support more complex formulas
- [ ] Preserve Excel formatting
- [ ] Add undo/preview mode
- [ ] Support multiple sheets in instructions
