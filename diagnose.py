import json
import os
import re
import subprocess
import urllib.request

PROXY_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "convert_proxy.py")

CONFIG = os.path.join(os.path.expanduser("~"), ".codex", "config.toml")
LMS = "http://127.0.0.1:1234"
PROXY = "http://127.0.0.1:4002"
NO_WINDOW = 0x08000000
MIN_CONTEXT = 20480
LEVEL_NAME = {"ERR": "必须处理", "WARN": "建议处理", "OK": "正常"}
RANK = {"ERR": 0, "WARN": 1, "OK": 2}


def get_json(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def free_ram_gb():
    cmd = "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB"
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                             text=True, creationflags=NO_WINDOW, timeout=20).stdout
        return float(out.strip())
    except Exception:
        return None


def loaded_models():
    data = get_json(LMS + "/api/v1/models")
    if data is None:
        return None
    out = []
    for m in data.get("models", []):
        for inst in m.get("loaded_instances", []):
            cfg = inst.get("config", {})
            out.append({"key": m.get("key"), "context": cfg.get("context_length", 0),
                        "parallel": cfg.get("parallel", 1)})
    return out


def config_value(text, pattern):
    m = re.search(pattern, text, re.M)
    return m.group(1) if m else None


def diagnose():
    """Return a list of (level, title, fix). level is OK, WARN or ERR."""
    results = []
    loaded = loaded_models()
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    base = config_value(text, r'base_url = "([^"]*)"')
    model = config_value(text, r'^model = "([^"]*)"')
    wire = config_value(text, r'wire_api = "([^"]*)"')

    if loaded is None:
        results.append(("ERR", "LM Studio 没有响应（端口 1234）",
                        "打开 LM Studio，进入 Developer → Local Server，点 Start Server。"))
    elif not loaded:
        results.append(("ERR", "没有加载任何模型",
                        f"LM Studio → Model Server → Load Model，选模型，Context Length 设为 {MIN_CONTEXT}，点加载。"))
    else:
        for m in loaded:
            if m["context"] < 12288:
                results.append(("ERR", f"{m['key']} 上下文只有 {m['context']}，Codex 请求放不下",
                                f"LM Studio → Model Server → 该模型的 Load 面板，Context Length 改为 {MIN_CONTEXT}，点 Reload。"))
            elif m["context"] < MIN_CONTEXT:
                results.append(("WARN", f"{m['key']} 上下文 {m['context']}，较小，长请求可能超限",
                                f"LM Studio → Model Server → Load 面板，Context Length 改为 {MIN_CONTEXT}，点 Reload。"))
            if m["parallel"] > 1:
                results.append(("WARN", f"{m['key']} 并发数为 {m['parallel']}，多占内存",
                                "LM Studio → Model Server → Load 面板 → Advanced → Max Concurrent Predictions 改为 1，点 Reload。"))
        keys = [m["key"] for m in loaded]
        if model and model not in keys:
            results.append(("WARN", f"config.toml 的 model 是 {model}，与已加载模型不一致",
                            f"记事本打开 %USERPROFILE%\\.codex\\config.toml，第 2 行改为 model = \"{keys[0]}\"。"))

    if wire != "responses":
        results.append(("ERR", f"wire_api 不是 responses（当前：{wire}）",
                        "记事本打开 %USERPROFILE%\\.codex\\config.toml，在 [model_providers.lmstudio_local] 下把 wire_api 改为 \"responses\"。"))
    if base == PROXY + "/v1" and get_json(PROXY + "/v1/models") is None:
        results.append(("ERR", "代理未运行（端口 4002）", "回到本程序，点『代理配置』按钮。"))
    ram = free_ram_gb()
    if ram is not None and ram < 1.0:
        results.append(("WARN", f"空闲内存只有 {ram:.1f} GB，模型可能超时或报 terminated",
                        "关闭浏览器等大程序；或在 LM Studio 的 Model Server 页面对不用的模型点 Eject。"))
    if not results:
        results.append(("OK", "未发现问题", "可以直接使用。"))
    return sorted(results, key=lambda r: RANK[r[0]])


def ps(cmd):
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                             text=True, creationflags=NO_WINDOW, timeout=30).stdout
        return out.strip()
    except Exception:
        return ""


