"""Extract bounded text from supported attachments for LLM context."""

import base64
import csv
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile

import openpyxl
import xlrd
from openpyxl.utils.exceptions import InvalidFileException


TEXT_EXTENSIONS = {".txt", ".csv"}
EXCEL_EXTENSIONS = {".xls", ".xlsx"}
MAX_INTERPRETABLE_SIZE = 2 * 1024 * 1024
MAX_FILE_CHARACTERS = 12000
MAX_TOTAL_CHARACTERS = 24000
MAX_ROWS = 100
MAX_COLUMNS = 30


def _decode_text(data):
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return ""


def _csv_text(data):
    text = _decode_text(data)
    rows = csv.reader(StringIO(text))
    return "\n".join(" | ".join(row[:MAX_COLUMNS]) for _, row in zip(range(MAX_ROWS), rows))


def _xlsx_text(data):
    workbook = openpyxl.load_workbook(BytesIO(data), read_only=True, data_only=True)
    lines = []
    for worksheet in workbook.worksheets:
        lines.append(f"Planilha: {worksheet.title}")
        for row_index, row in enumerate(worksheet.iter_rows(values_only=True)):
            if row_index >= MAX_ROWS:
                break
            values = [str(value) if value is not None else "" for value in row[:MAX_COLUMNS]]
            if any(values):
                lines.append(" | ".join(values))
    workbook.close()
    return "\n".join(lines)


def _xls_text(data):
    workbook = xlrd.open_workbook(file_contents=data, on_demand=True)
    lines = []
    for worksheet in workbook.sheets():
        lines.append(f"Planilha: {worksheet.name}")
        for row_index in range(min(worksheet.nrows, MAX_ROWS)):
            values = [
                str(worksheet.cell_value(row_index, column_index))
                for column_index in range(min(worksheet.ncols, MAX_COLUMNS))
            ]
            if any(values):
                lines.append(" | ".join(values))
    workbook.release_resources()
    return "\n".join(lines)


def _extract_file(name, data):
    extension = Path(name).suffix.lower()
    if not data or len(data) > MAX_INTERPRETABLE_SIZE:
        return ""
    try:
        if extension == ".txt":
            return _decode_text(data)[:MAX_FILE_CHARACTERS]
        if extension == ".csv":
            return _csv_text(data)[:MAX_FILE_CHARACTERS]
        if extension == ".xlsx":
            return _xlsx_text(data)[:MAX_FILE_CHARACTERS]
        if extension == ".xls":
            return _xls_text(data)[:MAX_FILE_CHARACTERS]
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, InvalidFileException, xlrd.XLRDError):
        return ""
    return ""


def _format_context(extracted):
    parts = [
        f"[Anexo interpretado: {name}]\n{text}"
        for name, text in extracted
        if text.strip()
    ]
    return "\n\n".join(parts)[:MAX_TOTAL_CHARACTERS]


def extract_stored_attachment_context(item, upload_folder):
    extracted = []
    folder = Path(upload_folder)
    for attachment in item.attachments:
        extension = Path(attachment.original_name).suffix.lower()
        if extension not in TEXT_EXTENSIONS | EXCEL_EXTENSIONS:
            continue
        path = folder / attachment.storage_name
        if not path.is_file() or path.stat().st_size > MAX_INTERPRETABLE_SIZE:
            continue
        text = _extract_file(attachment.original_name, path.read_bytes())
        if text:
            extracted.append((attachment.original_name, text))
    return _format_context(extracted)


def extract_payload_attachment_context(payload):
    extracted = []
    for attachment in payload.get("interpretableAttachments", [])[:5]:
        if not isinstance(attachment, dict):
            continue
        name = str(attachment.get("name", ""))[:255]
        extension = Path(name).suffix.lower()
        if extension not in TEXT_EXTENSIONS | EXCEL_EXTENSIONS:
            continue
        try:
            if extension in TEXT_EXTENSIONS:
                data = str(attachment.get("content", "")).encode("utf-8")
            else:
                data = base64.b64decode(attachment.get("contentBase64", ""), validate=True)
        except (ValueError, TypeError):
            continue
        text = _extract_file(name, data)
        if text:
            extracted.append((name, text))
    return _format_context(extracted)
