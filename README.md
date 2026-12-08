# Word 文件查找器

> 一个 Windows 桌面工具：在指定文件夹里递归查找 Word 文档，勾选后批量送打印机。
> 界面用 tkinter 手写，打印走 Word / WPS 的 COM 接口，不依赖 Office 宏或第三方打印驱动。

[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D4)](#运行环境)
[![Python](https://img.shields.io/badge/python-3.12-3776AB)](#技术栈)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/yuanyf23/word-file-finder/actions/workflows/ci.yml/badge.svg)](https://github.com/yuanyf23/word-file-finder/actions/workflows/ci.yml)

---

## 这是什么

日常办公里最难的不是"打印一份文档"，而是"把这堆散在十几个子文件夹里的 Word 挑出来、按顺序打出去"。
资源管理器不支持按类型批量打印，Word 的"打开 → 打印 → 关掉"循环在文件超过二三十份时会非常难受。

这个工具把这件事压缩成三步：**选文件夹 → 勾选文件 → 点打印**。

它解决的是批量打印里那些真正会卡住人的细节：

- 子文件夹一层层翻，靠人眼找 `.doc` / `.docx`；
- 打印到一半弹出"文件正被占用/已损坏/有密码"，整批任务中断；
- 中途发现打错了，想停下来但程序已经把后面的全发出去了；
- 想知道"到底哪几份没打出来"，只能一份份回查。

## 功能

| 能力 | 说明 |
| --- | --- |
| 递归扫描 | 指定文件夹，可勾选"包含子文件夹"，递归找出所有 `.doc` / `.docx` |
| 结果表格 | 文件名、大小、修改时间、所在位置四列，可按列排序 |
| 大号勾选框 | 列表最左侧自绘 20px 复选框，点选比小方框舒服得多 |
| 全选 / 全不选 | 一键切换整批状态，状态栏实时显示"共 N 个文件，已勾选 M 个" |
| 复制路径 / 导出列表 | 选中项路径一键进剪贴板；整份结果可导出为 `word文件列表.txt` |
| 打印机选择 | 下拉列出系统所有打印机，自动选中默认打印机；可设置份数 |
| 后台批量打印 | 逐个文件调用 Word/WPS 打印，界面不冻结，带进度与当前文件名 |
| 可中断 | 点"停止"后**当前文件打完即停**，不会把剩余队列全部发出去 |
| 多引擎降级 | 优先 Microsoft Word，不可用时回退 WPS Office，自动挑可用的那个 |
| 错误翻译 | 把 COM 异常翻译成人话：不存在 / 被占用 / 有密码 / 无权限 / 已损坏 / 格式不支持 |
| 失败清单 | 结束后给出成功/失败统计，失败项可一键复制全部原因 |

## 界面

```
┌──────────────────────────────────────────────────────────────┐
│ 文件夹 [D:\合同\2026                      ] [浏览...]        │
│ ☑ 包含子文件夹                            [查找]             │
├──────────────────────────────────────────────────────────────┤
│ ☑ │ 文件名            │ 大小     │ 修改时间    │ 所在位置    │
│ ☑ │ 采购合同-A.docx   │ 128 KB   │ 10-21 09:12 │ D:\合同\... │
│ ☐ │ 采购合同-B.docx   │ 96 KB    │ 10-21 09:15 │ D:\合同\... │
├──────────────────────────────────────────────────────────────┤
│ 共找到 37 个 Word 文件，已勾选 12 个                          │
│ 打印机 [HP LaserJet M404 ▾]  份数 [1]                        │
│ [全选] [全不选] [复制路径] [导出列表...] [打印选中文件] [停止]│
└──────────────────────────────────────────────────────────────┘
```

## 使用

1. 下载 [Releases](../../releases) 里的 exe，双击运行，无需安装、无需 Python 环境。
2. 点「浏览...」选择要扫描的文件夹；需要连子目录一起找就勾上「包含子文件夹」。
3. 点「查找」，等待扫描完成后在列表里勾选要打印的文件。
4. 选择打印机、设置份数，点「打印选中文件」。
5. 打印期间不要手动关闭 Word 窗口；需要中止就点「停止」，当前这份打完后队列即停。

详细步骤见 [docs/使用说明.md](docs/使用说明.md)，问题排查见 [docs/常见问题.md](docs/常见问题.md)。

## 运行环境

- Windows 10 / 11（依赖 Word 或 WPS 的 COM 接口，仅 Windows 可用）
- 已安装 Microsoft Word 或 WPS Office 之一（打印引擎二选一即可）
- 打印机驱动正常（程序只负责把任务交给系统打印队列）

发行版为 PyInstaller 单文件打包，已内置 Python 3.12 运行时与 tkinter，**目标机器不需要装 Python**。

## 技术栈

- Python 3.12 + tkinter（标准库 GUI，无第三方界面框架）
- `pywin32`：`win32com.client` 调用 Word/WPS 的 COM 自动化
- `win32print`：枚举系统打印机与默认打印机
- PyInstaller：单文件打包分发

实现上有几处值得说明的取舍：

- **路径规范化**：Word 的 COM 接口对正/反斜杠混用的路径不友好，入参统一走一次分隔符归一化。
- **打印参数逐级降级**：不同 Office 版本的 `PrintOut` 支持的命名参数不一致，按 `Copies`→默认值逐级回退，避免一份文档失败拖垮整批。
- **引擎探测**：启动时按 `Word.Application` → `KWps.Application` 顺序探测，拿到第一个可用实例后缓存复用，而不是每个文件重新起进程。
- **异常翻译层**：把 `pywintypes.com_error` 的 HRESULT 映射为分类错误，用户看到的是"文件正被其他程序占用"而不是 `0x800A1xxx`。

## 版本

| 版本 | 发行文件 | 说明 |
| --- | --- | --- |
| v1.1.0 | `word-file-finder-v1.1.0.exe` | 当前版本，界面与提示文案收敛，错误分类细化 |
| v1.0.0 | `word-file-finder-v1.0.0.exe` | 首版（构建名 `批量打印软件.exe`），功能已完整 |

变更明细见 [CHANGELOG.md](CHANGELOG.md)。

## 仓库内容

```
word-file-finder/
├── README.md
├── CHANGELOG.md
├── manifest.json              # 发行包清单：版本 / 大小 / SHA256
├── docs/
│   ├── 使用说明.md
│   └── 常见问题.md
├── tools/
│   └── verify_release.py      # 发行包校验工具（下载后核对完整性）
├── scripts/
│   └── package_release.ps1    # 发版打包：登记产物 → 出 dist/v<版本>/
├── tests/
│   └── test_verify_release.py # 校验工具的单测（CI 跑）
└── .github/workflows/ci.yml   # Linux/Windows × Python 3.9/3.12 矩阵
```

> 业务源码不公开：本项目以**单文件 exe 分发**，仓库承载的是文档、发行清单与校验/打包工具链。
> 校验工具与打包脚本是真实可用的代码，CI 会跑它们的测试。

## 校验发行包

从 Releases 下载 exe 后，建议核对一遍再运行（防中间人替换、防下载不完整）：

```bash
python tools/verify_release.py word-file-finder-v1.1.0.exe
# ✅ word-file-finder-v1.1.0.exe
#     OK  v1.1.0  17.8 MB

python tools/verify_release.py --list        # 查看清单里登记了哪些版本
```

工具会比对**文件大小 + SHA256**，任一不符即返回非零退出码并指出差在哪。清单见 [`manifest.json`](manifest.json)。

> 发行包统一用 ASCII 文件名（`word-file-finder-v1.1.0.exe`），清单里同时记录了构建时的原始文件名
> （`Word文件查找器.exe`），两个名字都能校验通过。

## 发版

```powershell
pwsh ./scripts/package_release.ps1 -Exe "D:\build\Word文件查找器.exe" -Version 1.1.1
```

脚本会算 SHA256、更新 `manifest.json`、生成 `dist/v1.1.1/`（含 exe、`SHA256SUMS.txt`、`RELEASE_NOTES.md` 骨架），
把目录里的 exe 拖进 GitHub Release Assets 即可。

## 已知限制

- 只索引 `.doc` / `.docx`，不处理 `.docm` / `.rtf` / `.pdf`（见 [Issues](../../issues)）。
- 扫描是单线程同步遍历，文件量上万时首次扫描会有可感知的等待。
- 打印顺序即为列表顺序，暂不支持自定义排序后按新顺序打印。

## 许可

本项目（文档、工具脚本与发行程序）以 [MIT License](LICENSE) 发布。

## 反馈

- 提 Bug / 需求：新建 [Issue](../../issues)，附上 Windows 版本、Office 版本、复现步骤；
- 改文档：直接提 PR，`docs/` 下的内容欢迎补充真实踩坑记录。
