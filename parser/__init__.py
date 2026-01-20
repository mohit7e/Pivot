"""Parser module for DOCX extraction and instruction parsing."""

from .docx_extractor import extract_docx_text
from .instruction_parser import parse_instructions

__all__ = ['extract_docx_text', 'parse_instructions']
