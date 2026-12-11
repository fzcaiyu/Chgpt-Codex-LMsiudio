def convert(payload):
    """Move tools from 'additional_tools' input items into the top-level 'tools' list.

    LM Studio rejects input items of type 'additional_tools' (invalid_union).
    Returns (payload, moved_count).
    """
    moved = []
    kept = []
    for item in payload.get("input", []):
        if isinstance(item, dict) and item.get("type") == "additional_tools":
            moved.extend(item.get("tools", []) or [])
        else:
            kept.append(item)

    if moved:
        tools = list(payload.get("tools") or [])
        names = {t.get("name") for t in tools if isinstance(t, dict) and t.get("name")}
        for t in moved:
            name = t.get("name") if isinstance(t, dict) else None
            if name and name in names:
                continue
            if name:
                names.add(name)
            tools.append(t)
        payload["tools"] = tools

    # Chat templates require the system message first. Merge every developer/system
    # message into one leading message, keeping the other items in order.
    sys_parts = []
    rest = []
    for item in kept:
        if isinstance(item, dict) and item.get("type") == "message" and item.get("role") in ("developer", "system"):
            content = item.get("content")
            if isinstance(content, str):
                content = [{"type": "input_text", "text": content}]
            sys_parts.extend(content or [])
        else:
            rest.append(item)
    kept = ([{"type": "message", "role": "developer", "content": sys_parts}] if sys_parts else []) + rest


    payload["input"] = kept

    # LM Studio requires text.format; Codex sends text without it.
    text = payload.get("text")
    if not isinstance(text, dict):
        text = {}
    text.setdefault("format", {"type": "text"})
    payload["text"] = text
    return payload, len(moved)

