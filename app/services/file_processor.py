# app/services/file_processor.py
"""
File processing service for extracting text from various file types.

Supports:
- PDF files (pypdf)
- Images (pytesseract OCR)
- Plain text files
"""

import os
from typing import Optional, List
from pathlib import Path


class FileProcessor:
    """Service for extracting text from uploaded files."""

    def __init__(self):
        """Initialize file processor."""
        self.supported_extensions = {
            '.pdf', '.txt',
            '.png', '.jpg', '.jpeg',
        }

    async def process_file(self, file_path: str) -> str:
        """
        Extract text from a file based on its extension.

        Args:
            file_path: Path to the uploaded file

        Returns:
            Extracted text content

        Raises:
            ValueError: If file type is not supported or extraction fails
        """
        file_extension = Path(file_path).suffix.lower()

        if file_extension not in self.supported_extensions:
            raise ValueError(
                f"Unsupported file type: {file_extension}. "
                f"Supported types: {', '.join(self.supported_extensions)}"
            )

        try:
            if file_extension == '.pdf':
                return await self._extract_from_pdf(file_path)
            elif file_extension == '.txt':
                return await self._extract_from_text(file_path)
            elif file_extension in {'.png', '.jpg', '.jpeg'}:
                return await self._extract_from_image(file_path)
            else:
                raise ValueError(f"Handler not implemented for {file_extension}")

        except Exception as e:
            raise ValueError(f"Failed to extract text from file: {str(e)}")

    async def _extract_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF using pypdf.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text

        Raises:
            ImportError: If pypdf is not installed
            ValueError: If PDF extraction fails
        """
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ImportError(
                "pypdf is not installed. Install with: pip install pypdf"
            )

        try:
            reader = PdfReader(file_path)
            text_parts = []

            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    # Add page marker for context
                    text_parts.append(f"[Page {page_num}]\n{text}\n")

            extracted_text = "\n".join(text_parts)

            if not extracted_text.strip():
                raise ValueError("No text could be extracted from PDF")

            return extracted_text

        except Exception as e:
            raise ValueError(f"PDF extraction failed: {str(e)}")

    async def _extract_from_text(self, file_path: str) -> str:
        """
        Extract text from plain text file.

        Args:
            file_path: Path to text file

        Returns:
            File content

        Raises:
            ValueError: If file read fails
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    return f.read()
            except Exception as e:
                raise ValueError(f"Failed to read text file: {str(e)}")
        except Exception as e:
            raise ValueError(f"Failed to read text file: {str(e)}")

    async def _extract_from_image(self, file_path: str) -> str:
        """
        Extract text from image using OCR (pytesseract).

        Args:
            file_path: Path to image file

        Returns:
            Extracted text via OCR

        Raises:
            ImportError: If PIL or pytesseract is not installed
            ValueError: If OCR extraction fails
        """
        try:
            from PIL import Image
            import pytesseract
        except ImportError as e:
            raise ImportError(
                "Required libraries not installed. "
                "Install with: pip install pillow pytesseract"
            )

        try:
            # Open image
            image = Image.open(file_path)

            # Perform OCR
            text = pytesseract.image_to_string(image)

            if not text.strip():
                raise ValueError("No text could be extracted from image")

            return text

        except pytesseract.TesseractNotFoundError:
            raise ValueError(
                "Tesseract OCR engine not found. "
                "Please install Tesseract: https://github.com/tesseract-ocr/tesseract"
            )
        except Exception as e:
            raise ValueError(f"Image OCR failed: {str(e)}")

    async def process_multiple_files(
        self,
        file_paths: List[str]
    ) -> str:
        """
        Process multiple files and combine their text content.

        Args:
            file_paths: List of file paths to process

        Returns:
            Combined text from all files

        Raises:
            ValueError: If any file processing fails
        """
        all_text = []

        for i, file_path in enumerate(file_paths, 1):
            filename = Path(file_path).name

            try:
                text = await self.process_file(file_path)

                # Add file marker
                all_text.append(f"[File {i}: {filename}]\n{text}\n")

            except Exception as e:
                # Log error but continue with other files
                print(f"⚠️ Warning: Failed to process {filename}: {str(e)}")
                continue

        if not all_text:
            raise ValueError("Failed to extract text from any files")

        return "\n".join(all_text)

    def cleanup_temp_file(self, file_path: str) -> None:
        """
        Delete temporary uploaded file.

        Args:
            file_path: Path to file to delete
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"⚠️ Warning: Failed to delete temp file {file_path}: {str(e)}")


# Global file processor instance
file_processor = FileProcessor()
