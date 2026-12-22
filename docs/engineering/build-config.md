# 013 · 从 Maven 到 Spring Boot：打包写入 5000，启动为什么读到 8000？

> 越接近本次命令和部署环境的配置，优先级通常越高。项目配置和类上引入的默认配置，优先级通常较低。

你解压了订单服务的 jar，确认退款超时写着 5000 毫秒。可服务启动后，`@Value` 打印的偏偏是 8000。运维说这两次部署用的是同一份 jar。三个观察能同时成立吗？

## 同一个配置写了好几处，先看哪里？

记住这个顺序背后的原因。公共组件给出通用默认值，项目按业务需要调整，部署环境再按机器或环境调整。临时排查问题时，还能用一条启动命令只改变这一次运行。

**Spring Boot 启动时**，假设同一个退款超时出现在以下五处。只看这几种来源，按默认优先级从高到低查找。

```text
高  应用命令行参数       --refund.timeout=9000
 ↓  JVM 系统属性        -Drefund.timeout=8500
 ↓  部署环境变量         REFUND_TIMEOUT=8000
 ↓  项目配置文件         application.yml → 5000
低  配置类引入的文件     @PropertySource → 3000
```

<details><summary>去掉命令行参数和 JVM 属性后，改了项目配置却仍读到 8000，先查哪里？</summary><p>先查进程拿到的 REFUND_TIMEOUT。只要它仍是 8000，改项目配置就不会改变这个值。撤掉环境变量后才会读到 5000。项目也没配这项时，才轮到配置类引入的 3000。</p></details>

这里的「类配置」特指配置类用 `@PropertySource` 加载的文件。`@Value` 负责取值，写在类的字段上也照样能读到最高优先级的 9000。两个启动参数可以同时传入，具体顺序由 Spring Boot 规定。

**Maven 构建时**也可以用这条经验帮助记忆。以下是第一个实验里，同一个 POM 属性在各组配置都已激活时的顺序。

```text
高  本次构建命令         mvn -Dmysql.version=…
 ↓  构建环境配置         settings.xml 的 team
 ↓  项目环境配置         pom.xml 的 test
低  项目默认配置         pom.xml 的 properties
```

这两张图要分开看。Maven 的 `-D` 即使在构建时胜出，写进 jar 后，这个值在 Spring Boot 启动时也只占「项目配置文件」那一层。部署环境仍然可以覆盖它。

> 构建阶段决定程序包含什么，运行阶段决定程序如何运行。

## 先沿着一个值走一遍

```text
构建机  mvn package -Ptest
  │
  ├─ test.properties 提供 5000
  └─ Maven 替换 @refund.timeout@
              ↓
  jar 内的 application.properties
          refund.timeout=5000
              ↓
部署机  启动同一份 jar
  ├─ 没有额外配置          → 5000
  └─ REFUND_TIMEOUT=8000 → 8000
```

如果你熟悉 Vite，可以把前半段想成构建工具将变量写进产物。这里多了一步，Spring Boot 启动时还会把包里的配置文件、环境变量和命令行参数放在一起查找。要定位问题，先看值在哪一步发生了变化。

## ① 读了 settings.xml，里面的配置就生效了吗？

先看一个容易猜错的 Maven 例子。项目用 `${mysql.version}` 引用驱动版本。假设没有自动激活条件，也没有在 `activeProfiles` 中显式启用任何 Profile。

| 来源 | 生效条件 | mysql.version |
| --- | --- | --- |
| pom.xml 的 properties | 普通构建 | 9.7.0 |
| pom.xml 的 test | 激活 test | 9.6.0 |
| settings.xml 的 team | 激活 team | 9.5.0 |

```bash
mvn package -s settings.xml
```

<details><summary>构建机器指定了 settings.xml，会用 9.5.0 吗？</summary><p>用 9.7.0。Maven 读到了文件，team 仍未激活。想让 team 参与，追加 -Pteam。若只追加 -Ptest，生效的就是项目里的 9.6.0。</p></details>

> 先判断配置是否生效，再判断配置的优先级。

把 `order-${mysql.version}` 写进 POM 的 `finalName`，查看 Maven 合并后的有效 POM。下面是这个独立小实验的实测结果，观察的是属性替换，未下载驱动或检查驱动包。

| 在 `-s settings.xml` 后追加 | 最终文件基础名 |
| --- | --- |
| 无 | order-9.7.0 |
| `-Ptest` | order-9.6.0 |
| `-Ptest,team` | order-9.5.0 |
| `-Ptest,team -Dmysql.version=9.4.0` | order-9.4.0 |

这张表只描述上面同名属性的实验。插件参数、镜像和依赖版本冲突有各自的规则。

> -s 决定读取哪份配置文件，-P 决定激活哪组配置，-D 决定直接传入什么属性值。

## ② Filter 从哪里拿值，又写到哪里？

回到退款服务。工程根目录有两份过滤文件，`test.properties` 写着 `refund.timeout=5000`，`prod.properties` 写着 `refund.timeout=3000`。开发人员提交的 `src/main/resources/application.properties` 中只有一行模板。

```properties
refund.timeout=@refund.timeout@
```

