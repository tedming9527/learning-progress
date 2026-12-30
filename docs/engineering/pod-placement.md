# 019 · 8 个 Pod 怎么分到 3 台服务器上？

在一个 Java 项目里，我找到了副本数、CPU 和内存，却没找到服务器 IP。运维是不是在云控制台里填过一张分配表，指定前 3 个副本去 A，接下来 3 个去 B，最后 2 个去 C？

> 节点池决定有哪些计算资源可以使用，应用配置决定自己需要多少资源，Kubernetes 调度器决定应用最终运行在哪里。

这里有两种证据。生产配置声明了 8 个副本，一次日志采样也在同一集群里看到了 8 个不同的业务 Pod。**它们落在哪几台机器上，日志没说。** 下图假设有 3 台工作节点，用来推演一种可能的结果。

<img src="pod-placement.svg" alt="一个集群里有三个工作节点。节点 A 和 B 各运行三个应用 Pod，节点 C 有两个。第八个 Pod 落在 C，应用代码来自同一份镜像。" style="width:100%;height:auto;display:block;max-width:560px;margin:1em auto">

## 从集群放大到一份 Java 应用

<img src="pod-layers.svg" alt="集群统一管理工作节点，节点池把相近的节点分组。一台云服务器作为工作节点运行多个 Pod。放大其中一个 Pod，业务容器里有 JVM 和一份应用实例。" style="width:100%;display:block;max-width:490px;margin:1em auto">

### 集群、节点池、节点，分别管什么？

> 节点是提供计算资源的个体，节点池是统一管理这些计算资源的分组，集群负责统筹使用这些资源。

**集群（Cluster）** 可以类比成一个产业园。控制平面负责安排工作，工作节点提供运行应用的地方。一家公司可以有多个集群，一个集群也能同时运行订单、商品和营销系统。

> **一个节点池通常代表一批配置相同或相近、具有相同管理策略的服务器。**

**节点池（Node Pool）** 像一组规格相近的办公楼。云平台把机型、磁盘、节点数量和扩缩容策略放在一起维护。想把这组机器从 3 台扩到 5 台，可以改节点池的期望数量，不必把每个项目重新部署一遍。节点池是云平台常见的管理方式，调度器最终选的是其中的节点。

**服务器和节点（Node）** 可以指同一台机器。云平台称它为云服务器，因为它提供 CPU 和内存。它加入集群，承担运行 Pod 的职责后，Kubernetes 就把它当作工作节点。这里没有再多买一台机器。

<details><summary>一个节点池对应一个项目吗？</summary><p>一个池可以同时放订单服务和商品服务。同一个订单服务也能跨两个节点池运行，只要节点都满足调度条件。项目按业务划分，节点池按资源和管理需求划分。</p></details>

### 进入一台节点，Pod、容器和实例怎么数？

> 节点提供资源，Pod 承载应用，容器提供运行环境，应用实例真正执行业务。

**Pod** 像办公室。一个节点可以容纳多个 Pod，每个 Pod 作为一个整体被安排到某个节点上。默认情况下，不同 Pod 有自己的 IP，所以两份 Java 应用都能监听 8080。一个 Pod 内的容器共享网络，监听同一个地址和端口时仍会冲突。

**容器（Container）** 提供程序的运行环境。镜像里打包了 Java 运行环境和应用 JAR，节点使用镜像启动容器。可以借用虚拟机的直觉理解隔离，不过常见 Linux 容器共享宿主机内核。

**应用实例（Instance）** 是正在运行的一份程序。比如在电脑上用不同端口启动同一个 Spring Boot 项目两次，就有两份实例。云控制台里的“云服务器实例”则是在数机器。

> Pod 是部署和调度的单位，应用实例是业务运行的单位。

<details><summary>每个 Pod 多放一个日志采集容器，8 个 Pod 就有 16 个 Java 业务实例吗？</summary><p>这时共有 16 个容器，但只有 8 个容器在运行 Java 业务。Pod 和业务实例数量恰好相同，来自这个应用的部署方式。辅助容器与业务容器一起调度，不会单独增加一份业务副本。</p></details>

## 回到最初的两个数字

在云平台把节点池数量设为 **3**，指的是准备 3 台工作节点。在应用部署参数里写 **8**，指的是期望运行 8 个 Pod。把副本数从 8 改成 9，只要已有节点还能容纳它，就不用新增服务器。

## 从一次发布追到节点

