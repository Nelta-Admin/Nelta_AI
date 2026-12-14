#!/bin/sh
cd /var/task || exit 1
exec python3 /var/task/http_server.py
