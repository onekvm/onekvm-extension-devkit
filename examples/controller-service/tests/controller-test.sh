#!/bin/sh
set -eu

binary=$1
"$binary" --health

enable='{"api_version":1,"event":"enable","extension_id":"example-controller-service","revision":1,"enabled":true,"settings":{"service_enabled":true,"message":"Hello","interval_seconds":60},"reason":"enable"}'
enable_output=$(printf '%s' "$enable" | "$binary" --controller)
case "$enable_output" in
    *'"type":"ensure"'*'"name":"worker"'*) ;;
    *) echo "enable plan did not ensure worker" >&2; exit 1 ;;
esac

change='{"api_version":1,"event":"config_changed","extension_id":"example-controller-service","revision":2,"enabled":true,"settings":{"service_enabled":true,"message":"Updated","interval_seconds":30},"reason":"configure","changed_keys":["message"]}'
change_output=$(printf '%s' "$change" | "$binary" --controller)
case "$change_output" in
    *'"type":"remove"'*'"type":"ensure"'*) ;;
    *) echo "config change plan did not replace worker" >&2; exit 1 ;;
esac

disable='{"api_version":1,"event":"disable","extension_id":"example-controller-service","revision":3,"enabled":false,"settings":{"service_enabled":true,"message":"Hello","interval_seconds":60},"reason":"disable"}'
disable_output=$(printf '%s' "$disable" | "$binary" --controller)
case "$disable_output" in
    *'"type":"remove_all"'*) ;;
    *) echo "disable plan did not remove all workers" >&2; exit 1 ;;
esac

invoke='{"api_version":1,"event":"invoke","extension_id":"example-controller-service","revision":3,"enabled":true,"settings":{"service_enabled":true,"message":"Pong","interval_seconds":60},"reason":"invoke","method":"ping","request":{}}'
invoke_output=$(printf '%s' "$invoke" | "$binary" --controller)
case "$invoke_output" in
    *'"response":{"ok":true,"message":"Pong"'*) ;;
    *) echo "ping response is invalid" >&2; exit 1 ;;
esac
