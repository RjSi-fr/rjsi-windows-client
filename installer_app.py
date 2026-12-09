import os
import shutil
import sys
import winreg
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


APP_NAME = "RjSi Client"
APP_VERSION = "1.20.0"
INSTALL_DIR = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "RjSi" / "RjSiClient"
UNINSTALL_EXE = INSTALL_DIR / "Uninstall.exe"


class InstallerWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setFixedSize(760, 430)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background: #1b2a4e;
                color: #e9eef9;
                border: 1px solid #405279;
            }
            QLabel {
                color: #c7d1e5;
                font-size: 15px;
            }
            QLineEdit {
                background: #26365e;
                color: #f5f7fb;
                border: 1px solid #405279;
                border-radius: 8px;
                min-height: 44px;
                padding: 0 12px;
            }
            QCheckBox {
                color: #d8dfef;
                font-size: 14px;
            }
            QPushButton {
                background: #26365e;
                color: #d8dfef;
                border: 1px solid #405279;
                border-radius: 8px;
                min-height: 42px;
                min-width: 150px;
                padding: 0 18px;
                font-size: 15px;
                font-weight: 600;
            }
        """)

        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        icon_path = base / "assets" / "RjSi.ico"

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        left = QVBoxLayout()
        left.setContentsMargins(28, 28, 28, 28)
        left.setAlignment(Qt.AlignCenter)
        left_logo = QLabel()
        left_logo.setPixmap(QIcon(str(icon_path)).pixmap(170, 170))
        left_logo.setAlignment(Qt.AlignCenter)
        left.addWidget(left_logo)

        right = QVBoxLayout()
        right.setContentsMargins(24, 24, 24, 24)
        right.setSpacing(16)

        title_row = QHBoxLayout()
        title = QLabel("Installation de RjSi Client")
        title.setStyleSheet("color: white; font-size: 26px; font-weight: 700;")
        title_row.addWidget(title)
        title_row.addStretch(1)
        close = QPushButton("×")
        close.setFixedSize(42, 42)
        close.setStyleSheet(
            "QPushButton { min-width: 42px; min-height: 42px; "
            "padding: 0; border: none; background: transparent; "
            "color: white; font-size: 22px; }"
            "QPushButton:hover { background: #26365e; }"
        )
        close.clicked.connect(self.reject)
        title_row.addWidget(close)
        right.addLayout(title_row)

        right.addWidget(QLabel(
            "Installez RjSi Client pour accéder à l'application web RjSi "
            "dans une fenêtre bureau dédiée."
        ))

        right.addWidget(QLabel("Emplacement d'installation"))
        self.install_path = QLineEdit(str(INSTALL_DIR))
        right.addWidget(self.install_path)

        self.desktop = QCheckBox("Créer une icône sur le Bureau")
        self.desktop.setChecked(True)
        right.addWidget(self.desktop)

        right.addStretch(1)

        actions = QHBoxLayout()
        actions.addStretch(1)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        install = QPushButton("Installer")
        install.setStyleSheet(
            "QPushButton { background: #4d63ff; color: white; border: none; }"
        )
        install.clicked.connect(self.install_application)
        actions.addWidget(install)
        right.addLayout(actions)

        root.addLayout(left, 38)
        root.addLayout(right, 62)

    def install_application(self):
        install_dir = Path(self.install_path.text().strip())
        if not install_dir:
            return

        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        source = base / "RjSiClient"
        if not source.exists():
            source = base / "RjSiClient"
        if not source.exists():
            return

        install_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, install_dir, dirs_exist_ok=True)

        exe = install_dir / "RjSiClient.exe"
        programs = Path(os.environ["ProgramData"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Applications RjSi"
        programs.mkdir(parents=True, exist_ok=True)
        self.create_shortcut(programs / "RjSi Client.lnk", exe)

        if self.desktop.isChecked():
            desktop = Path(os.environ["PUBLIC"]) / "Desktop"
            desktop.mkdir(parents=True, exist_ok=True)
            self.create_shortcut(desktop / "RjSi Client.lnk", exe)

        self.register_uninstall(install_dir, exe)
        uninstall_source = base / "uninstaller" / "Uninstall.exe"
        if uninstall_source.exists():
            shutil.copy2(uninstall_source, install_dir / "Uninstall.exe")
        self.accept()

    @staticmethod
    def create_shortcut(link_path, target):
        script = (
            "$shell=New-Object -ComObject WScript.Shell;"
            f"$shortcut=$shell.CreateShortcut('{str(link_path).replace(chr(39), chr(39) * 2)}');"
            f"$shortcut.TargetPath='{str(target).replace(chr(39), chr(39) * 2)}';"
            f"$shortcut.WorkingDirectory='{str(target.parent).replace(chr(39), chr(39) * 2)}';"
            "$shortcut.Save()"
        )
        os.system(f'powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "{script}"')

    @staticmethod
    def register_uninstall(install_dir, exe):
        key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\RjSi Client"
        key = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "RjSi")
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(exe))
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
        winreg.SetValueEx(
            key,
            "UninstallString",
            0,
            winreg.REG_SZ,
            f'"{exe.parent / "Uninstall.exe"}"',
        )
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.CloseKey(key)


def main():
    app = QApplication(sys.argv)
    window = InstallerWindow()
    window.exec()


if __name__ == "__main__":
    main()
