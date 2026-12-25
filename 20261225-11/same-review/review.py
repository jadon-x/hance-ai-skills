"""Two-way local review handoff. Read only named project files. Python 3.9+."""
import argparse
import hashlib
import json
import sys
from pathlib import Path, PureWindowsPath

KEYS = ("change", "action", "expect", "edge")


def selected(files):
    if not files or len(set(files)) != len(files):
        raise ValueError("文件名为空或重复")
    out = {}
    for name in files:
        parts = name.split("/")
        if (PureWindowsPath(name).drive or "\\" in name or ":" in name or
                not name.isprintable() or any(p in ("", ".", "..") for p in parts)):
            raise ValueError("只接受项目内普通相对路径")
        cur = Path.cwd()
        for part in parts:
            cur = cur / part
            if cur.is_symlink() or (hasattr(cur, 'is_junction') and cur.is_junction()):
                raise ValueError("不用链接文件")
        if not cur.resolve().is_relative_to(Path.cwd().resolve()) or not cur.is_file():
            raise ValueError("未找到普通文件 " + name)
        digest = hashlib.sha256()
        with cur.open("rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                digest.update(block)
        out[name] = digest.hexdigest()
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_subparsers(dest="mode", required=True)
    for mode in ("make", "check"):
        sub = modes.add_parser(mode)
        sub.add_argument("note", type=Path)
        if mode == "make":
            for key in KEYS:
                sub.add_argument("--" + key, required=True)
        sub.add_argument("files", nargs="+")
    a = p.parse_args()
    if a.mode == "make":
        doc = {k: getattr(a, k).strip() for k in KEYS}
        if not all(doc.values()):
            raise ValueError("缺少任务内容")
        doc["files"] = selected(a.files)
        with a.note.open("x", encoding="utf8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        print("已生成交接单，只记录所列文件的摘要与任务说明。")
        return 0
    if not a.note.is_file() or a.note.stat().st_size > 1024 * 1024:
        raise ValueError("交接单缺失或过大")
    obj = json.loads(a.note.read_text(encoding="utf8"))
    if (not isinstance(obj, dict) or set(obj) != set(KEYS) | {"files"}
        or not all(isinstance(obj[k], str) and obj[k].strip() for k in KEYS)
        or not isinstance(obj["files"], dict) or not obj["files"]):
        raise ValueError("交接单格式不完整")
    if set(a.files) != set(obj["files"]):
        raise ValueError("交接单与本次允许核对的文件清单不同")
    actual = selected(a.files)
    changed = [name for name in actual if actual[name] != obj["files"][name]]
    if changed:
        print("先暂停。内容不同的文件有 " + "、".join(changed))
        return 1
    print("列出的文件一致。下一步，实际操作并核对结果。")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RecursionError) as exc:
        print("无法核对，先暂停。", exc, file=sys.stderr)
        sys.exit(2)
