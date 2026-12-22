# 011 · @Value 属性注入时机：为什么构造方法里读到 null？

## 同一个方法，为什么打印了两个值？

启动时传入 `--refund.timeout=5000`。把读取配置的代码抽到 `printTimeout()` 里，构造方法和初始化回调各调用一次。

```java
@Service
class RefundService {
    @Value("${refund.timeout:3000}")
    private Integer timeout;

    public RefundService() {
        printTimeout();
    }

    private void printTimeout() {
        System.out.println(timeout);
    }

    @PostConstruct
    public void init() {
        printTimeout();
    }
}
```

<details><summary>两次执行的是同一行代码。会先打印默认值 3000，再打印 5000 吗？</summary><p>第一次打印 null，第二次打印 5000。3000 是解析配置时找不到属性才用的默认值。构造方法执行时，字段注入还没发生，读到的是 Java 为 Integer 字段提供的初始值。</p></details>

```text
构造方法调用 printTimeout()   → null
             ↓
Spring 把 5000 写入 timeout
             ↓
@PostConstruct 调用同一方法  → 5000
```

> 调用方法不会改变依赖注入的时机，关键在于这个方法什么时候被调用。

再改一个条件。把 `Integer` 换成 `int`，第一次就会打印 `0`。这容易让人误以为配置里填了零。下面是没有显式赋初值的实例字段在注入前的值。

| 字段类型 | 注入前的值 |
| --- | --- |
| Integer | null |
| int | 0 |
| boolean | false |
| String | null |

构造方法里就要使用超时时间，可以把 `@Value` 放到构造参数上。下面用一个对照实验，看看 Spring 创建对象之前，怎么知道构造方法需要什么。

## 对照实验　构造参数和字段同时标注 @Value

启动时传入 `--refund.timeout=5000`。为了看清先后顺序，示例故意把同一项配置注入两次。每行先打印构造参数保存的值，再打印 Spring 注入的字段。

```java
@Service
class RefundService {
    private final Integer timeout;
    final PaymentService paymentService;

    @Value("${refund.timeout:3000}")
    private Integer fieldTimeout;

    public RefundService(
            @Value("${refund.timeout:3000}") Integer timeout,
            PaymentService paymentService) {
        this.timeout = timeout;
        this.paymentService = paymentService;
        System.out.println("构造方法 -> " + this.timeout + ", " + fieldTimeout);
    }

    @PostConstruct
    void init() {
        System.out.println("初始化回调 -> " + timeout + ", " + fieldTimeout);
    }
}
```

<details><summary>构造方法里的第二个值是 5000、3000，还是 null？</summary><p>实测第一行是 5000, null，第二行是 5000, 5000。构造方法执行时，私有字段还保留着 Java 给引用类型的初始值。此时 Spring 还没往字段里写值，配置中的默认值 3000 也就没有出场。</p></details>

## 第一步　对象还没创建，先读类的结构

就像看函数签名能知道要传几个参数，Java 也能从类上读出构造方法、参数类型和运行时注解。下面这段代码可以放在 `SpringApplication.run(...)` 前面。示例只有一个构造方法，所以直接取第一个。

```java
var type = RefundService.class;
var ctor = type.getDeclaredConstructors()[0];
for (var p : ctor.getParameters()) {
    Value v = p.getAnnotation(Value.class);
    System.out.println(p.getType().getSimpleName() + " -> "
            + (v == null ? "无 @Value" : v.value()));
}

var field = type.getDeclaredField("fieldTimeout");
System.out.println("字段注解 -> " + field.getAnnotation(Value.class).value());
```

Spring 还没启动，Java 反射就能打印出这些信息。

```text
Integer -> ${refund.timeout:3000}
PaymentService -> 无 @Value
字段注解 -> ${refund.timeout:3000}
```

注意打印出来的仍是表达式。反射能告诉我们这个字段上写了什么，此时还没有退款服务实例可供赋值。上面的代码演示 Java 能读到的信息，Spring 内部还可以缓存这些信息。

