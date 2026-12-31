"""Document ingestion: text extraction, chunking and deterministic analysis.

Supported locally: PDF (pypdf, with a pdftotext fallback), plain text, Markdown,
CSV and JSON. The analysis step is rule-based and reports only what it can
actually see in the file: counts, detected headings, units, standards
references, equations and open-item flags. It never invents content that is not
in the document.
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .retrieval import tokenize

CHUNK_CHARS = 900
CHUNK_OVERLAP = 140

_STANDARD_RE = re.compile(
    r"\b(ISO|IEC|IEEE|ASME|ASTM|EN|BS|DIN|ACI|AISC|AISI|API|NFPA|ASHRAE|Eurocode|NEC|OSHA|SANS|EOS)\s?[-:]?\s?((?:[A-Z]{1,2}\s?)?\d{1,5}(?:[.:]\d{1,4})*)\b",
    re.IGNORECASE,
)
_NUMBER_UNIT_RE = re.compile(
    r"(?<![\w.])(-?\d+(?:\.\d+)?)\s?(mm|cm|m|km|kN|MN|N|lbf|kg|t|Pa|kPa|MPa|GPa|bar|psi|L/s|m3/s|m3/h|rpm|kW|MW|W|V|A|%|°C|K|Hz|ohm|kNm|Nm|kg/m3|m/s)(?![a-zA-Z])"
)
_HEADING_RE = re.compile(r"^\s*(?:(\d+(?:\.\d+)*)[\.\)]?\s+)?([A-Z][A-Za-z0-9 ,/\-&()]{3,80})$")
_FLAG_PATTERNS = {
    "tbd": re.compile(r"\b(TBD|TBC|to be determined|to be confirmed|pending|not verified|placeholder)\b", re.IGNORECASE),
    "assumption": re.compile(r"\b(assum\w*|assumed)\b", re.IGNORECASE),
    "reference": re.compile(r"\b(see|refer to|per)\s+(section|clause|table|figure)\b", re.IGNORECASE),
    "safety": re.compile(r"\b(safety|hazard|risk|protective|lockout|PPE)\b", re.IGNORECASE),
    "cost": re.compile(r"\b(cost|budget|price|USD|EGP|EUR)\b", re.IGNORECASE),
}


class ExtractionError(ValueError):
    pass


def _pdf_text(data: bytes) -> Tuple[List[str], str]:
    pages: List[str] = []
    engine = "pypdf"
    try:
        from pypdf import PdfReader  # imported lazily so the module loads without it

        reader = PdfReader(io.BytesIO(data))
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                pages.append("")
    except Exception as exc:  # pragma: no cover - depends on the file
        raise ExtractionError(f"Could not read the PDF: {exc}") from exc
    if not any(p.strip() for p in pages):
        # Scanned or oddly encoded PDF: fall back to the poppler text layer.
        if shutil.which("pdftotext"):
            engine = "pdftotext"
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as fh:
                fh.write(data)
                fh.flush()
                out = subprocess.run(
                    ["pdftotext", "-layout", fh.name, "-"], capture_output=True, timeout=60
                ).stdout.decode("utf-8", "replace")
            pages = out.split("\f") if out.strip() else pages
        if not any(p.strip() for p in pages):
            raise ExtractionError(
                "No selectable text found. This looks like a scanned PDF; OCR is not enabled in this phase."
            )
    return pages, engine


def extract(filename: str, data: bytes) -> Tuple[List[str], str]:
    name = (filename or "upload").lower()
    if name.endswith(".pdf") or data[:4] == b"%PDF":
        return _pdf_text(data)
    for encoding in ("utf-8", "utf-16", "cp1256", "latin-1"):
        try:
            text = data.decode(encoding)
            return [text], f"text/{encoding}"
        except UnicodeDecodeError:
            continue
    raise ExtractionError("Unsupported file. This phase reads PDF, TXT, MD, CSV and JSON.")


def chunk_pages(pages: List[str]) -> List[Dict]:
    chunks: List[Dict] = []
    ordinal = 0
    for page_no, page_text in enumerate(pages, start=1):
        text = re.sub(r"[ \t]+", " ", page_text or "").strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            piece = text[start : start + CHUNK_CHARS]
            if piece.strip():
                chunks.append({"page": page_no, "ordinal": ordinal, "text": piece.strip()})
                ordinal += 1
            if start + CHUNK_CHARS >= len(text):
                break
            start += CHUNK_CHARS - CHUNK_OVERLAP
    return chunks


def analyse(pages: List[str]) -> Dict:
    full = "\n".join(pages)
    words = re.findall(r"[A-Za-z][A-Za-z\-']+", full)
    sentences = [s for s in re.split(r"[.!?]\s", full) if len(s.strip()) > 20]
    headings: List[str] = []
    for line in full.splitlines():
        line = line.strip()
        if 4 <= len(line) <= 80 and _HEADING_RE.match(line) and not line.endswith("."):
            if sum(c.isdigit() for c in line) < len(line) * 0.5:
                headings.append(line)
    standards = sorted({f"{m[0].upper()} {m[1]}" for m in _STANDARD_RE.findall(full)})
    quantities = [f"{m[0]} {m[1]}" for m in _NUMBER_UNIT_RE.findall(full)]
    unit_counts = Counter(u for _v, u in _NUMBER_UNIT_RE.findall(full))
    equations = [ln.strip() for ln in full.splitlines() if "=" in ln and len(ln.strip()) < 120]
    flags = {name: len(rx.findall(full)) for name, rx in _FLAG_PATTERNS.items()}
    tokens = [t for t in tokenize(full) if len(t) > 3]
    keywords = [w for w, _c in Counter(tokens).most_common(12)]
    reading_minutes = max(1, round(len(words) / 220)) if words else 0
    return {
        "pages": len(pages),
        "words": len(words),
        "characters": len(full),
        "sentences": len(sentences),
        "reading_minutes": reading_minutes,
        "headings": headings[:15],
        "heading_count": len(headings),
        "standards": standards[:20],
        "quantities": quantities[:20],
        "quantity_count": len(quantities),
        "unit_histogram": dict(unit_counts.most_common(10)),
        "equations": equations[:10],
        "flags": flags,
        "keywords": keywords,
        "text_preview": full[:1200].strip(),
        "method": "rule-based extraction (no model inference)",
    }
