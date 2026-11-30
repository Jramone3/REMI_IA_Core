import json
import server


def test_rag_search_empty_query():
    res = json.loads(server.tool_rag_search(""))
    assert res["ok"] is False


def test_rag_search_finds_rea_or_candidates():
    res = json.loads(server.tool_rag_search("candidatos curada rea_analyze", top_k=3))
    assert res["ok"] is True
    assert res["matches_count"] >= 1
    assert len(res["results"]) >= 1
