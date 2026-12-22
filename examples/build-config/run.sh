#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset REFUND_TIMEOUT SPRING_PROFILES_ACTIVE
build_demo() {
    mvn -q clean package -DskipTests "$@"
    echo "jar 内配置"
    unzip -p target/app.jar BOOT-INF/classes/application.properties
}
run_demo() {
    java -jar target/app.jar --spring.main.banner-mode=off --logging.level.root=WARN "$@"
}
build_demo -Ptest
run_demo
(export REFUND_TIMEOUT=8000; run_demo)
run_demo --spring.profiles.active=prod
run_demo
build_demo -Pprod
run_demo
build_demo -Ptest -Drefund.timeout=7000
run_demo
echo "源文件"
cat src/main/resources/application.properties
