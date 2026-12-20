#!/bin/sh
set -eu
mkdir -p documentation/build
repo="${MAVEN_REPO_LOCAL:-$HOME/.m2/repository}/org/jetbrains"
cp="$repo/kotlin/kotlin-compiler/2.1.21/kotlin-compiler-2.1.21.jar"
cp="$cp:$repo/intellij/deps/trove4j/1.0.20200330/trove4j-1.0.20200330.jar"
cp="$cp:$repo/kotlinx/kotlinx-coroutines-core-jvm/1.8.0/kotlinx-coroutines-core-jvm-1.8.0.jar"
kotlinc -cp "$cp" documentation/Inventory.kt -d documentation/build/inventory.jar
kotlin -cp "documentation/build/inventory.jar:$cp" InventoryKt "$@" > documentation/build/inventory.tsv
