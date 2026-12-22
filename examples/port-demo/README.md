使用 JDK 17 和 Maven，在解压目录执行

    mvn -q -DskipTests package && sh run.sh

脚本使用同一个 jar，依次监听本机 6060、8080、9090、7070 端口。每次打印结果后自动关闭。请确保端口空闲。
