# 012 · Spring Boot 怎么知道该找哪份配置文件？

> 先看哪些文件能被找到，再看同一个属性由谁覆盖。

订单服务换到测试环境后，退款超时改成了 8 秒，原本配好的重试次数却变成了 `null`。两个值在同一个配置文件里，怎么会只剩一个？我们用同一个 jar 启动六次，把 Spring Boot 实际读到的文件也打印出来。

## 一张图看懂文件名

```text
application-test.yml
└────┬────┘ └─┬┘ └┬┘
   基础名    环境名 格式

基础名 application
   ├─ 公共配置    application.yml
   ├─ 激活 test  application-test.yml
   └─ 激活 prod  application-prod.yml
```

你可能在前端见过 Vite 的 `.env` 和 `.env.production`。这里也有一份公共配置和按环境补充的配置。Spring Boot 在应用启动时完成这次选择，同一个 jar 可以在不同环境复用。

| 想改变什么 | 通过什么设置 | 示例 |
| --- | --- | --- |
| 文件基础名 | `spring.config.name` | `order` |
| 激活的环境（Profile） | `spring.profiles.active` | `test` |
| 替换默认搜索位置 | `spring.config.location` | `file:./overrides/` |
| 保留默认位置并追加 | `spring.config.additional-location` | `file:./overrides/` |

`application` 是默认基础名，`test` 和 `prod` 由项目自己取名。常见后缀有 `.properties`、`.yaml`、`.yml`。同一位置同一基础名的配置尽量统一格式，同时存在时 `.properties` 优先于 YAML。

## 先找目录，再对照文件名

假设在终端执行 `cd /srv/orders`，再执行 `java -jar /opt/apps/app.jar`。外部文件应该放在哪？

<details><summary>放在 jar 旁边，还是放在启动命令所在目录？</summary><p>默认外部搜索以进程工作目录为起点。这里的 ./ 指向 /srv/orders/。即使 jar 在 /opt/apps/，Spring Boot 也不会仅因 jar 在那里就自动查找那个目录。</p></details>

默认位置可以分成两组。下面列的是搜索范围，文件是否参与还取决于基础名和激活的环境。

```text
类路径（本例打进 jar）
  classpath:/           资源根目录
  classpath:/config/    资源中的 config 目录

文件系统（本例在 jar 外）
  file:./               当前工作目录
  file:./config/        工作目录里的 config
  file:./config/*/      config 下的直接子目录
```

Maven 工程中的 `src/main/resources/application.yml` 打包后位于类路径根目录。外部的 `./config/payment/application.yml` 也在默认范围内。通配符只找一层，目录名 `payment` 不会自动激活同名 Profile。

## 实验一　公共配置和环境配置怎么组合？

示例在 `src/main/resources/` 下放了三份文件。超时单位为毫秒。

```yaml
# application.yml
refund:
  timeout: 3000
  retry-count: 3
```

```yaml
# application-test.yml
refund:
  timeout: 10000
```

```yaml
# application-prod.yml
refund:
  timeout: 5000
```

先预测一下，测试环境只写了超时，还会保留重试次数吗？

<details><summary>展开看前三次实测结果</summary><p>会。同一位置中，环境文件覆盖公共文件里的同名属性。test 把超时改成了 10000，但没有提供 refund.retry-count，Spring 仍能从公共文件读到 3。</p></details>

| 启动参数 | 生效的文件 | 超时 / 重试次数 |
| --- | --- | --- |
| 不指定环境 | application.yml | 3000 / 3 |
| `--spring.profiles.active=test` | 公共 + test | 10000 / 3 |
| `--spring.profiles.active=prod` | 公共 + prod | 5000 / 3 |

本例没有 `application-default.yml`。未显式激活环境时，默认 Profile 通常叫 `default`，如果有对应文件也会参与。也可以同时激活多个环境，例如 `test,local`。在同一位置组内，同名属性通常由后面的 `local` 覆盖。上面的逐项取值示例针对普通标量，列表要单独考虑整体替换。

