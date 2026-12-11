[README.md](https://github.com/user-attachments/files/36191243/README.md)
# ChatGPT 桌面版 & LM Studio 一键联网

一个 Windows 小工具，让 Codex（ChatGPT 桌面版）可以一键切换到本机 LM Studio 的本地模型，或切回官方云端。

## 解决的痛点# ChatGPT 桌面版 & LM Studio 一键联网

让 Codex（ChatGPT 桌面版）一键切换到本机 LM Studio 的本地模型，或切回官方云端。

## 无需配置

双击 EXE 即可使用。程序启动时会检查 Codex 和 LM Studio，缺少时可一键安装，不需要手动修改任何配置文件。

## 功能

- **本地模式**：一键切换到本地模型。LM Studio 未启动时自动打开，Codex 自动重启。
- **原始模式**：一键切回官方云端。
- **诊断**：检查连接和设置是否正常，并给出处理建议。
- **关闭**：恢复原始配置并退出程序。

## 解决的痛点：连不上

直接连接时常见的失败原因有三类：

1. **请求格式不兼容**：Codex 发出的请求 LM Studio 无法识别，会报错。程序内置的代理会把请求转换成 LM Studio 能接受的格式。
2. **LM Studio 没有运行**：程序会自动启动它，并等待服务就绪。
3. **配置文件写错**：程序自动写入正确的配置，并可通过"自动修复"修正。

## 下载

- 源代码：[gui.py](gui.py)、[diagnose.py](diagnose.py)、[convert.py](convert.py)、[launcher_template.py](launcher_template.py)
- 仓库地址：https://github.com/fzcaiyu/Chgpt-Codex-LMsiudio
- **Windows 版本（EXE）**：[ChatGPT 桌面版 & LM Studio 一键联网.exe](<ChatGPT 桌面版 & LM Studio 一键联网.exe>)，仅支持 Windows 10/11。在打开的页面点 **Download raw file** 即可下载，双击运行。

## 注意

- 本地模型在内存较小的电脑上回复较慢。
- 如果遇到长对话失败，请在 LM Studio 中把 Context Length 设为 20480，诊断功能会提示这一项。
- 小模型的工具调用能力有限。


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
