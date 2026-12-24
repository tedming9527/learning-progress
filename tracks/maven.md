# Maven 依赖管理

从 POM 声明出发，经过依赖解析和版本选择形成依赖树，再与实际打包内容对照。[此前的命令行属性练习](../evidence/Spring练习项目/2026-12-01-maven.md)保留了有提示操作的结果。

**本轮目标**　先区分构建与启动时的属性，再练习 Maven 配置文件与打包参数的优先级，保留 P1 独立实操。P0 有理论复习记录，P2 的插件管理和多模块版本联动留到后面。

[本次版本预测](../evidence/Spring练习项目/2026-12-22-01-maven.md)

导师以 effective-pom 演示同名属性怎样影响 finalName，尚未由本人验证。

本人反馈对 Spring 与 Maven 配置的理解加深。已通过[构建与启动案例](../docs/engineering/build-config.md)串联两阶段。三次构建、六次启动由导师验证，尚无本人独立操作记录。

进入依赖冲突排查。本人暂未想起依赖树命令，已提示 mvn dependency:tree -Dverbose，尚未实操。

[读取冲突输出](../evidence/Spring练习项目/2026-12-23-01-tree.md)

## 下一题

B 和 A 分别传递引入 9.6.0 和 9.7.0，当前项目在 dependencyManagement 管理同一驱动为 9.5.0，最终解析出的驱动版本是多少？
