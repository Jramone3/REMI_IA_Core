import json
import server


def test_rea_analyze_blocks_disallowed_command():
    res = json.loads(server.tool_rea_analyze(command="uninstall"))
    assert res["ok"] is False
    assert "no permitido" in res["error"]


def test_rea_analyze_blocks_env_target(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SECRET=123\n", encoding="utf-8")
    res = json.loads(server.tool_rea_analyze(command="analyze", target=str(env_file)))
    assert res["ok"] is False
    assert "bloqueada" in res["error"].lower()
