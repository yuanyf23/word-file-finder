#!/usr/bin/env python3
"""发行包校验工具 / Release artifact verifier.

用途：下载 Releases 里的 exe 后，核对文件是否与官方清单 `manifest.json` 一致
（大小 + SHA256），避免拿到被中间人替换或不完整的文件。

用法：
    python tools/verify_release.py Word文件查找器.exe
    python tools/verify_release.py dist/*.exe --manifest manifest.json
    python tools/verify_release.py --list

退出码：0 全部通过；1 有不一致或文件缺失；2 参数/清单错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

CHUNK = 1024 * 1024
DEFAULT_MANIFEST = Path(__file__).resolve().parent.parent / "manifest.json"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"[!] 找不到清单文件：{path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"[!] 清单不是合法 JSON：{exc}")
    if "releases" not in data:
        raise SystemExit("[!] 清单缺少 releases 字段")
    return data


def index_by_file(manifest: dict) -> dict[str, dict]:
    """按发行文件名建索引；同时登记构建时的原始文件名作为别名。

    发行包统一改成 ASCII 文件名（word-file-finder-v1.1.0.exe），但构建产物
    本身叫 Word文件查找器.exe。用户手里可能是任一个名字，两个都要能校验。
    """
    index: dict[str, dict] = {}
    for entry in manifest["releases"]:
        index[entry["file"]] = entry
        alias = entry.get("source_name")
        if alias:
            index[alias] = entry
    return index


def format_size(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} GB"


def verify_one(path: Path, known: dict[str, dict]) -> tuple[bool, str]:
    entry = known.get(path.name)
    if entry is None:
        return False, f"清单里没有 {path.name}，无法校验"

    size = path.stat().st_size
    actual = sha256_of(path)

    problems = []
    if size != entry["size"]:
        problems.append(f"大小不符：实际 {size} / 预期 {entry['size']}（{format_size(size)} vs {format_size(entry['size'])}）")
    if actual.lower() != entry["sha256"].lower():
        problems.append(f"SHA256 不符：实际 {actual}")

    if problems:
        return False, "；".join(problems)
    return True, f"OK  v{entry.get('version', '?')}  {format_size(size)}"


def force_utf8_stdout() -> None:
    """把 stdout/stderr 切到 UTF-8。

    Windows 控制台的默认编码是本地代码页（cp936 / cp1252），直接打印中文会抛
    UnicodeEncodeError。GitHub Actions 的 Windows runner 正是这个情况：日志通道
    收 UTF-8，但进程 stdout 仍是 cp1252，于是 `--list` 连表头都打不出来。
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):  # 被重定向到不支持 reconfigure 的流
                pass


def main(argv: list[str] | None = None) -> int:
    force_utf8_stdout()
    parser = argparse.ArgumentParser(description="校验 Word 文件查找器发行包")
    parser.add_argument("files", nargs="*", help="要校验的 exe 路径（可多个）")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="清单路径，默认仓库根目录 manifest.json")
    parser.add_argument("--list", action="store_true", help="只打印清单内容，不校验")
    parser.add_argument("--quiet", action="store_true", help="只输出结论行")
    args = parser.parse_args(argv)

    manifest = load_manifest(Path(args.manifest))
    known = index_by_file(manifest)

    if args.list:
        print(f"{'版本':<10}{'文件':<28}{'大小':>10}  SHA256")
        for entry in manifest["releases"]:
            size = format_size(entry["size"]) if entry.get("size") else "-"
            print(f"{entry.get('version', '?'):<10}{entry['file']:<28}{size:>10}  {entry['sha256'][:16]}…")
        return 0

    if not args.files:
        parser.print_help()
        return 2

    failures = 0
    for raw in args.files:
        path = Path(raw)
        if not path.is_file():
            print(f"[!] {raw} 不存在或不是文件")
            failures += 1
            continue
        ok, detail = verify_one(path, known)
        mark = "✅" if ok else "❌"
        if args.quiet:
            print(f"{mark} {path.name}")
        else:
            print(f"{mark} {path.name}\n    {detail}")
        if not ok:
            failures += 1

    if failures:
        print(f"\n{failures} 个文件校验未通过，请重新下载。")
        return 1
    print("\n全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
