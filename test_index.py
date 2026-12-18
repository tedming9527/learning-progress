import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

from index import HEADER, render


class ProgressTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.add("甲", "2026-01-01-a", "| 条件更新 | SQL、MySQL | 推演 | 提出方案 | - |")

    def add(self, project, key, rows):
        path = self.root / "evidence" / project / (key + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {key}\n\n{HEADER}\n| --- | --- | --- | --- | --- |\n{rows}\n",
                        encoding="utf-8")

    def views(self):
        return {file.stem: text for file, text in render(self.root)}

    def test_cross_project_same_skill_different_technologies(self):
        self.add("乙", "2026-01-02-b",
                 "| 条件更新 | PostgreSQL | 独立验证 | 本人复测 | 2026-01-01-a |\n"
                 "| 回滚边界 | Spring | 听过讲解 | 未实操 | - |")
        views = self.views()
        self.assertEqual(views["skills"].count("## 条件更新"), 1)
        self.assertEqual(views["skills"].count("跨项目迁移"), 1)
        matrix = next(line for line in views["skills"].splitlines() if line.startswith("| 条件更新 |"))
        self.assertIn("[推演]", matrix)
        self.assertIn("[独立验证]", matrix)
        self.assertIn("## PostgreSQL", views["technologies"])
        self.assertIn("## MySQL", views["technologies"])
        self.assertIn("## 乙", views["projects"])
        self.assertIn("听过讲解", views["projects"])

    def test_practice_is_not_automatically_transfer(self):
        self.add("乙", "2026-01-02-b", "| 条件更新 | SQL | 独立验证 | 本人复测 | - |")
        self.assertNotIn("跨项目迁移", self.views()["skills"])

    def test_reject_invalid_transfer(self):
        for project, skill, level, source in [
            ("甲", "条件更新", "独立验证", "2026-01-01-a"),
            ("乙", "回滚边界", "独立验证", "2026-01-01-a"),
            ("乙", "条件更新", "提示下实操", "2026-01-01-a"),
            ("乙", "条件更新", "独立验证", "missing"),
        ]:
            with self.subTest(project=project, skill=skill, level=level, source=source):
                self.add(project, "2026-01-02-b", f"| {skill} | SQL | {level} | 记录 | {source} |")
                with self.assertRaisesRegex(ValueError, "独立验证"):
                    self.views()
                (self.root / "evidence" / project / "2026-01-02-b.md").unlink()

    def test_duplicate_evidence(self):
        self.add("乙", "2026-01-01-a", "| 条件更新 | SQL | 独立验证 | 结果 | - |")
        with self.assertRaises(ValueError):
            self.views()

    def test_portable_links_and_resume_questions(self):
        root = Path(__file__).resolve().parent
        for doc in root.rglob("*.md"):
            text = doc.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if not link.startswith("https://"):
                    target = (doc.parent / unquote(link)).resolve()
                    self.assertTrue(target.is_relative_to(root) and target.exists(), (doc, link))
            if doc.parent.name == "tracks":
                self.assertEqual(text.count("## 下一题"), 1)
                self.assertEqual(text.split("## 下一题")[1].count("？"), 1)
