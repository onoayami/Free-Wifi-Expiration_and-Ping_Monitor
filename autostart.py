"""ログイン時の自動起動と常時起動（終了しても再起動）を、macOS の LaunchAgent で実現する。

.app として起動された時だけ使う。手動で開かれた .app は LaunchAgent を登録して
起動を launchd に任せ、自分は終了する。以後は launchd がアプリを動かし続ける。
"""
import logging
import os
import plistlib
import subprocess
import sys
import time

LABEL = "com.onoayami.wifimonitor"
PLIST_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")
_ENV_FLAG = "WIFIMONITOR_LAUNCHD"

logger = logging.getLogger("wifimonitor")


def is_app():
    """ py2app で作った .app として動いているか """
    return getattr(sys, "frozen", None) == "macosx_app"


def is_managed():
    """ launchd から起動されたプロセスか """
    return os.environ.get(_ENV_FLAG) == "1"


def _executable():
    # py2app の sys.executable は同梱の python を指すため、.app 本体の実行ファイルを使う
    import AppKit
    return str(AppKit.NSBundle.mainBundle().executablePath())  # type: ignore[attr-defined]


def is_temporary_location():
    """ ダウンロード直後の隔離実行や、ディスクイメージ上など、登録しても次回使えない場所か """
    path = _executable()
    return "/AppTranslocation/" in path or path.startswith("/Volumes/")


def _target():
    return f"gui/{os.getuid()}/{LABEL}"


def _launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, timeout=10).returncode == 0


def _write_plist():
    """ 登録ファイルを書き出す。内容が変わったら True を返す """
    data = plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": [_executable()],
        "RunAtLoad": True,
        "KeepAlive": True,  # Quit や異常終了を問わず、終了したら再起動する
        "ProcessType": "Interactive",
        "LimitLoadToSessionType": "Aqua",
        "AssociatedBundleIdentifiers": [LABEL],
        "EnvironmentVariables": {_ENV_FLAG: "1", "LANG": "ja_JP.UTF-8"},
    })
    try:
        with open(PLIST_PATH, "rb") as f:
            if f.read() == data:
                return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(PLIST_PATH), exist_ok=True)
    with open(PLIST_PATH, "wb") as f:
        f.write(data)
    return True


def hand_over():
    """ LaunchAgent を登録し、launchd 側でアプリを起動する。成功したら呼び出し元は終了してよい """
    try:
        changed = _write_plist()
        if _launchctl("print", _target()):
            if not changed:
                return _launchctl("kickstart", _target())
            _launchctl("bootout", _target())
        # 直前の bootout が完了するまでは bootstrap が失敗するため、少し待って再試行する
        for _ in range(10):
            if _launchctl("bootstrap", f"gui/{os.getuid()}", PLIST_PATH):
                return True
            time.sleep(0.5)
        logger.warning("自動起動の登録に失敗しました")
    except Exception:
        logger.warning("自動起動の登録に失敗しました", exc_info=True)
    return False


def enable_while_managed():
    """ launchd から起動中に、自動起動を再びONにする """
    _write_plist()


def disable():
    """ 次回ログイン時から起動しないようにする（動作中のアプリは止めない） """
    try:
        os.remove(PLIST_PATH)
    except FileNotFoundError:
        pass


def stop_restarting():
    """ launchd の管理から外す。自動起動OFFで終了する時に呼ぶ（このプロセスも終了する） """
    subprocess.run(["launchctl", "bootout", _target()], capture_output=True, timeout=10, start_new_session=True)
