#!/bin/bash
# Runs inside the emulator step: the test build used like a person would, then the release build opened once.
python3 qa/mac.py & mac=$!
sleep 2
python3 qa/drive.py out/debug.apk shots; result=$?
adb logcat -d -b crash > shots/crash.txt
if [ -f out/Samantha.apk ]; then
  adb uninstall com.nulljosh.samantha
  adb install out/Samantha.apk && adb shell am start -W -n com.nulljosh.samantha/.MainActivity
  sleep 6
  adb exec-out screencap -p > shots/release-build.png
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null; adb shell cat /sdcard/ui.xml | grep -q "Good " && echo "PASS the release build opens" || { echo "FAIL the release build opens"; result=1; }
fi
kill $mac
exit $result
