# 020 · Helm 部署完，构建机关了，谁来补齐 8 个 Pod？

上篇看了 [8 个 Pod 怎么分到 3 台服务器上](https://tedming9527.github.io/learning-progress/#/engineering/pod-placement)。这次把时间往前拨，看看那句“我要 8 个副本”是怎么从项目文件传到集群里的。

假设订单服务已经发布成功，执行部署的 GitHub Actions Runner 随后关机。半小时后，两个 Pod 被删除，集群里只剩 6 个。需要重跑一次流水线吗？

<details><summary>先猜一猜，谁还记得最初要 8 个？</summary><p>不用重跑。集群里保存着 Deployment 等资源。稳定运行时，Deployment 管理的 ReplicaSet 发现少了两个副本，就会尝试补建两个 Pod。即使 Helm 进程已经退出，这套机制也在工作。能否成功启动还取决于节点资源和镜像是否可用。</p></details>

> Helm 管理应用的安装、升级和回滚，Kubernetes 管理应用持续运行的状态。

## 一次发布，分两条路走

<img src="helm-delivery.svg" alt="Runner 把容器镜像推到仓库，通过 Helm 把镜像地址和副本数等要求提交给 Kubernetes。集群调度 Pod，工作节点按需从镜像仓库拉取镜像。" style="width:100%;max-width:540px;display:block;margin:1em auto">

**左边运的是文件。** GitHub Actions 把构建任务派给符合标签要求的 Runner。Maven 把 Java 项目打成 JAR。普通应用 JAR 不自带 Java 运行环境，所以 Dockerfile 选用带 Java 运行环境的基础镜像，再把 JAR 复制进去。

```dockerfile
FROM eclipse-temurin:17-jre
WORKDIR /app
COPY target/orders.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
```

这是教学示例。构建镜像时，最后一行记下启动命令。直到节点启动容器时，Java 程序才真正运行。

**右边传的是部署要求。** 构建环节先把镜像推到仓库。部署环节把同一个版本标签交给 Helm。提交给集群的应用配置里有镜像地址，工作节点凭这个地址按需拉取镜像。两步可以由不同的 Runner 执行。

> Git 仓库存储源代码，镜像仓库存储已经构建好的应用运行环境。

## 前端类比：上传商品图

```javascript
const imageUrl = await uploadToCOS(file)
await axios.post('/products', { name: '茶杯', image: imageUrl })
```

为什么商品接口只收到一个 URL，用户却能看到整张照片？因为图片已经存进对象存储，浏览器可以用地址获取它。把这个过程换成发布应用，就能分清镜像和部署配置。

| 上传商品图 | 发布订单服务 |
| --- | --- |
| 图片文件上传到 COS | 容器镜像推到镜像仓库 |
| 商品表单填入图片 URL | Deployment 的 image 字段填入镜像引用 |
| Axios 提交商品资料 | Helm 调用集群 API 更新资源 |
| 浏览器按地址加载图片 | 节点上的容器运行时按需拉取镜像 |

> 大文件独立存储，业务配置只保存引用，使用者根据引用获取实际内容。

**类比的边界**是访问身份。浏览器能提交商品表单，不代表它能访问私有图片。同样，Helm 有权更新 Deployment，也不能证明工作节点有权从私有仓库拉取镜像。

## 仓库有 100 个版本，集群怎么选？

把 Helm Chart 想成一套 Vue 模板。模板留出几个空位，环境配置提供常用值，发布命令再传入这次构建的版本。下面三段是同一次升级的片段。

**第一步，生产环境参数决定要几份。**

```yaml
# prod.yaml
replicaCount: 8
imageName: registry.example.com/demo/orders
```

**第二步，命令行指定这次发布哪个版本。** 假设构建任务刚把镜像推到了示例仓库，标签是 20261230.15。

```bash
helm upgrade --install orders ./chart \
  --namespace demo \
  -f prod.yaml \
  --set-string imageTag=20261230.15
```

这里用 <code>--set-string</code> 保留标签的字符串形式。<code>orders</code> 是这次 Helm 发布的名字，<code>demo</code> 是目标命名空间。已有同名发布就升级，首次发布就安装。

**第三步，模板把参数填到 Kubernetes 认识的字段里。**

```yaml
# Chart 模板中的两个字段，省略其他层级
replicas: {{ .Values.replicaCount }}
image: "{{ .Values.imageName }}:{{ .Values.imageTag }}"
```

渲染后的 Deployment 片段如下。

```yaml
spec:
  replicas: 8
  template:
    spec:
      containers:
        - name: orders
          image: registry.example.com/demo/orders:20261230.15
```

Vue 渲染页面，Helm 渲染资源清单。这个类比解释了参数替换。Helm 还会管理发布历史，并向 Kubernetes API 提交资源变更。比如下次只换镜像标签，期望副本数依然是 8。

## KUBECONFIG 是另外一份部署要求吗？

回想前端调用接口时，通常先创建请求客户端，再给它传业务参数。把这两件事分开，三份配置就很好认了。

> KUBECONFIG → 找谁、我是谁、对方是否可信
>
> RBAC → 我有权做什么
>
> 部署 YAML → 我要做什么

- **寻址与身份验证。** kubeconfig 文件里可以有集群 API 地址、信任的 CA 和客户端身份配置。可以类比 Axios 的 baseURL 和认证配置。浏览器通常代你处理服务端证书验证。
- **授权。** 集群收到请求后，根据 RBAC 等规则判断该身份能否在目标命名空间修改 Deployment。拿着门禁卡进了园区，不代表能进每个机房。
- **请求内容。** Helm 渲染的资源清单描述镜像、副本数、资源需求和更新方式。客户端可能提交创建请求或更新补丁。

### 为什么流水线里有两个名字很像的变量？

以一种 GitHub Actions 部署方式为例。部署任务先选中 test 或 prod 环境，再读取该环境下的同名密钥。以下是简化的传递关系。

```text
GitHub 环境密钥 KUBECONFIG
        ↓ Runner 读取编码后的内容
KUBECONFIG_SECRET
        ↓ 解码并写入受限文件
本次任务的 kubeconfig 文件
        ↑
KUBECONFIG 环境变量指向文件路径
        ↑
Helm 读取连接配置
```

这里的 GitHub Secret 保存敏感配置，Token 只是其中一种可能的认证材料。Base64 用来编码数据，本身不提供保密性。集群里的 Kubernetes Secret 则是另一种资源，例如可以给 Pod 提供私有镜像仓库的拉取凭据。

## 同样是发布后关机，结果为什么不同？

<details><summary>情形 A：Runner 关闭，两个 Pod 被删除。谁负责恢复？</summary><p>集群控制器会尝试补建 Pod，调度器选节点，节点上的 kubelet 协调容器运行时启动应用。普通 Helm 部署完成后无需保持原部署进程在线。</p></details>

<details><summary>情形 B：Runner 正常，但镜像仓库暂时不可用。新节点本地也没有这份镜像，能恢复吗？</summary><p>控制器依然可以创建 Pod，调度器也可以选中节点，但镜像拉取会失败。此时能看到 Pod 记录，却未必有可用的应用实例。排查重点是镜像地址、仓库可用性和节点拉取权限。</p></details>

这也解释了为什么发布成功后，不能只看流水线的绿色对勾。还要看 Deployment 的期望副本数和可用副本数能否重新一致。

> 你负责描述期望状态，Kubernetes 负责让实际状态不断逼近期望状态。

## 回滚就是重新部署吗？

可以这样理解。假设订单服务从 v1 升级到 v2，发布已经完成，8 个 Pod 都在跑 v2，随后发现订单金额显示错误。现在要恢复 v1。

> 回滚应用，就是重新声明一个历史版本的期望状态，让 Kubernetes 再次向它靠拢。

### 先看清两个版本号

在这个例子里，Helm 发布名叫 orders，命名空间叫 demo。先查这次发布的历史。

```bash
helm history orders -n demo
```

**Revision 是 Helm 的发布编号，Tag 是镜像标签。** 下表把发布历史与各次资源清单里的镜像对应起来看。镜像列是为了讲解补上的，不能用 history 中的 APP VERSION 代替实际镜像引用。

| Revision | 镜像 | 发生了什么 |
| --- | --- | --- |
| 10 | orders:v1 | 上一次稳定发布 |
| 11 | orders:v2 | 当前版本，金额显示错误 |

<details><summary>想恢复 v1，回滚命令该填 1、10 还是 11？</summary><p>填 10。Helm 用发布编号找到那次保存的资源清单和配置。即使镜像标签是 v1，发布编号也可以是 10。执行前先确认目标集群、命名空间和历史版本。</p></details>

以下是演示命令，执行会修改目标环境。

```bash
helm rollback orders 10 -n demo --wait
```

### 从点击回滚到旧版重新接流量

```text
发布 10   v1   稳定版本
    ↓ 升级
发布 11   v2   发现问题
    ↓ 回滚到发布 10
发布 12   v1   新增一条发布记录
```

**Helm 做什么？** 它读取第 10 次发布保存的清单，以它为目标更新集群里的资源。第 11 次发布的历史仍然保留。只重启当前 v2 的 Pod，启动的通常还是 v2。

**Kubernetes 做什么？** 本例中 Deployment 的 Pod 模板从 v2 改回 v1。控制器按滚动更新策略增加 v1 副本、减少 v2 副本。节点按需拉取旧镜像，启动容器并检查就绪情况。恢复的是旧版应用，新建的 Pod 可以有新的名字和 IP。

**哪些步骤可以跳过？** 通常无需回退 Git 分支、重新跑 Maven 或构建镜像。前提是历史记录还在，镜像引用仍能取得原来的内容。若把同一个 latest 标签反复覆盖，即使恢复旧清单，也可能拿到新版镜像。关键版本可以固定镜像摘要。

### 用前端发布来类比

想象一次前端发布把页面引用从 <code>app.a1.js</code> 换成了 <code>app.b2.js</code>。出问题后，把入口页切回引用 <code>app.a1.js</code> 的版本，只要旧文件还在，就不必重新打包。

这里入口页对应部署清单，带内容哈希的 JS 文件对应不可变的镜像版本。类比的边界在于，浏览器重新加载页面即可使用旧文件，而集群还需要把运行中的应用副本逐步替换掉。

### 应用回滚了，订单数据呢？

<details><summary>v2 已把一笔 100 元的订单错写成 10 元。回滚后这笔订单会自动恢复吗？</summary><p>不会。旧版代码可以修正后续写入，已经提交的数据库记录仍是 10 元。需要单独核对原始订单和支付流水，再按纠错流程处理。若 v2 改了表结构，还得先确认 v1 能否使用当前数据库。</p></details>

学过的数据库事务回滚能撤销尚未提交的写入。Helm 回滚处理的是应用发布记录，两者的作用范围不同。

### 发布失败会自动回滚吗？

看流水线的实际参数。示例中的 <code>--wait</code> 让 Helm 等待资源就绪，<code>--timeout 15m</code> 设置等待超时，<code>--cleanup-on-fail</code> 允许在升级失败时清理本次新建的资源。**仅凭这三项，不能认定应用会自动切回 v1。** 还要看 Helm 版本、是否启用失败回滚，以及流水线是否另有回滚步骤。

验证恢复结果时，先看发布历史，再看 Deployment 的镜像和可用副本数，最后重查那笔订单，核对用户看见的金额。

[Helm 发布历史](https://helm.sh/docs/helm/helm_history/) · [Helm 回滚命令](https://helm.sh/docs/helm/helm_rollback/)

延伸阅读 · [Helm 升级参数](https://helm.sh/docs/helm/helm_upgrade/) · [用 kubeconfig 组织集群访问](https://kubernetes.io/zh-cn/docs/concepts/configuration/organize-cluster-access-kubeconfig/) · [Deployment 如何管理副本](https://kubernetes.io/zh-cn/docs/concepts/workloads/controllers/deployment/)
<!-- category 云部署与运维 -->
<!-- date 2026-12-30 -->
