- [手记首页](./)
- [语录索引](quotes.md)
- [时间归档](archive.md)

数据库与并发

- [001　MySQL 行锁与 Redis 锁](concurrency/locks.md)
- [002　便利店里的 MVCC 与锁](concurrency/mvcc.md)
- [015　InnoDB 把表数据存在哪？从主键查到 B+ 树的叶子页](concurrency/innodb.md)

支付与订单

- [003　支付单与交易流水](payments/model.md)
- [004　重复通知与重复付款](payments/replay.md)
- [009　退款一直在处理中，谁来接手？](payments/refund-exit.md)
- [018　退款已成功，为什么还要加核查状态？](payments/refund-review.md)

工程选型

- [005　关单任务与支付回调](engineering/close.md)
- [006　互斥与幂等](engineering/report.md)
- [007　状态码应该避开 0 吗？](engineering/status-zero.md)
- [008　退款请求防重，选 Hash 还是 JaVers？](engineering/refund-diff.md)
- [014　Spring 线程池怎么统一管理，又让不同业务互不抢占？](engineering/thread-pools.md)
- [016　一笔 80 元的退款，要用上 Redis、MQ 和 Spring Retry 吗？](engineering/refund-design.md)
- [017　一笔退款，怎么选 RabbitMQ 和 Kafka？](engineering/refund-mq.md)

Spring 属性配置

- [010　同一个订单服务，四个端口谁生效？](engineering/spring-config.md)
- [011　@Value 属性注入时机：为什么构造方法里读到 null？](engineering/constructor-injection.md)
- [012　Spring Boot 怎么知道该找哪份配置文件？](engineering/config-files.md)
- [013　从 Maven 到 Spring Boot：打包写入 5000，启动为什么读到 8000？](engineering/build-config.md)

云部署与运维

- [019　8 个 Pod 怎么分到 3 台服务器上？](engineering/pod-placement.md)
- [020　Helm 部署完，构建机关了，谁来补齐 8 个 Pod？](engineering/helm-deploy.md)
