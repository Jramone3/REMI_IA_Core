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


def test_rag_context_injection_in_runtime_prompt(monkeypatch):
    captured = {}

    def fake_cerebras(prompt_usuario, system_prompt, model_name):
        captured["system_prompt"] = system_prompt
        return "respuesta ok"

    monkeypatch.setattr(server, "_consultar_cerebras", fake_cerebras)
    out, engine = server.consultar_remi("Explica rea_analyze y memoria curada", "Base prompt")
    assert out == "respuesta ok"
    assert "Cerebras" in engine
    assert "[CONTEXTO RAG RECUPERADO - SOLO LECTURA]" in captured["system_prompt"]