前端开发者可以从熟悉的构建步骤开始看。构建机执行 Maven 打包，把 JAR 放入镜像并推送到仓库。构建机完成这一步后，运行应用的节点还没选出来。

**① Helm 把项目参数填进部署模板。** 下面是简化的项目参数，每个业务容器申请 2 核 CPU 和 4 GiB 内存。

```yaml
replicaCount: 8
resources:
  requests:
    cpu: 2000m
    memory: 4Gi
```

这里的 `replicaCount` 是这个项目给 Helm 取的参数名。模板把它填到 Deployment 的 `spec.replicas`，把资源需求填到 Pod 模板里的容器配置。判断某个参数有没有生效，要看模板有没有用到它。

**② 控制器创建副本。** 首次部署时，Deployment 控制器创建 ReplicaSet，后者按期望数量创建 Pod。先有待调度的 Pod，再决定它去哪个节点。

**③ 调度器逐个选节点。** 对每个 Pod，先过滤掉放不下或不符合硬性条件的节点，再给候选节点打分，选定后记录绑定关系。它不需要项目事先列出 8 个位置。

**④ 节点启动应用。** 节点上的 kubelet 发现分给自己的 Pod，协调容器运行时按需拉取镜像并启动容器。应用通过就绪检查后，才会常规接收 Service 转来的流量。

## 亲自给第 8 个 Pod 找个位置

假设前 7 个已经分成 3、3、1。扣除系统预留和其他工作负载的资源申请后，现在三台机器还能接受以下申请。为便于计算，只看 CPU 和内存。

| 节点 | 剩余 CPU | 剩余内存 |
| --- | ---: | ---: |
| A | 1 核 | 6 GiB |
| B | 3 核 | 2 GiB |
| C | 2 核 | 4 GiB |

<details><summary>第 8 个 Pod 要 2 核、4 GiB。哪台能接？</summary><p>只有 C。A 缺 CPU，B 缺内存，C 两项都满足。这样就得到图中的 3、3、2。这个结果仅靠资源过滤就能产生，运维不必写一条平均分配规则。</p></details>

<details><summary>只改一个条件，C 的剩余内存降到 3 GiB。三台合计还有 11 GiB，为什么仍然放不下？</summary><p>一个 Pod 要完整落在同一个节点上，不能从 A 借内存、从 B 借 CPU。如果没有其他可用节点，也没有触发抢占或扩容，第 8 个 Pod 会保持 Pending，等待重新调度。应用声明 8 个副本，并不保证随时有 8 个就绪副本。</p></details>

这里的“剩余”按可分配资源减去已申请资源计算。看监控图发现 CPU 此刻很空，也不能据此断定调度器一定能塞进一个新 Pod。

## 项目没写分散规则，是运维配的吗？

不一定。即使运维没有定制策略，Kubernetes 默认调度器也有内置行为。对于符合条件的同组 Pod，默认会在节点评分时考虑主机和可用区分布。其他评分因素也会参与，最终可能分成 4、2、2。

- **云平台和运维**管理节点池、节点标签和集群调度策略。
- **开发与运维**在部署模板里声明资源需求。确实需要限制分布时，可用 <code>topologySpreadConstraints</code> 明确允许的偏差和无法满足时的处理方式。
- **调度器**根据当时的节点条件做出选择。硬性要求能保护分布，也可能让新副本在资源紧张时无法启动。

> 框架提供默认行为，使用者只需要为特殊需求补充配置。

## 怎么查真正的分布？

如果有集群只读权限，先确认当前连接的集群，再看 Pod 的 <code>NODE</code> 列。以下命名空间和标签仅作示例，实际使用时换成应用的配置。

```bash
kubectl config current-context
kubectl get pods -n demo -l app=orders -o wide
```

按 <code>NODE</code> 分组计数，就能回答“8 个 Pod 实际落在几台节点上”。要确认地域和可用区，还需要把节点名与节点标签对应起来。

```bash
kubectl get nodes -L topology.kubernetes.io/region,topology.kubernetes.io/zone
```

如果标签为空，需要回到云平台核对。单凭集群数量、镜像仓库地域或构建机位置，都无法证明应用的实际地理分布。

延伸阅读 · [腾讯云节点池配置](https://cloud.tencent.com/document/product/457/78198) · [Deployment 与副本](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) · [调度器如何选节点](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/) · [资源申请](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) · [默认拓扑分布策略](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/#built-in-default-constraints)

<!-- category 云部署与运维 -->
<!-- date 2026-12-30 -->