def locate_programs():
    """Return {label: path} for Codex, LM Studio and the files this tool uses."""
    found = {}
    codex = ps("(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation")
    found["Codex 安装位置"] = codex or "未找到（Get-AppxPackage 没有返回结果）"
    lms = ps("(Get-Process -Name 'LM Studio' -ErrorAction SilentlyContinue | Select-Object -First 1).Path")
    if not lms:
        for p in [r"%LOCALAPPDATA%\Programs\LM Studio\LM Studio.exe", r"C:\Program Files\LM Studio\LM Studio.exe"]:
            path = os.path.expandvars(p)
            if os.path.exists(path):
                lms = path
                break
    found["LM Studio 程序"] = lms or "未找到（请在开始菜单搜索 LM Studio 后右键查看位置）"
    found["Codex 配置文件"] = CONFIG
    found["代理脚本"] = PROXY_SCRIPT
    return found


def plan_fixes():
    """Return the automatic fixes that apply now. Each plan is a dict with a change and a reason."""
    plans = []
    keys = [m["key"] for m in (loaded_models() or [])]
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    model = config_value(text, r'^model = "([^"]*)"')
    wire = config_value(text, r'wire_api = "([^"]*)"')
    base = config_value(text, r'base_url = "([^"]*)"')
    if keys and model and model not in keys:
        plans.append({"kind": "config", "field": "model", "new": keys[0],
                      "change": f"model：{model} → {keys[0]}",
                      "reason": "config.toml 的模型名与 LM Studio 当前加载的模型不一致，请求会找不到模型。"})
    if wire and wire != "responses":
        plans.append({"kind": "config", "field": "wire_api", "new": "responses",
                      "change": f"wire_api：{wire} → responses",
                      "reason": "Codex 已不再支持 chat 接口，必须使用 responses。"})
    if base == PROXY + "/v1" and get_json(PROXY + "/v1/models") is None:
        plans.append({"kind": "proxy", "change": "启动代理（端口 4002）",
                      "reason": "配置指向代理，但代理没有运行，Codex 连不上。"})
    return plans


def apply_config(plan):
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    if plan["field"] == "model":
        text, n = re.subn(r'^model = "[^"]*"', f'model = "{plan["new"]}"', text, count=1, flags=re.M)
    else:
        text, n = re.subn(r'wire_api = "[^"]*"', f'wire_api = "{plan["new"]}"', text, count=1)
    if n == 0:
        raise RuntimeError("config.toml 中未找到要修改的行")
    with open(CONFIG, "w", encoding="utf-8", newline="") as f:
        f.write(text)


ERROR_RULES = [
    ("exceeds the available context size", "上下文不够。",
     f"LM Studio → Model Server → 该模型 Load 面板，Context Length 改为 {MIN_CONTEXT}，点 Reload。"),
    ("System message must be at the beginning", "代理运行的是旧代码。",
     "点本程序『代理配置』按钮，让代理重新加载最新代码。"),
    ("invalid_union", "Codex 请求没有经过代理，或代理未运行。",
     "确认 config.toml 的 base_url 为 http://127.0.0.1:4002/v1，然后点『代理配置』。"),
    ("no longer supported", "wire_api 设置不对。",
     "config.toml 的 wire_api 改为 \"responses\"。"),
    ("does not support image", "当前模型不支持图片。",
     "换成带视觉的模型，例如 qwen3.5-2b。"),
    ("terminated", "内存不足，模型进程被终止。",
     "关闭大程序，卸载不用的模型（Eject），并把并发数设为 1。"),
    ("Channel Error", "模型进程异常，多半是内存或上下文问题。",
     "先确认上下文为 20480，关闭大程序，然后在 LM Studio 重新加载模型。"),
    ("Connection refused", "LM Studio 或代理没有运行。",
     "点本程序『诊断』查看哪个服务未启动。"),
]


def explain_error(text):
    hits = [(key, cause, fix) for key, cause, fix in ERROR_RULES if key.lower() in text.lower()]
    if not hits:
        return "没有匹配的已知错误。请把完整错误文字发给 Claude 分析。"
    out = []
    for key, cause, fix in hits:
        level = "建议处理" if "image" in key else "必须处理"
        out.append(f"[{level}] 原因：{cause}\n处理：{fix}\n")
    return "\n".join(out)
