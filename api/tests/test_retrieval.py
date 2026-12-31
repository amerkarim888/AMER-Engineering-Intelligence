from app import retrieval


CORPUS = [
    {
        "id": "c1",
        "document_id": "d1",
        "document_title": "Pump Station Design Basis",
        "page": 3,
        "ordinal": 0,
        "text": "Design flow is 180 L/s with a total head of 42 m. Two duty pumps, one standby. "
        "Suction line DN300, discharge DN250.",
    },
    {
        "id": "c2",
        "document_id": "d2",
        "document_title": "Structural Notes",
        "page": 1,
        "ordinal": 0,
        "text": "The concrete plinth is designed to ACI 318. Reinforcement is ASTM A615 grade 60.",
    },
    {
        "id": "c3",
        "document_id": "d3",
        "document_title": "Electrical Scope",
        "page": 2,
        "ordinal": 0,
        "text": "Motor control centre rated 400 V, three-phase, 50 Hz. Cable sizing to IEC 60364.",
    },
]


def test_search_ranks_the_relevant_document_first():
    index = retrieval.BM25Index(CORPUS)
    hits = index.search("pump design flow head", top_k=3)
    assert hits, "expected at least one hit"
    assert hits[0].document_id == "d1"
    assert hits[0].page == 3


def test_citations_carry_document_and_page():
    index = retrieval.BM25Index(CORPUS)
    hit = index.search("concrete reinforcement", top_k=1)[0]
    assert hit.document_title == "Structural Notes"
    assert hit.document_id == "d2"
    assert hit.chunk_id == "c2"


def test_confidence_is_bounded_and_ordered():
    index = retrieval.BM25Index(CORPUS)
    good = retrieval.confidence("pump design flow", index.search("pump design flow", top_k=3))
    weak = retrieval.confidence("zeppelin", index.search("zeppelin", top_k=3))
    assert 0.0 <= weak <= good <= 1.0


def test_no_match_returns_no_hits():
    index = retrieval.BM25Index(CORPUS)
    assert index.search("quantum chromodynamics", top_k=3) == []


def test_snippet_centres_on_the_query_term():
    s = retrieval.snippet(CORPUS[2]["text"], "cable")
    assert "cable" in s.lower()
