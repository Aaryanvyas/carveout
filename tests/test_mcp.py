import json

import anyio

from carveout import mcp_server


def call(name, args):
    async def go():
        return await mcp_server.server.call_tool(name, args)

    res = anyio.run(go)
    assert not getattr(res, "is_error", False), res
    if getattr(res, "structured_content", None) is not None:
        sc = res.structured_content
        return sc.get("result", sc) if isinstance(sc, dict) and set(sc) == {"result"} else sc
    return json.loads(res.content[0].text)


def test_tools_are_registered_read_only():
    async def go():
        return await mcp_server.server.list_tools()

    tools = {t.name: t for t in anyio.run(go)}
    assert set(tools) == {"check_action", "explain_rule", "list_packs", "lint_pack"}
    for t in tools.values():
        a = t.annotations
        assert a.read_only_hint is True and a.destructive_hint is False
        assert a.idempotent_hint is True and a.open_world_hint is False


def test_check_action():
    rec = call(
        "check_action",
        {
            "pack": "uk-crypto-promotions",
            "facts": {"promo.targets_gb": True, "product.kind": "security"},
        },
    )
    assert rec["verdict"] == "not_applicable"
    rec = call(
        "check_action",
        {
            "pack": "uk-crypto-promotions",
            "facts": {"product.kind": "qualifying_cryptoasset"},
            "require_approved": False,
        },
    )
    assert rec["verdict"] == "escalate"


def test_explain_list_lint():
    info = call(
        "explain_rule",
        {"pack": "uk-crypto-promotions", "rule_id": "uk.cobs.4.12A.13R.missing_warning"},
    )
    assert info["cites"][0]["id"] == "fca:COBS 4.12A.13R"
    packs = call("list_packs", {})
    assert any(p["id"] == "uk-crypto-promotions" for p in packs)
    lint = call("lint_pack", {"pack": "uk-crypto-promotions"})
    assert lint["ok"] is True
