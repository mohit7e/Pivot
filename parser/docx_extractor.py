"""Extract text content from DOCX files."""

from pathlib import Path
from docx import Document
from docx.document import Document as DocumentType


def extract_docx_text(docx_path: Path) -> tuple[str, list[dict]]:
    """
    Extract text from a DOCX file.
    
    Returns:
        tuple: (raw_text, structured_elements)
            - raw_text: Plain text content
            - structured_elements: List of dicts with type and content
    """
    doc: DocumentType = Document(docx_path)
    
    raw_lines = []
    structured = []
    
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
            
        raw_lines.append(text)
        
        # Determine paragraph type
        style_name = para.style.name.lower() if para.style else ''
        
        if 'heading' in style_name:
            element_type = 'heading'
        elif text.startswith(('•', '-', '*', '–')):
            element_type = 'bullet'
            text = text.lstrip('•-*– ').strip()
        elif len(text) > 0 and text[0].isdigit() and len(text) > 1 and (text[1] == '.' or text[1] == ')'):
            element_type = 'numbered'
            text = text[2:].strip()
        else:
            element_type = 'paragraph'
        
        structured.append({
            'type': element_type,
            'content': text,
            'style': style_name
        })
    
    # Also extract from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = ' | '.join(cell.text.strip() for cell in row.cells)
            if row_text.strip():
                raw_lines.append(row_text)
                structured.append({
                    'type': 'table_row',
                    'content': row_text,
                    'style': ''
                })
    
    return '\n'.join(raw_lines), structured
