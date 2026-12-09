import os
import shutil
import sys
import winreg
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox


APP_NAME = "RjSi Client"
INSTALL_DIR = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "RjSi" / "RjSiClient"
REG_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\RjSi Client"


def remove_shortcuts():
    locations = [
        Path(os.environ["ProgramData"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Applications RjSi",
        Path(os.environ["PUBLIC"]) / "Desktop",
    ]
    for location in locations:
        if location.name == "Applications RjSi" and location.exists():
            shutil.rmtree(location, ignore_errors=True)
        if location.name == "Desktop" and (location / "RjSi Client.lnk").exists():
            (location / "RjSi Client.lnk").unlink()


def remove_uninstall_registry():
    try:
        winreg.DeleteKey(winreg.HKEY_LOCAL_MACHINE, REG_KEY)
    except OSError:
        pass


def main():
    app = QApplication(sys.argv)
    answer = QMessageBox.question(
        None,
        "Désinstaller RjSi Client",
        "Voulez-vous désinstaller RjSi Client et supprimer ses données locales ?",
    )
    if answer != QMessageBox.Yes:
        return 0

    os.system("taskkill /F /IM RjSiClient.exe >NUL 2>&1")
    remove_shortcuts()
    remove_uninstall_registry()

    local = Path(os.environ.get("LOCALAPPDATA", "")) / "RjSi"
    if local.exists():
        shutil.rmtree(local, ignore_errors=True)

    parent = INSTALL_DIR.parent
    if INSTALL_DIR.exists():
        shutil.rmtree(INSTALL_DIR, ignore_errors=True)
    if parent.exists():
        try:
            parent.rmdir()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
