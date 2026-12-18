# 我的学习进度

[后端手记 · 打开网页](https://tedming9527.github.io/learning-progress/) · [语录索引](https://tedming9527.github.io/learning-progress/#/quotes) · [时间归档](https://tedming9527.github.io/learning-progress/#/archive)

[继续上次的课](CURRENT.md) · [能力与项目对照](views/skills.md) · [按技术看](views/technologies.md) · [按项目看](views/projects.md) · [学习路线](ROADMAP.md)

**从不同项目练同一项能力，保留每次自己做到了哪一步。**

想知道 SQL 在哪些项目里用过，查[技术索引](views/technologies.md)。想知道换一种技术后还能不能处理并发，查[能力索引](views/skills.md)。想复盘一次业务需求，查[项目索引](views/projects.md)。三份索引都从同一批[练习记录](evidence/)生成。

## 换电脑后

这个仓库公开可读，写入使用个人账号。第一次可以用 `gh repo clone tedming9527/learning-progress`，已有本地副本时先确认工作区状态，再用 `git pull --ff-only` 同步。也可以直接在 GitHub 阅读。

把下面一句话发给能读取本仓库的助手。

> 读 AGENTS.md 和 CURRENT.md，按当前课程的断点继续。先交代完整业务链和本轮目标，只问我尚未回答的那一题。

指定课程时可以直接说「继续 Maven」。指定项目时可以说「在这个新项目里，考一下之前练过的并发控制」。不需要把旧聊天搬过来。

## 三种查看方式如何关联

| 要回答的问题 | 记录方式 |
| --- | --- |
| 在哪里练的 | 每次练习属于一个项目。一个项目可以包含多个业务场景。 |
| 要学会解决什么 | 每条观察指向一个具体能力，例如后端 / 并发控制 / 条件更新。同一能力可以在多个项目、不同技术下反复练习。 |
| 使用了什么技术 | 技术跟着每条观察记录。同一次讨论中 MySQL 的实践和 Spring 的讲解可以有不同结果。 |
| 能否独立迁移 | 在另一项目未见过的场景中，自己完成并验证，再指向原练习。只看过讲解、改过答案、重复做过同一道题都单独保留。 |

例如，库存扣减和支付防重都用条件更新。换需求可以复查思路，独立实验可以验证实现，换到另一个项目才能再验证跨项目迁移。不同能力分别判断，不按次数算分。

## 维护入口

- [学习背景](PROFILE.md) 只放长期偏好。[路线](ROADMAP.md) 说明学什么及怎样验收。
- [当前课程](CURRENT.md) 只负责导航，每门课有独立的下一题。换课不清空其他断点。
- [记录方法](AGENTS.md) 说明如何保存证据、更新索引和核对同步状态。GitHub 上直接阅读不需要安装脚本或服务。

## 网页与分类归档

GitHub Pages 从 main 的 docs 目录发布。站点使用 Docsify 4.13.1，静态资源和许可证保存在 docs/vendor，样式移除了外部字体依赖。网页收录整理过的案例，练习记录在本仓库单独阅读。

在 docs 下的分类目录新增 Markdown。首行使用「# 编号 · 标题」，第一条引用为语录，文末按已有文章写日期注释。新增分类时同步更新 build_notes.py 的分类表。执行 `python3 build_notes.py` 生成首页、目录、语录、搜索和归档，再用 `python3 build_notes.py --check` 核对。预览可在仓库根目录执行 `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`。
