# 追踪退款超时配置

准备 JDK 17、Maven、sh 和 unzip，在本目录执行 `sh run.sh`。脚本会清理本示例的 target 目录，先后构建三个 jar，每次覆盖前一个。示例仅打印配置，不发起退款。

在没有额外系统属性或外部配置时，六次启动的 timeout 依次为 5000、8000、5000、5000、3000、7000。只有第三次显式激活 Spring 的 prod。每次构建都直接读取 jar 内的 application.properties，末尾对照未被替换的源文件。

[案例正文](https://tedming9527.github.io/learning-progress/#/engineering/build-config)
