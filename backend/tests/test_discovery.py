from backend.app.constitution_api import constitution_router
from backend.app.constitution_index import build_constitution_index
from backend.app.database import initialize
from backend.app.discovery_api import discovery_router
from backend.app.knowledge import seed_knowledge
from backend.app.review_admin import admin_router
import pytest


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    db = tmp_path_factory.mktemp("directory") / "library.sqlite3"
    initialize(db)
    seed_knowledge(db)
    build_constitution_index(db)
    return {route.path: route.endpoint for router in (
        discovery_router(db), constitution_router(db), admin_router(db)
    ) for route in router.routes}


def directory(routes, **overrides):
    return routes["/api/constitution/directory"](**(
        dict(q="", number=None, year=None, operation="", article="", status="") | overrides
    ))


def test_act_identity_is_separate_from_verified_mapping(library):
    result = directory(library)
    assert [item["number"] for item in result["items"]] == list(range(1, 107))
    assert sum(item["document_status"] == "official_link" for item in result["items"]) == 19
    assert sum(item["mapping_count"] > 0 for item in result["items"]) == 23
    assert [item["number"] for item in directory(library, q="Amendment 86", year=2002)["items"]] == [86]
    assert [item["number"] for item in directory(library, article="21A", operation="insertion")["items"]] == [86]
    entry = library["/api/constitution/directory/{number}"](48)
    assert entry["changes"] == [] and entry["act_url"].endswith("C048Act.pdf")


def test_official_act_and_current_text_are_separate(library):
    detail = library["/api/constitution/directory/{number}"](100)
    assert [item["page_number"] for item in detail["original_pages"]] == list(range(382, 401))
    assert "28th May, 2015" in detail["original_pages"][0]["text"]
    detail = library["/api/constitution/directory/{number}"](106)
    assert detail["assent_date"] == "2023-09-28"
    assert detail["original_pages"] == []
    assert {link["target"] for link in detail["changes"]} == {
        "239AA(2)(ba)", "239AA(2)(bb)", "239AA(2)(bc)", "330A", "332A", "334A"
    }
    assert {link["effective_date"] for link in detail["changes"]} == {"2026-04-16"}


def test_parts_schedules_preamble_and_global_search(library):
    index = library["/api/constitution/parts/{roman}"]("III")["items"]
    assert {item["group"] for item in index} == {"equality", "freedom", "exploitation", "religion", "culture", "remedies", "other"}
    for ref in ("24", "26", "32"):
        assert any(item["reference"] == ref for item in index)
    part_four = library["/api/constitution/articles"]("", 100, 0, "Part IV")["items"]
    assert "39A" in {item["reference"] for item in part_four}
    assert "51A" not in {item["reference"] for item in part_four}
    preamble = library["/api/constitution/units/{reference:path}"]("Preamble")
    assert "WE, THE PEOPLE OF INDIA" in preamble["original_text"]
    assert preamble["history"][0]["amendment_number"] == 42
    schedules = library["/api/constitution/structure"]()["items"]
    assert sum(item["kind"] == "schedule" for item in schedules) == 12
    schedule = library["/api/constitution/units/{reference:path}"]("Eleventh Schedule")
    assert schedule["pdf_url"].endswith("#page=380")
    assert "243G" in schedule["related_articles"]
    duties = library["/api/constitution/units/{reference:path}"]("51A")
    assert [row["reference"] for row in duties["children"]] == [f"51A({letter})" for letter in "abcdefghijk"]
    results = library["/api/constitution/discover"]("right to education")
    assert any(item["reference"] == "21A" for item in results["articles"])
    assert any(item["number"] == 86 for item in results["amendments"])
    assert library["/api/constitution/discover"]("no-such-record")["articles"] == []
