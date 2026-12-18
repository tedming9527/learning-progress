# 002 · 便利店里的 MVCC 与锁

> 快照读看公告，加锁读去柜台。RC 每次看新公告，RR 留着第一张照片。

把同一件商品的库存想成一张公告。店员可以在柜台办理扣减，顾客同时还能看见一份对自己可见的历史版本。

<div class="map"><b>便利店</b><div class="branch"><div>查看公告<span>快照读 · MVCC</span><div class="branch"><div class="leaf">RC<span>再看新公告</span></div><div class="leaf">RR<span>看原照片</span></div></div></div><div>操作柜台<span>加锁读</span><div class="branch"><div class="leaf">共享锁<span>共同核对</span></div><div class="leaf">排他锁<span>独占操作</span></div></div></div></div></div>

## 案例　同一事务读两次库存

事务 A 在显式事务中第一次普通查询读到 10。随后事务 B 扣减两件，提交后库存为 8。A 一直没有写入，再读同一行会看到多少？

<div class="lab" data-lab="snapshot"></div>

## 为什么加了排他锁还能读

**普通 SELECT** 可以通过 MVCC 读取可见版本。若 B 尚未提交扣减，A 做普通一致性读仍可能读到 10。

**SELECT … FOR SHARE** 允许其他事务一起持有共享锁。对同一条记录，其他事务要拿排他锁就得等。

**SELECT … FOR UPDATE** 在这个例子里会申请排他锁。若 B 正在修改这条记录，默认会等待 B 结束，再根据结果读取。它不会将 RR 原来的普通读快照刷新。

## 类比的边界

这里限定 MySQL InnoDB 的 RC 和 RR。RR 的快照通常由首次一致性读建立。自己做的修改对自己可见。用唯一主键定位单行能简化讨论，范围查询还可能涉及间隙锁。隔离级别与语句的读取方式是两个维度。

[MySQL 一致性读](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html) · [加锁读](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)

<!-- date 2026-12-18 -->
