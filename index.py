"""从 Markdown 练习记录生成三份 GitHub 可读索引。仅依赖 Python 3.9+ 标准库。"""
import argparse
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote

HEADER = "| 能力 | 技术 | 本人表现 | 证据与边界 | 迁移来源 |"
LEVELS = {"听过讲解", "推演", "写过片段", "提示下实操", "独立实操", "独立验证"}


def observations(root):
    rows = {}
    for file in sorted((root / "evidence").glob("*/*.md")):
        key = file.stem
        day = date.fromisoformat(key[:10])
        lines = file.read_text(encoding="utf-8").splitlines()
        if key in rows or not lines[0].startswith("# ") or lines.count(HEADER) != 1:
            raise ValueError(f"{file} 需唯一文件名、标题和一张证据表")
        rows[key] = {}
        start = lines.index(HEADER)
        if lines[start + 1] != "| --- | --- | --- | --- | --- |":
            raise ValueError(f"{file} 表头分隔符有误")
        for line in lines[start + 2:]:
            if not line.strip():
                continue
            cells = [s.strip() for s in line.strip("|").split("|")]
            if not line.startswith("|") or len(cells) != 5 or not all(cells):
                raise ValueError(f"{file} 无效记录 {line}")
            skill, tech, result, _note, source = cells
            tags = tech.split("、")
            if skill in rows[key] or result not in LEVELS or "" in tags or len(tags) != len(set(tags)):
                raise ValueError(f"{file} 能力重复、表现或技术标签有误 {line}")
            rows[key][skill] = dict(day=day, key=key, project=file.parent.name, skill=skill,
                                    tech=tech, result=result, source=source,
                                    title=lines[0][2:], path=quote(file.relative_to(root).as_posix()))
        if not rows[key]:
            raise ValueError(f"{file} 缺少观察")
    for key, entry in rows.items():
        for skill, row in entry.items():
            source = row["source"]
            if source != "-":
                old = rows.get(source, {}).get(skill)
                if (not old or row["result"] != "独立验证" or row["project"] == old["project"]
                        or source >= key):
                    raise ValueError(f"{source} 必须对应另一项目中先前练过的同一能力，且本次需独立验证")
                row["source"] = f'跨项目迁移 · [原练习](../{old["path"]})'
            yield row


def render(root):
    data = sorted(observations(root), key=lambda row: row["key"], reverse=True)
    if not data:
        raise ValueError("未找到练习记录")
    for field, name, title in (("skill", "skills", "能力"), ("tech", "technologies", "技术"),
                               ("project", "projects", "项目")):
        groups = defaultdict(list)
        for row in data:
            for label in row[field].split("、") if field == "tech" else [row[field]]:
                groups[label].append(row)
        lines = [f"# 按{title}查看", "", "[接着学](../CURRENT.md) · [查看说明](../README.md)",
                 "", "按练习生成，点击练习查看本人做过的步骤与证据。横线表示没有登记跨项目验证。"]
        if field == "skill":
            projects = sorted({item["project"] for item in data})
            lines.extend(["", "## 能力与项目对照", "",
                          "每格按练习顺序列出本人表现。空白表示暂无记录，不等于不会。", "",
                          "| 能力 | " + " | ".join(projects) + " |",
                          "| " + " | ".join(["---"] * (1 + len(projects))) + " |"])
            for skill, items in sorted(groups.items()):
                history = defaultdict(list)
                for item in reversed(items):
                    history[item["project"]].append(f'[{item["result"]}](../{item["path"]})')
                cells = [" → ".join(history[p]) for p in projects]
                lines.append("| " + " | ".join([skill] + cells) + " |")
        columns = [("project", "项目"), ("skill", "能力"), ("tech", "技术")]
        other = [(key, label) for key, label in columns if key != field]
        for label, items in sorted(groups.items()):
            headers = ["日期", "练习"] + [v for _, v in other] + ["本人表现", "跨项目验证"]
            lines.extend(["", f"## {label}", "", "| " + " | ".join(headers) + " |",
                          "| " + " | ".join(["---"] * len(headers)) + " |"])
            for row in items:
                link = f'[{row["title"]}](../{row["path"]})'
                cells = [str(row["day"]), link] + [row[key] for key, _ in other]
                lines.append("| " + " | ".join(cells + [row["result"], row["source"]]) + " |")
        yield root / "views" / f"{name}.md", "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只核对索引，不改文件")
    args = parser.parse_args()
    for file, content in render(Path(__file__).resolve().parent):
        if args.check:
            if not file.exists() or file.read_text(encoding="utf-8") != content:
                raise SystemExit(f"索引不同步，请运行 python3 index.py 更新 {file.name}")
        else:
            file.parent.mkdir(exist_ok=True)
            file.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
