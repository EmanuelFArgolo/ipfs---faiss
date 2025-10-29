"""Text extraction from various file formats"""
import logging
import tempfile
import os
from typing import Optional
from pathlib import Path

import PyPDF2
import docx
import markdown

logger = logging.getLogger(__name__)


class TextExtractor:
    """Extract text from supported file formats"""
    
    SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".md", ".docx"}
    
    @classmethod
    def is_supported(cls, filename: str) -> bool:
        """Check if file format is supported"""
        ext = Path(filename).suffix.lower()
        supported = ext in cls.SUPPORTED_EXTENSIONS
        logger.debug(f"is_supported ext={ext} -> {supported}")
        return supported

    @classmethod
    def extract_text(cls, file_content: bytes, filename: str) -> Optional[str]:
        """Extract text from file content"""
        ext = Path(filename).suffix.lower()
        logger.debug(f"extract_text filename={filename} ext={ext} bytes={len(file_content)}")

        try:
            if ext == ".txt":
                text = cls._extract_txt(file_content)
            elif ext == ".pdf":
                text = cls._extract_pdf(file_content)
            elif ext == ".md":
                text = cls._extract_markdown(file_content)
            elif ext == ".docx":
                text = cls._extract_docx(file_content)
            else:
                logger.warning(f"Unsupported file format: {ext}")
                return None
            logger.debug(f"extract_text -> {len(text) if text else 0} chars")
            return text
        except Exception as e:
            logger.error(f"Error extracting text from {filename}: {e}")
            return None
    
    @staticmethod
    def _extract_txt(content: bytes) -> str:
        """Extract text from .txt files"""
        # Try multiple encodings
        for encoding in ["utf-8", "latin-1", "cp1252"]:
            try:
                text = content.decode(encoding)
                return text
            except UnicodeDecodeError:
                continue
        # Fallback with error handling
        return content.decode("utf-8", errors="ignore")
    
    @staticmethod
    def _extract_pdf(content: bytes) -> str:
        """Extract text from .pdf files"""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        logger.debug(f"PDF temp file created at {tmp_path}")

        try:
            text = []
            with open(tmp_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
            joined = "\n".join(text)
            logger.debug(f"PDF extracted chars={len(joined)} pages={len(getattr(reader, 'pages', []))}")
            return joined
        finally:
            os.unlink(tmp_path)
            logger.debug(f"PDF temp file removed {tmp_path}")

    @staticmethod
    def _extract_markdown(content: bytes) -> str:
        """Extract text from .md files"""
        md_text = content.decode("utf-8", errors="ignore")
        # Convert to HTML then strip tags for plain text
        html = markdown.markdown(md_text)
        # Simple HTML tag removal
        import re
        text = re.sub(r"<[^>]+>", "", html)
        return text
    
    @staticmethod
    def _extract_docx(content: bytes) -> str:
        """Extract text from .docx files"""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        logger.debug(f"DOCX temp file created at {tmp_path}")

        try:
            doc = docx.Document(tmp_path)
            text = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text.append(paragraph.text)
            joined = "\n".join(text)
            logger.debug(f"DOCX extracted chars={len(joined)} paragraphs={len(doc.paragraphs)}")
            return joined
        finally:
            os.unlink(tmp_path)
            logger.debug(f"DOCX temp file removed {tmp_path}")


def chunk_text(text: str, chunk_size: int = 256, overlap: int = 50) -> list[str]:
    """
    Split text into chunks of approximately chunk_size tokens
    
    Args:
        text: Input text to chunk
        chunk_size: Approximate number of tokens per chunk
        overlap: Number of tokens to overlap between chunks
    
    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []
    
    # Simple word-based chunking (approximating tokens)
    words = text.split()
    chunks = []
    
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
        i += chunk_size - overlap
    logger.debug(f"chunk_text produced {len(chunks)} chunks from {len(words)} words")

    return chunks if chunks else [text]
