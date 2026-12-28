"""Phase 11: receipt OCR and natural-language expense input.

OCR is deliberately optional at runtime: install the Python packages and the
Tesseract executable to enable local OCR. No external AI service or secret is
required. All receipt downloads and database writes use the caller's JWT.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import PurePosixPath
from typing import Any

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.core.config import settings
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money

router = APIRouter(prefix="/ai/expense-input", tags=["phase-11-expense-input"])
MAX_BYTES = 10 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


def _extract_text(content: bytes, mime: str) -> tuple[str, str]:
    """Extract text with the Tesseract executable, without Pillow bindings."""
    if mime == "application/pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise HTTPException(503, "PDF receipt support requires pypdf. Install backend requirements.") from exc
        try:
            reader = PdfReader(io.BytesIO(content))
            pages = []
            for page in reader.pages[:10]:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(page_text)
                else:
                    raise HTTPException(422, "This PDF contains scanned pages. Upload it as an image or use a searchable PDF.")
            return "\n".join(pages), "tesseract"
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(422, "The PDF receipt could not be read.") from exc

    suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(mime)
    if suffix is None:
        raise HTTPException(415, "Unsupported receipt image format")
    executable = shutil.which("tesseract")
    if not executable and os.name == "nt":
        windows_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.isfile(windows_path):
            executable = windows_path
    if not executable:
        raise HTTPException(503, "Tesseract OCR is not installed or is not available on PATH.")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="smartspend-ocr-", suffix=suffix, delete=False) as image_file:
            image_file.write(content)
            temp_path = image_file.name
        result = subprocess.run(
            [executable, temp_path, "stdout"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        return result.stdout, "tesseract"
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "Receipt OCR took too long. Try a smaller or clearer image.") from exc
    except subprocess.CalledProcessError as exc:
        raise HTTPException(422, "The receipt image could not be processed by Tesseract.") from exc
    except OSError as exc:
        raise HTTPException(503, "Tesseract OCR could not be started.") from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)

def _parse_receipt(text: str) -> dict[str, Any]:
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines() if x.strip()]
    merchant = next((x[:200] for x in lines[:6] if len(x) >= 3 and not re.search(r"\b(tax invoice|receipt|bill|cash memo)\b", x, re.I)), None)
    date_match = re.search(r"\b(20\d{2}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.](?:20)?\d{2})\b", text)
    parsed_date = None
    if date_match:
        raw = date_match.group(1).replace("/", "-").replace(".", "-")
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d-%m-%y"):
            try:
                from datetime import datetime
                parsed_date = datetime.strptime(raw, fmt).date()
                break
            except ValueError:
                continue
    amounts = []
    for line in lines:
        matches = re.findall(r"(?:₹|INR|Rs\.?\s*)\s*([0-9][0-9,]*(?:\.\d{1,2})?)|([0-9][0-9,]*\.\d{2})", line, re.I)
        for a, b in matches:
            value = (a or b).replace(",", "")
            try:
                amounts.append((Decimal(value), line))
            except Exception:
                pass
    total = None
    for value, line in reversed(amounts):
        if re.search(r"\b(grand\s+total|total|amount\s+paid|net\s+amount|payable)\b", line, re.I):
            total = value
            break
    if total is None and amounts:
        total = max(v for v, _ in amounts)
    tax = None
    for value, line in amounts:
        if re.search(r"\b(gst|tax|cgst|sgst|igst)\b", line, re.I):
            tax = value
            break
    return {
        "merchant": merchant,
        "date": parsed_date.isoformat() if parsed_date else None,
        "total": float(total) if total is not None and total > 0 else None,
        "tax": float(tax) if tax is not None and tax >= 0 else None,
        "items": [],
    }


class VoiceParseIn(BaseModel):
    transcript: str = Field(min_length=3, max_length=1000)


class DuplicateCheckIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    date: date
    description: str = Field(default="", max_length=500)
    merchant: str | None = Field(default=None, max_length=200)


@router.post("/receipt/{receipt_id}/scan")
def scan_receipt(receipt_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("receipts", {"select":"*", "id":f"eq.{receipt_id}", "user_id":f"eq.{user.id}", "limit":"1"})
    if not rows:
        raise HTTPException(404, "Receipt not found")
    receipt = rows[0]
    path = receipt.get("file_path", "")
    if not path.startswith(f"{user.id}/") or ".." in PurePosixPath(path).parts:
        raise HTTPException(403, "Receipt path is not owned by the authenticated user")
    url = settings.SUPABASE_URL.rstrip("/") + "/storage/v1/object/authenticated/receipts/" + path
    headers = {"apikey": settings.SUPABASE_ANON_KEY, "Authorization": f"Bearer {user.access_token}"}
    try:
        response = httpx.get(url, headers=headers, timeout=30)
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Receipt storage is unavailable") from exc
    if response.status_code != 200:
        raise HTTPException(502, "Could not retrieve the uploaded receipt from private storage")
    if len(response.content) > MAX_BYTES:
        raise HTTPException(413, "Receipt exceeds the 10 MB processing limit")
    try:
        raw_text, engine = _extract_text(response.content, receipt["mime_type"])
        if not raw_text.strip():
            raise HTTPException(422, "No readable text was found. Try a sharper, well-lit receipt image.")
        extracted = _parse_receipt(raw_text)
        changes = {
            "ocr_engine": engine,
            "ocr_raw_text": raw_text[:30000],
            "extracted_merchant": extracted["merchant"],
            "extracted_date": extracted["date"],
            "extracted_total_minor": money_to_minor(extracted["total"]) if extracted["total"] else None,
            "extracted_tax_minor": money_to_minor(extracted["tax"]) if extracted["tax"] is not None else None,
            "extracted_items": extracted["items"],
            "confidence_scores": {"text_extracted": True, "merchant": bool(extracted["merchant"]), "date": bool(extracted["date"]), "total": bool(extracted["total"])},
            "status": "completed",
        }
        updated = client.update("receipts", {"id":f"eq.{receipt_id}", "user_id":f"eq.{user.id}"}, changes)
        saved = updated[0] if updated else {**receipt, **changes}
        return {
            "receipt": {**saved,
                "extracted_total": minor_to_money(saved["extracted_total_minor"]) if saved.get("extracted_total_minor") is not None else None,
                "extracted_tax": minor_to_money(saved["extracted_tax_minor"]) if saved.get("extracted_tax_minor") is not None else None},
            "raw_text": raw_text[:30000],
            "message": "Receipt text extracted. Review every field before creating a transaction.",
        }
    except HTTPException as exc:
        client.update("receipts", {"id":f"eq.{receipt_id}", "user_id":f"eq.{user.id}"}, {"status":"failed"})
        raise exc


@router.post("/voice/parse")
def parse_voice_expense(data: VoiceParseIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    text = data.transcript.strip()
    amount_match = re.search(r"(?:₹|INR|Rs\.?\s*)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*(?:rupees?|rs\.?)?", text, re.I)
    if not amount_match:
        raise HTTPException(422, "I couldn't identify an amount. Try saying: I spent 250 rupees on lunch today.")
    amount = Decimal(amount_match.group(1).replace(",", ""))
    if amount <= 0:
        raise HTTPException(422, "Expense amount must be greater than zero.")
    lowered = text.lower()
    txn_date = date.today()
    if "day before yesterday" in lowered:
        txn_date -= timedelta(days=2)
    elif "yesterday" in lowered:
        txn_date -= timedelta(days=1)
    elif "today" in lowered:
        pass
    kind = "income" if re.search(r"\b(received|earned|salary|income|got paid)\b", lowered) else "expense"
    categories = client.select("categories", {"select":"id,name,type", "or":f"(user_id.eq.{user.id},user_id.is.null)"})
    category = None
    keywords = {
        "food": ["food", "lunch", "dinner", "breakfast", "restaurant", "coffee", "snack"],
        "groceries": ["grocery", "groceries", "vegetables", "supermarket"],
        "transport": ["petrol", "fuel", "bus", "train", "taxi", "uber", "transport"],
        "shopping": ["shopping", "clothes", "purchase"],
        "healthcare": ["medicine", "doctor", "hospital", "medical"],
        "education": ["book", "course", "tuition", "college"],
        "entertainment": ["movie", "cinema", "game"],
        "housing": ["rent", "house"],
        "utilities": ["electricity", "water bill", "internet bill"],
    }
    for cat in categories:
        if cat.get("type") not in (kind, "both"):
            continue
        name = cat.get("name", "").lower()
        terms = keywords.get(name, [name])
        if any(term and term in lowered for term in terms):
            category = {"id":cat["id"], "name":cat["name"]}
            break
    merchant = None
    merchant_match = re.search(r"\b(?:at|from)\s+([A-Za-z][A-Za-z0-9 &'._-]{1,60}?)(?:\s+(?:for|on|today|yesterday)|[,.]|$)", text, re.I)
    if merchant_match:
        merchant = merchant_match.group(1).strip()
    description = re.sub(r"\s+", " ", text).strip()
    return {
        "amount": float(amount), "transaction_type": kind, "date": txn_date.isoformat(),
        "category_id": category["id"] if category else None,
        "category_name": category["name"] if category else None,
        "description": description[:500], "merchant": merchant,
        "needs_review": True,
        "message": "Review the amount, date and category before saving. This endpoint never creates a transaction.",
    }


@router.post("/duplicates/check")
def check_duplicate(data: DuplicateCheckIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    params = {"select":"id,description,merchant,amount_minor,date,type", "user_id":f"eq.{user.id}", "date":f"eq.{data.date.isoformat()}", "amount_minor":f"eq.{money_to_minor(data.amount)}", "type":"eq.expense", "limit":"20"}
    rows = client.select("transactions", params)
    desc = data.description.casefold().strip()
    merchant = (data.merchant or "").casefold().strip()
    matches = [r for r in rows if (desc and desc == (r.get("description") or "").casefold().strip()) or (merchant and merchant == (r.get("merchant") or "").casefold().strip()) or (not desc and not merchant)]
    return {"possible_duplicate": bool(matches), "matches":[{"id":r["id"],"description":r.get("description"),"merchant":r.get("merchant"),"date":r["date"]} for r in matches[:5]]}
