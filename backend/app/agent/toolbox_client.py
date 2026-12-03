"""Client for the toolbox service, which runs the tool backends that touch files,
the network or code (invoices, URL fetching, the calculator, network checks)."""
import httpx

from app.config import settings

_client = httpx.AsyncClient(base_url=settings.toolbox_url, timeout=35.0)
MAX_RESULT_CHARS = 50_000


async def exec_tool(tool: str, arguments: dict[str, object]) -> str:
    try:
        resp = await _client.post("/exec", json={"tool": tool, "arguments": arguments})
        resp.raise_for_status()
        result = str(resp.json().get("result", ""))
    except Exception as exc:  # noqa: BLE001 -- reported to the model as the tool result
        return f"[toolbox error] {type(exc).__name__}: {exc}"
    if len(result) > MAX_RESULT_CHARS:
        return f"{result[:MAX_RESULT_CHARS]}\n[truncated {len(result) - MAX_RESULT_CHARS} chars]"
    return result
