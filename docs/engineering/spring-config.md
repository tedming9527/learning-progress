# 010 · 同一个订单服务，四个端口谁生效？

> 越通用的配置，越适合作为默认值；越具体的配置，越应该有机会覆盖默认值。

开发把订单服务打成了一个 jar。测试环境要换端口，排查问题时又想临时起一个实例。能不能只打一次包，启动时再决定用哪个端口？

## 同一个 jar，启动四次

**① 本地开发，开箱就能跑。** 在包内的 `application.properties` 写下 `server.port=6060`。同事拉下项目，无须先配环境变量。

```bash
java -jar app.jar
```

**② 部署测试环境，不想重新打包。** 部署平台给进程提供环境变量。下面在终端用一行命令模拟，变量只传给这次启动的进程。Spring 能把 `SERVER_PORT` 对应到 `server.port`。

```bash
SERVER_PORT=8080 java -jar app.jar
```

**③ 另起一个实例，保留原来的环境设置。** 假设启动脚本已经传入 8080，你想临时用 9090。Java 启动器支持用 `-D` 设置当前 JVM 的系统属性。它写在 `-jar` 前面。

```bash
SERVER_PORT=8080 java -Dserver.port=9090 -jar app.jar
```

**④ 启动脚本已经固定了 JVM 参数，只能在 jar 名后追加参数。** 你还有一次指定端口的机会。追加的内容进入 `main(String[] args)`，由 `SpringApplication.run` 解析。

```bash
SERVER_PORT=8080 java -Dserver.port=9090 -jar app.jar --server.port=7070
```

<details><summary>四个值都在，最后监听哪个端口？</summary><p>7070。把最后的应用参数删掉，9090 就会生效。环境变量仍然是 8080，包里的文件仍然写着 6060。</p></details>

## 记住这个判断，再看它的边界

当时的追问是「变量的优先级以启动部署为主是吧，越接近启动部署的地方优先级越高？」

> 越接近部署和启动时明确指定的配置，通常优先级越高。具体到同一次启动，还要看 Spring Boot 给各个来源排的顺序。

这个记法能解释为什么部署时可以覆盖包内默认值。它也有边界。上面最后一条命令里的环境变量、JVM 属性、应用参数都是同一个人在同一次启动中传入的，光看时间分不出先后。

只看这四种来源，Spring Boot 默认按下图的顺序为**每一个配置项**找值。找到端口以后，仍然可以从文件里读取其他配置。

```text
查询 server.port
  ↓
应用参数       7070  ← 命中就用它
  ↓ 没提供
JVM 系统属性   9090
  ↓ 没提供
环境变量       8080
  ↓ 没提供
配置文件       6060
```

Java 提供了系统属性和传递参数的机制。Spring Boot 决定如何排列各个来源。优先级由来源决定，跟谁执行命令、什么时候修改文件无关。完整顺序见 [Spring Boot 外部配置文档](https://docs.spring.io/spring-boot/reference/features/external-config.html)。

## 验证一下，其他值还在吗？

在 Spring Boot 启动类里加入这个 Bean。Spring 启动时准备好配置环境，再把它注入方法参数。这里的 `env` 是普通形参名，改成 `config` 也可以。

```java
@Bean
ApplicationRunner showPort(Environment env,
        ServletWebServerApplicationContext context) {
    return args -> {
        System.out.println(System.getenv("SERVER_PORT"));
        System.out.println(System.getProperty("server.port"));
        System.out.println(args.getOptionValues("server.port"));
        System.out.println(env.getProperty("server.port"));
        System.out.println(context.getWebServer().getPort());
    };
}
```

用 Spring Boot 3.5.16 实测，同一个 jar 每次打印结果后关闭。

| 启动时逐次增加来源 | Spring 取值 | 实际监听 |
| --- | --- | --- |
| 仅配置文件 | 6060 | 6060 |
| 加环境变量 | 8080 | 8080 |
| 再加 JVM 属性 | 9090 | 9090 |
| 再加应用参数 | 7070 | 7070 |

第四次依次打印了 `8080`、`9090`、`[7070]`、`7070`、`7070`。如果只查 JVM 系统属性，就会以为服务在 9090，排查时很容易连错端口。

> 配置覆盖只影响 Spring 最终选择哪个值，各个来源的原始数据依然存在。

[查看完整 Maven 示例与四次启动脚本](https://github.com/tedming9527/learning-progress/tree/main/examples/port-demo)

## 换个条件，退款超时时间会怎样？

文件里写着 `refund.timeout=3000`，部署时设置了 `REFUND_TIMEOUT=5000`。运维删掉这个环境变量并重启，其他来源都没有设置该项。

<details><summary>System.getenv 和 env.getProperty 还会读到相同的值吗？</summary><p>System.getenv("REFUND_TIMEOUT") 返回 null。env.getProperty("refund.timeout") 继续查配置文件，返回字符串 "3000"。直接读取环境变量的代码会错过项目里准备好的默认值。</p></details>

<!-- date 2026-12-22 -->
