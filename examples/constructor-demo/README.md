# 观察 Spring 构造参数和字段注入

使用 JDK 17 和 Maven，在本目录运行。示例只打印结果，不连接支付系统。

```bash
mvn -q package -DskipTests
java -jar target/app.jar --refund.timeout=5000
```

前 3 行在 Spring 启动前打印注解信息。构造方法打印 5000、null，初始化回调打印 5000、5000，最后验证注入的支付服务与容器中取出的对象相同。

下面两条分别执行，预期均启动失败。第一条通过 missing 配置禁用支付服务注册，第二条让 Integer 参数转换失败。两次都不会进入退款服务的构造方法。

```bash
java -jar target/app.jar --spring.profiles.active=missing
java -jar target/app.jar --refund.timeout=abc
```
