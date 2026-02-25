#!/bin/bash

echo ">>> Initializing HDFS directories..."
hdfs dfs -mkdir -p /citydata/history || true
hdfs dfs -chmod -R 777 /citydata || true
echo ">>> HDFS init done."
