#!/bin/sh
set -eu
cd "$(dirname "$0")"
mvn -q package -DskipTests
run_case() {
    echo "java -jar target/app.jar $*"
    java -jar target/app.jar --spring.main.banner-mode=off --logging.level.root=WARN "$@"
}
run_case
run_case --spring.profiles.active=test
run_case --spring.profiles.active=prod
run_case --spring.config.name=order --spring.profiles.active=test
run_case --spring.profiles.active=test --spring.config.additional-location=file:./overrides/
run_case --spring.profiles.active=test --spring.config.location=file:./overrides/
