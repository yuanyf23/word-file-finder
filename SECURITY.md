# 安全策略

## 支持范围

只有最新发行版（见 [Releases](../../releases)）接受安全修复。旧版本请先升级再复现。

## 报告方式

请**不要**开公开 Issue。用 GitHub 的私有漏洞报告：

👉 https://github.com/yuanyf23/word-file-finder/security/advisories/new

报告里请包含：版本、Windows 版本、复现步骤、影响判断（能否导致任意文件打印 / 命令执行 / 数据外发）。

## 这个程序会碰到的敏感面

明确一下威胁模型，便于判断什么是真问题：

| 面 | 说明 |
| --- | --- |
| 文件系统 | 只读取用户选定目录下的 `.doc` / `.docx`，不写文件（导出 txt 除外，由用户指定路径） |
| COM 调用 | 通过 `win32com` 调 Word / WPS 打开文档并打印，打开的文档会以只读方式处理 |
| 网络 | 程序本身不联网；网络只发生在你下载发行包的时候 |
| 发行包 | 每一版都登记了大小与 SHA256（见 [`manifest.json`](../../blob/main/manifest.json)），可用 `tools/verify_release.py` 校验 |

因此以下都不算本项目的漏洞：需要你先手工把恶意文档放进待打印目录、再依赖 Word 自身漏洞触发的情况（那是 Office 的问题）；以及你已经允许的杀毒软件误报。

## 供应链

构建产物由 PyInstaller 从本仓库 `main` 分支打包，打包脚本见 [`scripts/package_release.ps1`](../../blob/main/scripts/package_release.ps1)。第三方依赖只有 Python 标准库与 `pywin32`。
