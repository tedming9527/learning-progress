#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset SERVER_PORT
java -jar target/app.jar
SERVER_PORT=8080 java -jar target/app.jar
SERVER_PORT=8080 java -Dserver.port=9090 -jar target/app.jar
SERVER_PORT=8080 java -Dserver.port=9090 -jar target/app.jar --server.port=7070
