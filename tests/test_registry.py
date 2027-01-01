from tools import registry


def test_tool_schemas_cover_all_dispatch_names():
    schema_names = {schema["name"] for schema in registry.TOOL_SCHEMAS}
    dispatch_names = set(registry.TOOL_DISPATCH.keys())
    assert schema_names == dispatch_names


def test_execute_tool_calls_matching_handler(monkeypatch):
    calls = []
    monkeypatch.setitem(registry.TOOL_DISPATCH, "open_app", lambda args: calls.append(args) or "tamam")

    result = registry.execute_tool("open_app", {"app_name": "chrome"})

    assert calls == [{"app_name": "chrome"}]
    assert result == "tamam"


def test_execute_tool_unknown_name_returns_turkish_message():
    result = registry.execute_tool("olmayan_arac", {})
    assert "Bilinmeyen araç" in result


def test_execute_tool_catches_exceptions():
    def boom(_args):
        raise RuntimeError("patladı")

    import tools.registry as reg

    original = reg.TOOL_DISPATCH.get("open_app")
    reg.TOOL_DISPATCH["open_app"] = boom
    try:
        result = reg.execute_tool("open_app", {})
        assert "hata" in result.lower()
    finally:
        reg.TOOL_DISPATCH["open_app"] = original
