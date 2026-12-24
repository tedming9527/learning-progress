# 验证线程池复用和隔离

使用 JDK 17 和 Maven，在本目录执行

```bash
mvn package -DskipTests
java -jar target/app.jar --spring.main.banner-mode=off --logging.level.root=WARN
```

[PoolDemo.java](src/main/java/demo/PoolDemo.java) 把配置和服务放在一个文件中，方便对照。程序用 CountDownLatch 让第一个导出任务等待，确认第二个还在队列里，再验证第三个提交被拒绝。商品任务完成后才释放导出任务。检查未通过时进程以非零状态退出。计数器和等待逻辑仅用于演示，不需要外部服务。

[阅读完整案例](https://tedming9527.github.io/learning-progress/#/engineering/thread-pools)
