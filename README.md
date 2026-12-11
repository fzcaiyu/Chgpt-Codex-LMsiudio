# ChatGPT 桌面版 & LM Studio 一键联网

一个 Windows 小工具，让 Codex（ChatGPT 桌面版）可以一键切换到本机 LM Studio 的本地模型，或切回官方云端。

## 解决的痛点

- **Codex 连不上 LM Studio**：Codex 发送的请求格式和 LM Studio 不兼容，直接连接会报错。本工具用一个本地代理转换格式。
- **手动改配置麻烦**：切换模式需要手动编辑 `config.toml`。现在点一个按钮即可。
- **切换后要重启 Codex**：工具会先倒计时提示，再自动关闭并重新打开 Codex。
- **报错难看懂**：内置诊断和错误排查，能指出问题原因和处理办法。
- **依赖要自己装**：启动时检测 Codex 和 LM Studio，缺少时可以自动安装。

## 使用

双击 `ChatGPT 桌面版 & LM Studio 一键联网.exe`。详细按钮说明见程序内的诊断和错误排查功能。

## 注意

- 本地模型在内存较小的电脑上回复较慢，需要在 LM Studio 中把 Context Length 设为 20480，Max Concurrent Predictions 设为 1。
- 本地小模型的工具调用能力有限。

## 下载

- 程序（EXE）：[ChatGPT 桌面版 & LM Studio 一键联网.exe](<ChatGPT 桌面版 & LM Studio 一键联网.exe>)，在打开的页面点 **Download raw file** 即可下载。
- 源代码：[gui.py](gui.py)、[diagnose.py](diagnose.py)、[convert.py](convert.py)、[launcher_template.py](launcher_template.py)
- 仓库地址：https://github.com/fzcaiyu/Chgpt-Codex-LMsiudio
