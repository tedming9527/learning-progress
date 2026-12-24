# 014 · Spring 线程池怎么统一管理，又让不同业务互不抢占？

> 统一管理解决的是维护问题，独立线程池解决的是资源隔离问题。两者并不冲突。

运营同时提交了三份耗时很长的报表。此时顾客打开商品页，商品任务要排在报表后面吗？

如果两个业务把任务交给同一个已经排满的线程池，商品任务也可能被拒绝。我们希望导出可以排队，商品仍然能查，同时保留一套统一的线程命名、队列和拒绝规则。

## 一张图看清谁创建、谁使用

```text
          ThreadPoolFactory
           统一创建规则
             ↙       ↘
    商品配置类         导出配置类
       @Bean            @Bean
         ↓                ↓
   goodsExecutor    exportExecutor
    商品池和队列      导出池和队列
      ↙      ↘            ↓
   商品服务  库存服务    导出任务
```

先猜一下。商品服务和库存服务各自注入一次商品池，导出业务再用一个池，工厂的 `create()` 一共会执行几次？

<details><summary>为什么不能按使用方数量来数？</summary><p>示例中共两次。Spring 在同一个容器中创建两个默认单例 Bean，每个 Bean 的配置方法各调用一次 create()。商品服务和库存服务拿到的是同一个商品池。之后即使提交一千个商品任务，也不需要再创建池。</p></details>

## ① 公共模块写一次创建规则

如果你做过前端，可以类比给多个业务创建 Axios 实例。大家使用同一个创建函数，传入各自的参数。这里工厂统一检查容量、设置线程名前缀和默认拒绝策略。

```java
final class ThreadPoolFactory {
    private ThreadPoolFactory() {}

    static ThreadPoolTaskExecutor create(
            String name, int core, int max, int capacity) {
        if (core < 1 || max < core || capacity < 1) {
            throw new IllegalArgumentException("线程池参数不合法");
        }
        var pool = new ThreadPoolTaskExecutor();
        pool.setThreadNamePrefix(name + "-");
        pool.setCorePoolSize(core);
        pool.setMaxPoolSize(max);
        pool.setQueueCapacity(capacity);
        pool.setKeepAliveSeconds(60);
        pool.setRejectedExecutionHandler(
            new ThreadPoolExecutor.AbortPolicy());
        return pool;
    }
}
```

工厂没有 `@Component`，也没有 `@Configuration`。Java 允许直接通过类名调用静态方法。这个方法里有一行 `new`，所以每次直接调用都会得到新对象。**到底谁在调用它？** 看下一段。

## ② 业务配置类各自注册一个 Bean

```java
@Configuration
class GoodsExecutorConfig {
    @Bean
    ThreadPoolTaskExecutor goodsExecutor() {
        return ThreadPoolFactory.create("goods", 2, 4, 10);
    }
}

@Configuration
class ExportExecutorConfig {
    @Bean
    ThreadPoolTaskExecutor exportExecutor() {
        return ThreadPoolFactory.create("export", 1, 1, 1);
    }
}
```

这两个方法写在一个配置类中也可以。放在几个类里与创建多少个线程池是两件事。这里按业务拆开，方便商品团队单独调整容量。

| 对象 | 谁创建或调用 | Spring 如何管理 |
| --- | --- | --- |
| ThreadPoolFactory | 配置方法调用其静态方法 | 工厂类本身无需注册 |
| GoodsExecutorConfig | Spring 扫描并创建 | 配置类 Bean |
| goodsExecutor | 工厂创建，@Bean 方法返回 | 命名的单例 Bean |
| exportExecutor | 同一工厂另一次创建 | 另一个单例 Bean |

> 创建对象的类可以不受 Spring 管理，但它创建出来的对象可以交给 Spring 管理。

Spring 会对这里的 `ThreadPoolTaskExecutor` 做初始化，并在容器关闭时调用销毁回调。业务方法只管提交任务。默认单例的范围是当前容器中的这个 Bean。若两个独立进程各启动一个这样的容器，就一共有四个业务线程池。

## ③ 业务服务按名称选择，按请求提交

```java
@Service
class GoodsService {
    private final ThreadPoolTaskExecutor pool;

    GoodsService(@Qualifier("goodsExecutor")
                 ThreadPoolTaskExecutor pool) {
        this.pool = pool;
    }

    void refresh(Runnable task) {
        pool.execute(task);
    }
}
```

两个线程池的 Java 类型相同，`@Qualifier` 明确指定要哪一个。库存服务也选 `goodsExecutor`，导出任务选 `exportExecutor`。配置阶段调用 `create()`，请求到来时调用 `execute()`。

<details><summary>如果在 refresh() 里直接调用工厂会怎样？</summary><p>每个请求都会新建一个对象。直接创建的 ThreadPoolTaskExecutor 还没经过 Spring 初始化，马上调用 execute() 会报未初始化。即便自己补上初始化，还要自行关闭。若连续创建多个池，每个池都各有自己的并发上限，原先给整个业务设定的限制也就失效了。</p></details>

## ④ 把导出池占满，观察商品任务

| 线程池 | 核心线程 | 最大线程 | 排队名额 |
| --- | ---: | ---: | ---: |
| 商品 | 2 | 4 | 10 |
| 导出 | 1 | 1 | 1 |

这些小数字只为复现实验。用 `CountDownLatch` 让第一个导出任务暂时停住，依次提交第二个、第三个，再往商品池提交一个任务。等商品任务跑完才放行第一份导出。

```text
导出池  [报表 1 正在执行] [报表 2 排队]
                         报表 3 → 拒绝
商品池  [商品任务执行完成]
```

[完整 Maven 工程和运行命令](https://github.com/tedming9527/learning-progress/tree/main/examples/thread-pools)使用 Java 17 和 Spring Boot 3.5.16。示例额外加了调用计数器和对象引用比较，下面是运行输出。

```text
工厂共调用 2 次
商品和库存共用同一个线程池
商品和导出使用不同线程池
导出任务 1 正在执行
导出任务 2 正在排队
导出任务 3 被拒绝
导出池仍满，商品任务已执行
```

## ⑤ 哪些资源仍然共享？

两个业务拆开了工作线程和等待队列，但仍可能争用 CPU、堆内存、数据库连接和 HTTP 请求线程。比如导出任务拿走了所有数据库连接，商品线程即使空闲，查询也得等。示例用一个本地任务验证线程池隔离，没有对数据库做压测。

还有两个容易漏掉的地方。

- 导出池满时，示例捕获了 `TaskRejectedException`。线上如果没有持久化任务，应明确告诉用户提交失败。已经承诺接收的任务需要有可靠的后续处理。
- 请求线程在提交后立即调用 `Future.get()` 仍会等待。示例用带超时的等待来验证结果，实际接口要根据是否必须同步返回结果来选择。

判断是否值得单独建池，可以先问一句。如果导出任务卡住，商品查询能接受跟它一起排队吗？

> 将共同变化的部分集中管理，将独立变化的部分交给各自的业务模块管理。

继续阅读 [构造参数如何注入](#/engineering/constructor-injection) 和 [Spring 线程池与异步任务文档](https://docs.spring.io/spring-framework/reference/integration/scheduling.html)。

<!-- category 工程选型 -->
<!-- date 2026-12-24 -->
