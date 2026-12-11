import os
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagnose

CONFIG = os.path.join(os.path.expanduser("~"), ".codex", "config.toml")
PROXY_SCRIPT = os.path.abspath(__file__)


def codex_target():
    # Read the Codex app ID from the system app list, so a moved or reinstalled app still launches.
    appid = diagnose.ps("(Get-StartApps | Where-Object { $_.AppID -like 'OpenAI.Codex*' } | Select-Object -First 1).AppID")
    return "shell:AppsFolder\\" + (appid or "OpenAI.Codex_2p2nqsd0c76g0!App")
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW
MODEL = "qwen3.5-2b"
TOP_LINES = f'model_provider = "lmstudio_local"\nmodel = "{MODEL}"\n'
BLOCK = ('[model_providers.lmstudio_local]\nname = "LM Studio Local"\n'
         'base_url = "http://127.0.0.1:4002/v1"\nwire_api = "responses"\n'
         'requires_openai_auth = false\n')


def read_config():
    with open(CONFIG, encoding="utf-8") as f:
        return f.read()


def write_config(text):
    with open(CONFIG, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def strip_added(text):
    # Remove the top-level model_provider/model lines and the lmstudio_local table.
    out = []
    in_top = True
    skip_block = False
    for line in text.splitlines(keepends=True):
        s = line.strip()
        if s.startswith("["):
            in_top = False
            skip_block = (s == "[model_providers.lmstudio_local]")
        if skip_block:
            continue
        if in_top and (re.match(r"model_provider\s*=", s) or re.match(r"model\s*=", s)):
            continue
        out.append(line)
    return "".join(out)


def set_original():
    write_config(strip_added(read_config()))


def set_proxy():
    text = strip_added(read_config())
    if not text.endswith("\n"):
        text += "\n"
    write_config(TOP_LINES + text + "\n" + BLOCK)


def kill_old_proxies():
    # Stop proxies started outside this app so port 4002 is free.
    cmd = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
           "Where-Object { $_.CommandLine -like '*--proxy*' } | "
           "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    subprocess.run(["powershell", "-NoProfile", "-Command", cmd], creationflags=NO_WINDOW)


def relaunch_as_admin():
    # Start a new copy of this program with the Windows UAC prompt (administrator rights).
    script = os.path.abspath(__file__)
    cmd = (f"Start-Process -FilePath '{sys.executable}' -ArgumentList '\"{script}\"' -Verb RunAs")
    subprocess.Popen(["powershell", "-NoProfile", "-Command", cmd], creationflags=NO_WINDOW)


def with_permission_retry(fn):
    """Run a config write. On a permission error, ask the user whether to retry."""
    while True:
        try:
            fn()
            return True
        except PermissionError as e:
            choice = messagebox.askyesnocancel(
                    "需要权限",
                    f"无法写入配置文件：\n{e}\n\n可能是 Codex 正在占用它，请先完全退出 Codex。\n\n"
                    "是：以管理员身份重新启动本程序\n否：重试\n取消：放弃")
            if choice is None:
                return False
            if choice:
                relaunch_as_admin()
                os._exit(0)


class App:
    def __init__(self, root):
        self.root = root
        self.proc = None
        root.title("ChatGPT 桌面版 & LM Studio 一键联网")
        try:
            self.icon_img = tk.PhotoImage(data=ICON_B64)
            root.iconphoto(True, self.icon_img)
        except tk.TclError:
            pass
        root.geometry("320x490")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.mode_label = tk.Label(root, text="当前模式：读取中", fg="gray")
        self.mode_label.pack(pady=(12, 0))
        tk.Button(root, text="原始模式", height=2, command=self.on_original).pack(fill="x", padx=20, pady=(8, 8))
        tk.Button(root, text="本地模式", height=2, command=self.on_proxy).pack(fill="x", padx=20, pady=8)
        tk.Button(root, text="关闭（停止代理并恢复原版配置）", height=2, command=self.on_close).pack(fill="x", padx=20, pady=8)
        tk.Button(root, text="诊断（检查问题）", height=2, command=self.on_diagnose).pack(fill="x", padx=20, pady=8)
        tk.Button(root, text="错误排查（粘贴报错）", height=2, command=self.on_explain).pack(fill="x", padx=20, pady=8)
        tk.Button(root, text="🛠 自动修复", height=2, command=self.on_autofix).pack(fill="x", padx=20, pady=8)
        tk.Button(root, text="🔍 程序位置", height=2, command=self.on_locate).pack(fill="x", padx=20, pady=8)
        self.status = tk.Label(root, text="就绪", fg="gray")
        self.status.pack(pady=(4, 0))
        self.refresh_mode()
        # Visual style: white background, flat light buttons, one font family.
        root.configure(bg="#ffffff")
        for w in root.winfo_children():
            if isinstance(w, tk.Button):
                w.config(font=("Microsoft YaHei UI", 10), bg="#eef2f7", activebackground="#dbe4f0",
                         relief="flat", bd=0, cursor="hand2")
            elif isinstance(w, tk.Label):
                w.config(bg="#ffffff", font=("Microsoft YaHei UI", 9))
        self.mode_label.config(font=("Microsoft YaHei UI", 11, "bold"))

    def show_text(self, title, content):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("560x420")
        box = tk.Text(win, wrap="word")
        box.insert("1.0", content)
        box.config(state="disabled")
        box.pack(fill="both", expand=True, padx=10, pady=10)

    def on_diagnose(self):
        try:
            lines = [f"[{diagnose.LEVEL_NAME[level]}] {title}\n    处理：{fix}\n" for level, title, fix in diagnose.diagnose()]
            self.show_text("诊断结果", "\n".join(lines))
        except Exception as e:
            messagebox.showerror("诊断出错", str(e))

    def on_autofix(self):
        try:
            plans = diagnose.plan_fixes()
            if not plans:
                messagebox.showinfo("自动修复", "没有需要自动修复的项目。\n上下文、并发数等需要在 LM Studio 界面手动调整，请看「诊断」里的处理步骤。")
                return
            detail = "\n\n".join(f"• {p['change']}\n  原因：{p['reason']}" for p in plans)
            if not messagebox.askyesno("自动修复", f"将执行以下修改：\n\n{detail}\n\n确认执行吗？"):
                return
            for p in plans:
                if p["kind"] == "proxy":
                    self.start_proxy()
                else:
                    if not with_permission_retry(lambda: diagnose.apply_config(p)):
                        return
            done = "\n".join(f"• {p['change']}" for p in plans)
            steps = []
            if any(p["kind"] == "config" for p in plans):
                steps.append("完全退出 Codex（含托盘图标），然后重新打开，新配置才会生效。")
            if any(p["kind"] == "proxy" for p in plans):
                steps.append("代理已启动（端口 4002），无需额外操作。")
            self.status.config(text="自动修复完成，见提示", fg="green")
            self.refresh_mode()
            messagebox.showinfo("自动修复完成", "已执行：\n" + done + "\n\n下一步：\n" + "\n".join(steps))
            self.on_diagnose()
        except Exception as e:
            messagebox.showerror("自动修复出错", str(e))

    def on_locate(self):
        try:
            found = diagnose.locate_programs()
            self.show_text("程序位置", "\n".join(f"{k}：\n    {v}\n" for k, v in found.items()))
        except Exception as e:
            messagebox.showerror("查找出错", str(e))

    def on_explain(self):
        win = tk.Toplevel(self.root)
        win.title("错误排查")
        win.geometry("560x420")
        box = tk.Text(win, height=8, wrap="word")
        box.pack(fill="x", padx=10, pady=10)
        out = tk.Text(win, wrap="word")
        out.pack(fill="both", expand=True, padx=10)
        out.config(state="disabled")

        def analyze():
            out.config(state="normal")
            out.delete("1.0", "end")
            out.insert("1.0", diagnose.explain_error(box.get("1.0", "end")))
            out.config(state="disabled")

        tk.Button(win, text="分析", command=analyze).pack(pady=10)

    def refresh_mode(self):
        try:
            with open(CONFIG, encoding="utf-8") as f:
                base = diagnose.config_value(f.read(), r'base_url = "([^"]*)"')
            if base == diagnose.PROXY + "/v1":
                self.mode_label.config(text="当前模式：本地模式", fg="green")
            else:
                self.mode_label.config(text="当前模式：原始模式", fg="gray")
        except Exception:
            self.mode_label.config(text="当前模式：未知（读取配置失败）", fg="red")

    def lmstudio_running(self):
        return diagnose.ps("(Get-Process -Name 'LM Studio' -ErrorAction SilentlyContinue | Measure-Object).Count") not in ("", "0")

    def start_lmstudio(self):
        """Open LM Studio and wait up to 60 s for its local server on port 1234."""
        path = diagnose.locate_programs()["LM Studio 程序"]
        if not os.path.exists(path):
            messagebox.showerror("找不到 LM Studio", f"没有找到 LM Studio 程序：\n{path}")
            return False
        subprocess.Popen([path])
        for _ in range(60):
            if diagnose.get_json(diagnose.LMS + "/api/v1/models") is not None:
                return True
            self.status.config(text="等待 LM Studio 启动…", fg="gray")
            self.root.update()
            time.sleep(1)
        messagebox.showwarning("LM Studio 未就绪",
                               "LM Studio 已打开，但本地服务（端口 1234）没有启动。\n"
                               "请在 LM Studio 里启动 Local Server，然后重新点「本地模式」。")
        return False

    def codex_running(self):
        return diagnose.ps("(Get-Process -Name ChatGPT -ErrorAction SilentlyContinue | Measure-Object).Count") not in ("", "0")

    def countdown_confirm(self, seconds, text):
        """Show a countdown. Returns True to proceed (button or timeout), False if cancelled."""
        win = tk.Toplevel(self.root)
        win.title("即将关闭 Codex")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        label = tk.Label(win, text=text, font=("Microsoft YaHei UI", 10), padx=20, pady=16)
        label.pack()
        result = {"go": None}

        def finish(go):
            result["go"] = go
            win.destroy()

        row = tk.Frame(win)
        row.pack(pady=(0, 14))
        tk.Button(row, text="立即执行", width=10, command=lambda: finish(True)).pack(side="left", padx=8)
        tk.Button(row, text="取消", width=10, command=lambda: finish(False)).pack(side="left", padx=8)
        win.protocol("WM_DELETE_WINDOW", lambda: finish(False))

        def tick(n):
            if result["go"] is not None:
                return
            if n <= 0:
                finish(True)
                return
            label.config(text=f"{text}\n{n} 秒后自动执行")
            win.after(1000, lambda: tick(n - 1))

        tick(seconds)
        self.root.wait_window(win)
        return bool(result["go"])

    def close_codex(self):
        # Codex reads config.toml only at startup, so close it before relaunching.
        cmd = ("Get-Process -Name ChatGPT -ErrorAction SilentlyContinue | "
               "ForEach-Object { $_.CloseMainWindow() | Out-Null }; Start-Sleep -Seconds 5; "
               "Get-Process -Name ChatGPT -ErrorAction SilentlyContinue | Stop-Process -Force")
        subprocess.run(["powershell", "-NoProfile", "-Command", cmd], creationflags=NO_WINDOW)

    def launch_codex(self):
        subprocess.Popen(["explorer.exe", codex_target()])

    def start_proxy(self):
        self.stop_proxy()
        kill_old_proxies()
        self.proc = subprocess.Popen([sys.executable, "-I", PROXY_SCRIPT, "--proxy"], creationflags=NO_WINDOW)

    def stop_proxy(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None

    def on_proxy(self):
        lms_off = not self.lmstudio_running()
        codex_on = self.codex_running()
        notes = []
        notes.append("LM Studio 未运行，将自动启动。" if lms_off else "LM Studio 已在运行。")
        notes.append("Codex 正在运行，将关闭并重新打开。" if codex_on else "Codex 未运行，将启动。")
        if not self.countdown_confirm(10, "\n".join(notes) + "\n以加载本地模式。"):
            return
        if lms_off and not self.start_lmstudio():
            return
        try:
            if not with_permission_retry(set_proxy):
                return
            self.start_proxy()
            self.close_codex()
            self.launch_codex()
            self.status.config(text="代理配置已启用，代理运行中", fg="green")
            self.refresh_mode()
            self.root.after(8000, self.on_diagnose)
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def on_original(self):
        if self.codex_running() and not self.countdown_confirm(10, "即将关闭并重新打开 Codex，以加载原始模式配置。"):
            return
        try:
            self.stop_proxy()
            kill_old_proxies()
            if not with_permission_retry(set_original):
                return
            self.close_codex()
            self.launch_codex()
            self.status.config(text="原始配置，Codex 已启动", fg="gray")
            self.refresh_mode()
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def on_close(self):
        self.stop_proxy()
        kill_old_proxies()
        with_permission_retry(set_original)
        self.root.destroy()


import shutil

WINGET_CODEX = "winget install --id 9PLM9XGG6VKS --source msstore -e --accept-package-agreements --accept-source-agreements"
WINGET_LMS = "winget install --id ElementLabs.LMStudio -e --accept-package-agreements --accept-source-agreements"


def first_run_check():
    """Detect missing components, ask first, then install them with winget in a visible console."""
    found = diagnose.locate_programs()
    missing = []
    if found["Codex 安装位置"].startswith("未找到"):
        missing.append(("ChatGPT 桌面版（Codex）", WINGET_CODEX))
    if not os.path.exists(found["LM Studio 程序"]):
        missing.append(("LM Studio", WINGET_LMS))
    if not missing:
        return
    names = "、".join(n for n, _ in missing)
    if not shutil.which("winget"):
        messagebox.showwarning("缺少组件", f"未安装：{names}\n本机没有 winget，请手动安装。")
        return
    if not messagebox.askyesno("缺少组件", f"未安装：{names}\n是否自动安装？\n（会打开一个命令行窗口显示进度）"):
        return
    cmd = " & ".join(c for _, c in missing) + " & pause"
    subprocess.Popen(["cmd", "/c", cmd], creationflags=0x00000010)  # CREATE_NEW_CONSOLE


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    first_run_check()
    root.mainloop()