## 实验二　它怎么知道文件名叫 application？

再给同一个 jar 加两份配置。现在五份文件都在类路径根目录。

```text
application.yml
application-test.yml
application-prod.yml
order.yml             超时 4000，重试 2 次
order-test.yml        超时 9000
```

第四次启动时，直接告诉 Spring Boot 换一个基础名。

```bash
java -jar target/app.jar \
  --spring.config.name=order \
  --spring.profiles.active=test
```

<details><summary>会同时读两份 test 文件吗？</summary><p>本次只加载 order.yml 和 order-test.yml，实测结果是 9000 / 2。基础名决定从哪一组文件中找，Profile 决定这一组里面要加哪份环境文件。</p></details>

**为什么不能在 application.yml 里写 spring.config.name=order 来改变第一次查找？**

```text
Java 进程启动
  ↓
先拿到命令行参数、系统属性、环境变量
  ↓
确定基础名与初始搜索位置
  ↓
读取公共文件，确定激活的环境
  ↓
读取相应的环境文件
  ↓
创建普通业务 Bean，注入配置
```

等读到文件内容时，第一次查找用的基础名已经选定。可以提前传入 `SPRING_CONFIG_NAME=order`。相比之下，公共文件里可以设置 `spring.profiles.active=test`，让它参与后续环境选择。别把这个设置写进 `application-test.yml` 让它激活自己。

> 配置优先级决定谁覆盖谁，配置加载时机决定它有没有机会参与竞争。

## 实验三　同一份外部文件，为什么重试次数消失了？

部署人员在启动目录下加了一份 `overrides/application.yml`，只修改退款超时。

```yaml
refund:
  timeout: 8000
```

**第五次，追加目录。** 希望保留开发团队打进包里的默认值。

```bash
java -jar target/app.jar \
  --spring.profiles.active=test \
  --spring.config.additional-location=file:./overrides/
```

应用打印的配置来源按优先级从高到低排列。这里把路径简写了。

```text
外部 overrides/application.yml   超时 8000
包内 application-test.yml        超时 10000
包内 application.yml             超时 3000，重试 3 次
```

实测为 **8000 / 3**。外部公共文件的超时甚至覆盖了包内的测试环境值。比较普通文件和环境文件时，先确认它们是否在同一个位置组。

**第六次，只改一个参数名。** 保持文件内容和激活环境不变。

```bash
java -jar target/app.jar \
  --spring.profiles.active=test \
  --spring.config.location=file:./overrides/
```

<details><summary>重试次数还会是 3 吗？</summary><p>实测为 8000 / null。location 替换了默认搜索位置，这次来源列表里只剩 overrides/application.yml。包内那份带有重试次数的文件没有加载。要保留它，换回 additional-location 即可。</p></details>

指定目录时记得在末尾加 `/`，让框架在目录里按基础名查找。如果只想在已加载的配置中引入一个单独命名的文件，可以写 `spring.config.import=optional:file:./refund.yml`。只有缺少它也允许启动时才加 `optional:`。

## 自己查一次

[下载或查看完整实验工程](https://github.com/tedming9527/learning-progress/tree/main/examples/config-files)。使用 Java 17 和 Maven，在示例目录运行 `sh run.sh`。脚本打印每组命令、最终取值和文件来源。六组结果均用 Spring Boot 3.5.16 验证。

排查时先看工作目录和启动参数，再核对实际加载的文件。如果文件已经加载，取值仍与预期不同，再检查环境变量和命令行是否覆盖了它。

- [010 · 四个端口谁生效？](#/engineering/spring-config)
- [011 · @Value 什么时候把配置写进对象？](#/engineering/constructor-injection)
- [Spring Boot 官方文档 · 配置搜索位置与优先级](https://docs.spring.io/spring-boot/3.5/reference/features/external-config.html)
- [Spring Boot 官方文档 · Profile 激活规则](https://docs.spring.io/spring-boot/3.5/reference/features/profiles.html)

<!-- category Spring 属性配置 -->
<!-- date 2026-12-22 -->
