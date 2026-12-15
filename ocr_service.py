import os
from PIL import Image, ImageOps

try:
    import pytesseract
except ImportError:
    pytesseract = None


def extract_ocr_text(image_path):
    """
    Run Tesseract OCR on a prescription image.
    Fails gracefully if Tesseract binary or pytesseract is missing.
    """
    if pytesseract is None:
        return {
            "success": False,
            "text": "",
            "error": "pytesseract is not installed. Proceeding without OCR text.",
        }

    tesseract_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        with Image.open(image_path) as img:
            img = ImageOps.exif_transpose(img)
            gray = img.convert("L")
            text = pytesseract.image_to_string(gray) or ""
        return {
            "success": True,
            "text": text.strip(),
            "error": None,
        }
    except pytesseract.TesseractNotFoundError:
        return {
            "success": False,
            "text": "",
            "error": "Tesseract OCR is not installed. Staff can transcribe manually from image.",
        }
    except Exception as exc:
        return {
            "success": False,
            "text": "",
            "error": f"OCR failed ({exc}). Staff can transcribe manually from image.",
        }