## 第二步　没写 @Autowired，为什么也能注入？

「PaymentService 没有标记会自动当成 Bean 注入？」先看支付服务怎么注册，再看退款服务怎么拿到它。

> 构造方法声明了我需要什么依赖，Spring 容器负责提供已经注册的依赖。

**先注册。** 教学示例在配置类中提供了下面的工厂方法。即使 `PaymentService` 类本身没写 `@Service`，容器也知道如何创建它。

```java
@Bean
@Profile("!missing")
PaymentService paymentService() {
    return new PaymentService();
}
```

**再注入。** `RefundService` 只有一个构造方法，Spring 可以省略构造方法上的 `@Autowired`。这个规则帮助 Spring 选中构造方法。接下来要分别解析每个参数。

```text
RefundService 的唯一构造方法
  ├─ Integer timeout，带 @Value
  │  └─ 取配置 → 转成整数 5000
  └─ PaymentService paymentService
     └─ 按类型查找 → 唯一匹配的 Bean

两个实参都就绪
  ↓
调用构造方法
```

本例中只有一个匹配的支付服务。即使这个单例尚未创建，Spring 也可以按已注册的定义先创建它。示例最后用 `==` 将注入的对象与 `context.getBean(PaymentService.class)` 比较，实测为 `true`。

<details><summary>去掉支付服务的注册，Spring 会根据参数类型自动补一个吗？</summary><p>不会。用 missing 配置启动，示例中的 @Profile 条件就不再满足。容器找不到所需的 PaymentService，启动失败。即使在构造方法上补回 @Autowired，也不能替代 Bean 注册。</p></details>

## 第三步　两个 @Value 在什么时刻生效？

> 读注解只需要类的信息，给实例字段赋值还需要一个已经创建的对象。

```text
准备构造参数               5000，支付服务
       ↓
执行构造方法               5000，null
       ↓
Spring 给私有字段赋值      5000，5000
       ↓
执行 @PostConstruct        5000，5000
```

上图第一行是两个构造实参，后面三行是对象上的两个超时字段。用反射伪代码看，关键顺序只有三步。

```java
var service = ctor.newInstance(5000, paymentBean);
field.setAccessible(true);
field.set(service, 5000);
```

第一行返回时，构造方法已经执行完了。Spring 随后才能把配置写到这个实例的私有字段上。字段的注解信息可以提前读取，**不能根据写入时机推断第一次扫描注解的时机**。

如果把字段换成 Java 的显式初始化 `private Integer fieldTimeout = 5000;`，构造方法体就能读到 5000。Java 会执行这条赋值语句，单独写一个 `@Value` 注解不会生成同样的赋值语句。

## 换一个条件，定位启动失败的位置

只把启动参数改成 `--refund.timeout=abc`。这次还能看到构造方法打印的那一行吗？

<details><summary>展开看实测结果</summary><p>看不到。反射仍能打印三个注解和类型信息，但 Spring 准备第一个构造参数时无法把 abc 转成 Integer。构造方法没有执行。若改成只在字段上注入这个错误值，构造方法可以先跑完，随后字段注入失败，初始化回调也不会执行。</p></details>

实践中，创建对象就必需的依赖可以放进构造方法，读方法签名就知道要准备什么。需要使用已注入字段的初始化逻辑，可以放在 `@PostConstruct` 中。

## 自己跑一次

[完整 Maven 示例和三条启动命令](https://github.com/tedming9527/learning-progress/tree/main/examples/constructor-demo)使用 Java 17、Spring Boot 3.5.16，不调用真实支付系统。

配置值从哪里来，可以接着看[同一个订单服务，四个端口谁生效？](#/engineering/spring-config)。构造方法的选择和字段注入时机见 Spring 的[构造方法注入说明](https://docs.spring.io/spring-framework/reference/core/beans/annotation-config/autowired.html)及[注入处理器文档](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/beans/factory/annotation/AutowiredAnnotationBeanPostProcessor.html)。

<!-- category Spring 属性配置 -->
<!-- date 2026-12-22 -->
