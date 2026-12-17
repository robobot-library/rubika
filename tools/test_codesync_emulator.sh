#!/usr/bin/env bash
set -Eeuo pipefail

PACKAGE="com.codesync.messenger"
APK="dist/CodeSync.apk"
LOG="dist/CodeSync-emulator.log"
PID_FILE="dist/CodeSync-emulator.pid"
SCREENSHOT="dist/CodeSync-emulator.png"

mkdir -p dist

capture_log() {
  adb logcat -d -t 20000 > "$LOG" 2>/dev/null || true
}
trap capture_log EXIT

test -s "$APK"
adb wait-for-device
adb install -r "$APK"
adb shell monkey -p "$PACKAGE" 1
sleep 20

APP_PID="$(adb shell pidof "$PACKAGE" 2>/dev/null | tr -d '\r' || true)"
printf '%s\n' "$APP_PID" > "$PID_FILE"
adb exec-out screencap -p > "$SCREENSHOT" || rm -f "$SCREENSHOT"
capture_log

if [[ -z "$APP_PID" ]]; then
  echo "CodeSync process is not alive after launch; recent crash diagnostics:"
  grep -E -i -C 8 "FATAL EXCEPTION|AndroidRuntime|am_crash|am_anr|Process: com\.codesync|Fatal signal|UnsatisfiedLinkError|ClassNotFoundException|NoClassDefFoundError" "$LOG" | tail -n 240 || true
  echo "Full logcat saved to $LOG"
  exit 1
fi

if grep -Fq "FATAL EXCEPTION" "$LOG"; then
  grep -E -i -C 8 "FATAL EXCEPTION|AndroidRuntime|am_crash|Process: com\.codesync" "$LOG" | tail -n 240 || true
  echo "CodeSync reported a fatal exception during emulator startup"
  exit 1
fi

echo "CodeSync installed, launched, and remained alive after emulator startup."
echo "Startup screenshot: $SCREENSHOT"
