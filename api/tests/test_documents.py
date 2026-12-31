import pytest

from app import documents


SAMPLE = """Pump Station Upgrade — Technical Report

1. Scope
This report covers the hydraulic and structural checks for the retrofit.

2. Hydraulics
Design flow is 180 L/s against a total head of 42 m. The suction line is DN300.
Friction factor f = 0.021 at a Reynolds number of 120000.
Reference: ISO 9906 and ASME B31.3.

3. Structure
The plinth is 4.2 m x 3.1 m and 0.45 m thick. Concrete to ACI 318.
Assumption: soil bearing capacity 150 kPa (to be confirmed).
"""


def test_extract_plain_text():
    pages, engine = documents.extract("report.txt", SAMPLE.encode())
    assert len(pages) == 1
    assert "hydraulic" in pages[0].lower()
    assert engine.startswith("text/")


def test_chunking_keeps_page_numbers():
    chunks = documents.chunk_pages(["short page one", "page two " * 300])
    assert chunks[0]["page"] == 1
    assert any(c["page"] == 2 for c in chunks)
    assert [c["ordinal"] for c in chunks] == sorted(c["ordinal"] for c in chunks)


def test_analysis_counts_and_detections():
    a = documents.analyse([SAMPLE])
    assert a["pages"] == 1
    assert a["words"] > 50
    assert "ISO 9906" in a["standards"]
    assert "ASME B31.3" in a["standards"]
    assert a["quantity_count"] >= 3
    assert a["flags"]["assumption"] >= 1
    assert a["flags"]["tbd"] >= 1
    assert a["headings"]


def test_empty_pdf_like_input_raises():
    with pytest.raises(documents.ExtractionError):
        documents.extract("x.pdf", b"not a pdf at all")
