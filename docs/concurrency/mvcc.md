# 002 · 便利店里的 MVCC 与锁

> 快照读看公告，当前读去柜台。

> RC 每次看新公告，RR 一直看第一次拍下的照片。

> 共享锁允许共同核对，排他锁允许独占操作。

把同一件商品的库存想成一张公告。店员可以在柜台办理扣减，顾客同时还能看见一份对自己可见的历史版本。

<div class="map"><b>便利店</b><div class="branch"><div>查看公告<span>快照读 · MVCC</span><div class="branch"><div class="leaf">RC<span>看最新公告</span></div><div class="leaf">RR<span>看原照片</span></div></div></div><div>操作柜台<span>当前读 · 加锁</span><div class="branch"><div class="leaf">共享锁<span>共同核对</span></div><div class="leaf">排他锁<span>独占操作</span></div></div></div></div></div>

## 案例　同一事务读两次库存

你是顾客 A，第一次看公告，库存是 10。店员 B 在柜台把库存改成 8，手里的单子还没签字提交。现在 B 拿着排他锁。假设你一直在同一个事务里，自己没有改库存。

<details><summary>第一问　柜台已经被独占了，你还能看到库存吗？</summary><p>可以。你只看墙上的公告，没去动柜台里的账本。在 RC 和 RR 下，普通 SELECT 此时都读到 10。B 写下的 8 还没提交。</p></details>

<details><summary>第二问　B 还没提交，你要去柜台核对，也能直接读到 10 吗？</summary><p>这次得等。FOR SHARE 要共享锁，FOR UPDATE 要排他锁，两者都和 B 手里的排他锁冲突。假设没有超时，B 提交后你会读到 8，B 回滚则读到 10。</p></details>

<details><summary>第三问　B 提交了。你先看公告，再去柜台，最后再看公告。三次分别看到多少？</summary><p>RC 是 8 → 8 → 8。RR 是 10 → 8 → 10。去柜台看了一次新账本，并不会替换手机里的旧照片。这里三次查询都发生在 B 提交后，照片是最开始看见 10 时拍的。</p></details>

试着切换下面的读取方式，观察 B 提交后的差异。

<div class="lab" data-lab="snapshot"></div>

## 为什么加了排他锁还能读

**普通 SELECT** 可以通过 MVCC 读取可见版本。若 B 尚未提交扣减，A 做普通一致性读仍可能读到 10。

**SELECT … FOR SHARE** 允许其他事务一起持有共享锁。对同一条记录，其他事务要拿排他锁就得等。

**SELECT … FOR UPDATE** 在这个例子里会申请排他锁。若 B 正在修改这条记录，默认会等待 B 结束，再根据结果读取。它不会将 RR 原来的普通读快照刷新。

## 当前读就是 RC 吗？叫排他读行不行？

RR 下去柜台同样能读到 8。RC 和 RR 说的是事务隔离级别，去柜台说的是这次读采用什么方式。两个人可以同时拿共享锁核对账本，第三个人想修改就得等他们都放手。所以这里把去柜台的两种 SELECT 统称为「加锁读」更准确。

> MVCC 让你在别人修改数据时，仍然能看到符合条件的历史版本。

> 隔离级别决定普通快照读何时获取新的快照。

> 锁决定多个事务能否同时对同一份数据执行相互冲突的操作。

> 排他锁锁住了柜台，但别人仍可以查看公告。

## 类比的边界

这里限定 MySQL InnoDB 的 RC 和 RR。RR 的快照通常由首次一致性读建立。自己做的修改对自己可见。用唯一主键定位单行能简化讨论，范围查询还可能涉及间隙锁。隔离级别与语句的读取方式是两个维度。

[MySQL 一致性读](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html) · [加锁读](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)

<!-- date 2026-12-18 -->
