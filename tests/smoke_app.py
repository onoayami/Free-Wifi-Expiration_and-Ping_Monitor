"""/Applications の Wi-Fi Monitor.app を実際に動かし、自動起動まわりを確認する（CI用）。

実行中のユーザーの設定ファイルとLaunchAgentを書き換えるため、普段使いのMacでは実行しないこと。
"""
import json
import os
import re
import signal
import subprocess
import time

import AppKit

ID = "com.onoayami.wifimonitor"
TARGET = f"gui/{os.getuid()}/{ID}"
PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{ID}.plist")
SETTINGS = os.path.expanduser("~/.wifimonitor_settings.json")


def agent_pid():
    r = subprocess.run(["launchctl", "print", TARGET], capture_output=True, text=True)
    m = re.search(r"^\tpid = (\d+)", r.stdout, re.M)
    return int(m.group(1)) if m else None


def all_pids():
    r = subprocess.run(["pgrep", "-f", "Wi-Fi Monitor.app/Contents/MacOS"], capture_output=True, text=True)
    return [int(p) for p in r.stdout.split()]


def wait(what, cond, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        if v := cond():
            print("OK:", what, v, flush=True)
            return v
        time.sleep(0.5)
    subprocess.run(["launchctl", "print", TARGET])
    raise SystemExit(f"NG: {what} / pids={all_pids()}")


def running_app(pid):
    return AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)


def quit_app(pid):
    """ メニューの Quit と同じ NSApplication の終了処理を通す """
    wait("起動完了", lambda: (a := running_app(pid)) and a.isFinishedLaunching())
    time.sleep(3)
    assert running_app(pid).terminate()


def open_app():
    subprocess.run(["open", "/Applications/Wi-Fi Monitor.app"], check=True)


open_app()
pid = wait("開くだけで launchd に登録される", agent_pid)
wait("二重起動しない", lambda: all_pids() == [pid])
wait("起動完了", lambda: (a := running_app(pid)) and a.isFinishedLaunching())
assert running_app(pid).activationPolicy() == AppKit.NSApplicationActivationPolicyAccessory, "Dockに表示される"
print("OK: Dockに表示されない")
time.sleep(15)
assert agent_pid() == pid, "起動後に落ちている"
subprocess.run(["screencapture", "-x", "screen.png"])

quit_app(pid)
pid2 = wait("Quit 後に再起動する", lambda: (p := agent_pid()) and p != pid and p)
time.sleep(12)
os.kill(pid2, signal.SIGKILL)
pid3 = wait("強制終了後に再起動する", lambda: (p := agent_pid()) and p != pid2 and p)

open_app()
time.sleep(5)
wait("開き直しても二重起動しない", lambda: all_pids() == [pid3])

# 自動起動OFF: 設定をOFFにして再起動させ、その状態で Quit する
with open(SETTINGS, "w") as f:
    json.dump({"auto_start_enabled": False}, f)
time.sleep(8)
os.kill(pid3, signal.SIGKILL)
pid4 = wait("OFF設定で起動", lambda: (p := agent_pid()) and p != pid3 and p)
os.remove(PLIST)
quit_app(pid4)
wait("OFFなら終了したままになる", lambda: not all_pids())
time.sleep(15)
assert not all_pids(), "OFFなのに再起動した"

open_app()
pid5 = wait("OFFでも手動で起動できる", lambda: all_pids())[0]
time.sleep(5)
assert agent_pid() is None and not os.path.exists(PLIST), "OFFなのに登録された"
quit_app(pid5)
wait("手動起動分も終了する", lambda: not all_pids())
