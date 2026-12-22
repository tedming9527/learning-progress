# Spring Boot 配置文件查找实验

用 JDK 17、Maven 和 POSIX shell 在本目录运行 `sh run.sh`。同一个 jar 启动六次，每次打印退款超时、重试次数和本例加载的配置文件，随后退出。示例不访问支付系统。

在没有额外环境变量或外部配置干扰时，六组结果依次为 3000 / 3、10000 / 3、5000 / 3、9000 / 2、8000 / 3、8000 / null。来源按优先级从高到低打印。若与预期不符，先检查终端的 SPRING_*、REFUND_* 环境变量和工作目录中的 config 目录。

[阅读图解与排查案例](https://tedming9527.github.io/learning-progress/#/engineering/config-files)