下面是 POM 的关键部分。两个 Profile 各自选择一份文件，公共构建配置负责开启替换。

```xml
<profiles>
  <profile>
    <id>test</id>
    <build><filters><filter>test.properties</filter></filters></build>
  </profile>
  <profile>
    <id>prod</id>
    <build><filters><filter>prod.properties</filter></filters></build>
  </profile>
</profiles>
<build>
  <resources>
    <resource>
      <directory>src/main/resources</directory>
      <filtering>true</filtering>
    </resource>
  </resources>
</build>
```

> Profile 决定选择哪组构建配置，Filter 提供替换数据，Filtering 负责开启替换。

本例继承 Spring Boot 的 starter parent，用 `@...@` 标出 Maven 构建期占位符。下文的 `${...}` 由 Spring 在运行时解析。其他 Maven 项目的分隔符要看资源插件配置。

```bash
mvn clean package -Ptest -DskipTests
unzip -p target/app.jar BOOT-INF/classes/application.properties
```

| 查看位置 | 实际内容 |
| --- | --- |
| 项目源文件 | `refund.timeout=@refund.timeout@` |
| jar 内的资源副本 | `refund.timeout=5000` |

可以把过滤理解为复制时填空。打包后再修改工程根目录的 `test.properties`，已经生成的 jar 会保留原值。

## ③ 用同一份 jar 启动四次

在启动类里加一个 Bean，同时打印注入结果和 Spring 显式激活的环境。

```java
@Bean
ApplicationRunner show(@Value("${refund.timeout}") Integer timeout,
                       Environment env) {
    return args -> System.out.println("timeout=" + timeout
            + " activeProfiles=[" + String.join(",", env.getActiveProfiles()) + "]");
}
```

```bash
java -jar target/app.jar
REFUND_TIMEOUT=8000 java -jar target/app.jar
java -jar target/app.jar --spring.profiles.active=prod
java -jar target/app.jar
```

<details><summary>第三次激活了 prod，会自动改读 Maven 的 prod.properties，得到 3000 吗？</summary><p>仍为 5000。Spring 激活 prod 会按约定寻找 application-prod 等环境配置。本例没有那份文件，也没有显式导入其他文件。工程根目录的 prod.properties 只在 Maven 构建时供指定的 Profile 使用。</p></details>

| 启动条件 | Spring 显式激活的 Profile | 注入值 |
| --- | --- | --- |
| 直接启动 | 无 | 5000 |
| 只给本次进程设置环境变量 | 无 | 8000 |
| 激活 Spring 的 prod | prod | 5000 |
| 恢复普通启动 | 无 | 5000 |

到这里就能解释开头的现象了。第二次启动时，环境变量的优先级高于包内配置。去掉这次临时设置，第四次又读到了原值。四次都用同一份 jar。

## ④ 改的是打包命令，还是启动命令？

再打两次包，直接检查包内文件，然后普通启动。

| Maven 构建参数 | 包内值 | Spring 注入值 |
| --- | --- | --- |
| `-Pprod` | 3000 | 3000 |
| `-Ptest -Drefund.timeout=7000` | 7000 | 7000 |

这里有两个容易混淆的同名参数。

- `mvn -Drefund.timeout=7000 package -Ptest` 把值交给 Maven。本例的资源模板引用了它，因此它会进入 jar。
- `java -Drefund.timeout=7000 -jar target/app.jar` 把值交给这次启动的 JVM。Spring 可以读取这个系统属性，磁盘上的 jar 保持原样。

再换回驱动版本。即使 jar 已内置 9.6.0，启动时传入 `-Dmysql.version=9.7.0`，`System.getProperty("mysql.version")` 仍会返回字符串 9.7.0。JVM 不会因此再执行一次 Maven 打包来更换驱动。

> 属性本身只是数据，赋予它业务含义的是使用它的程序。

## 实际项目里怎么选？

如果测试和生产只差退款超时，希望测试通过的同一份 jar 能直接部署到生产，把超时默认值放在应用配置里，部署时再通过环境变量覆盖。构建版本号等要随产物一起固定的信息，则适合用 Maven 资源过滤写入。不要把密码或令牌过滤进可解压的 jar。

[完整退款实验工程与启动脚本](https://github.com/tedming9527/learning-progress/tree/main/examples/build-config)用 Java 17、Maven 和 Spring Boot 3.5.16 验证过。进入示例目录运行 `sh run.sh`，可复现后三节的三次构建、六次启动，程序只打印配置。

继续排查可按阶段阅读 [012 · 配置文件怎么找](#/engineering/config-files)、[010 · 同一属性谁覆盖谁](#/engineering/spring-config) 和 [011 · @Value 何时注入](#/engineering/constructor-injection)。对应的官方说明见 [Maven 资源过滤](https://maven.apache.org/guides/mini/guide-filtering-resources.html)、[Profile 激活规则](https://maven.apache.org/guides/introduction/introduction-to-profiles.html) 和 [Spring Boot 外部配置](https://docs.spring.io/spring-boot/3.5/reference/features/external-config.html)。

<!-- category Spring 属性配置 -->
<!-- date 2026-12-22 -->
