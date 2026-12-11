import os
import shutil
import sys
import winreg
import ctypes
import ctypes.wintypes
import winreg
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QObject, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QProgressBar,
    QWidget,
)


APP_NAME = "RjSi Client"
APP_VERSION = "1.38.0"
INSTALL_DIR = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "RjSi" / "RjSiClient"
UNINSTALL_EXE = INSTALL_DIR / "Uninstall.exe"


def resolve_asset(base, name):
    candidates = (
        base / "assets" / name,
        base / "RjSiClient" / "assets" / name,
        Path(__file__).resolve().parent / "assets" / name,
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[-1]


class CloseAppDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.confirmed = False
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setModal(True)
        self.setFixedSize(520, 220)
        self.setStyleSheet("""
            QDialog {
                background: #1b2a4e;
                color: #e9eef9;
                border: 1px solid #405279;
            }
            QLabel {
                color: #d8dfef;
                font-size: 16px;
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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 28)
        title = QLabel("Fermer RjSi Client")
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(title)
        message = QLabel(
            "L'application RjSi Client doit être fermée avant "
            "l'installation ou la mise à jour."
        )
        message.setWordWrap(True)
        layout.addWidget(message)
        layout.addStretch(1)
        actions = QHBoxLayout()
        actions.addStretch(1)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        continue_button = QPushButton("Continuer")
        continue_button.setStyleSheet(
            "QPushButton { background: #4d63ff; color: white; border: none; }"
        )
        continue_button.clicked.connect(self.accept_confirm)
        actions.addWidget(continue_button)
        layout.addLayout(actions)

    def accept_confirm(self):
        self.confirmed = True
        self.accept()


def get_previous_version():
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\RjSi Client",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "DisplayVersion")
            return str(value)
    except OSError:
        return None


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    if is_admin():
        return False
    executable = os.path.abspath(sys.argv[0])
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        executable,
        None,
        None,
        1,
    )
    return True


def create_shortcut(link_path, target):
    script = (
        "$shell=New-Object -ComObject WScript.Shell;"
        f"$shortcut=$shell.CreateShortcut('{str(link_path).replace(chr(39), chr(39) * 2)}');"
        f"$shortcut.TargetPath='{str(target).replace(chr(39), chr(39) * 2)}';"
        f"$shortcut.WorkingDirectory='{str(target.parent).replace(chr(39), chr(39) * 2)}';"
        "$shortcut.Save()"
    )
    os.system(f'powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "{script}"')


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


class InstallWorker(QObject):
    finished = Signal(bool, str)

    def __init__(self, install_dir, desktop, source, base):
        super().__init__()
        self.install_dir = install_dir
        self.desktop = desktop
        self.source = source
        self.base = base

    def run(self):
        try:
            os.system("taskkill /F /IM RjSiClient.exe >NUL 2>&1")
            import time
            time.sleep(1)
            self.install_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(self.source, self.install_dir, dirs_exist_ok=True)

            exe = self.install_dir / "RjSiClient.exe"
            programs = (
                Path(os.environ["ProgramData"])
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
                / "Applications RjSi"
            )
            programs.mkdir(parents=True, exist_ok=True)
            create_shortcut(programs / "RjSi Client.lnk", exe)

            if self.desktop:
                desktop = Path(os.environ["PUBLIC"]) / "Desktop"
                desktop.mkdir(parents=True, exist_ok=True)
                create_shortcut(desktop / "RjSi Client.lnk", exe)

            register_uninstall(self.install_dir, exe)
            uninstall_source = self.base / "uninstaller" / "Uninstall.exe"
            if uninstall_source.exists():
                shutil.copy2(uninstall_source, self.install_dir / "Uninstall.exe")
            self.finished.emit(True, str(exe))
        except Exception as error:
            self.finished.emit(False, str(error))


class InstallerWindow(QDialog):
    def __init__(self):
        super().__init__()
        previous_version = get_previous_version()
        self.is_update = previous_version is not None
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
        artwork_path = resolve_asset(base, "RjSi-Installer-Artwork.png")

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        left = QVBoxLayout()
        left.setContentsMargins(28, 28, 28, 28)
        left.setAlignment(Qt.AlignCenter)
        left_logo = QLabel()
        left_logo.setFixedSize(230, 360)
        left_logo.setPixmap(
            QPixmap(str(artwork_path)).scaled(
                230,
                360,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )
        left_logo.setAlignment(Qt.AlignCenter)
        left.addWidget(left_logo)

        right = QVBoxLayout()
        right.setContentsMargins(24, 24, 24, 24)
        right.setSpacing(16)

        title_row = QHBoxLayout()
        title = QLabel(
            f"Mise à jour de RjSi Client"
            if self.is_update
            else "Installation de RjSi Client"
        )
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

        self.description = QLabel(
            f"Une version précédente ({previous_version}) est déjà installée. "
            "L'application RjSiClient sera fermée avant la mise à jour."
            if self.is_update
            else "Installez RjSi Client pour accéder à l'application web RjSi "
                 "dans une fenêtre bureau dédiée."
        )
        self.description.setWordWrap(True)
        self.description.setFixedHeight(54)
        right.addWidget(self.description)

        self.install_path_label = QLabel("Emplacement d'installation")
        right.addWidget(self.install_path_label)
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
        install = QPushButton("Mettre à jour" if self.is_update else "Installer")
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

        confirmation = CloseAppDialog(self)
        confirmation.exec()
        if not confirmation.confirmed:
            return

        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        source = base / "RjSiClient"
        if not source.exists():
            source = base / "RjSiClient"
        if not source.exists():
            return

        self.install_path_label.hide()
        self.install_path.hide()
        self.desktop.hide()
        self.description.hide()

        cancel_button = None
        for button in self.findChildren(QPushButton):
            if button.text() in ("Annuler", "Cancel", "Installer", "Mettre à jour"):
                button.hide()
            if button.text() == "Annuler":
                cancel_button = button
        if hasattr(self, "status_label"):
            self.status_label.setText("Installation en cours...")
        else:
            self.status_label = QLabel("Installation en cours...")
            self.layout().itemAt(1).layout().insertWidget(
                self.layout().itemAt(1).layout().count() - 1,
                self.status_label,
            )
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(8)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar { background: #26365e; border: none; border-radius: 4px; }"
            "QProgressBar::chunk { background: #4d63ff; border-radius: 4px; }"
        )
        right_layout = self.layout().itemAt(1).layout()
        right_layout.insertWidget(right_layout.count() - 1, self.progress)

        self.install_thread = QThread(self)
        self.install_worker = InstallWorker(
            install_dir,
            self.desktop.isChecked(),
            source,
            base,
        )
        self.install_worker.moveToThread(self.install_thread)
        self.install_thread.started.connect(self.install_worker.run)
        self.install_worker.finished.connect(self.install_finished)
        self.install_thread.start()

    def install_finished(self, success, message):
        self.install_thread.quit()
        self.install_thread.wait()
        if success:
            self.status_label.setText("✓  Installation terminée avec succès.")
            self.status_label.setStyleSheet(
                "color: #7ee787; font-size: 20px; font-weight: 700;"
            )
            if hasattr(self, "progress"):
                self.progress.hide()
                self.progress.setParent(None)
            for button in self.findChildren(QPushButton):
                button.hide()
            for button in self.findChildren(QPushButton):
                if button.text() == "×":
                    button.show()
            right_layout = self.layout().itemAt(1).layout()
            self.launch_app = QCheckBox("Lancer RjSi Client")
            self.launch_app.setChecked(True)
            right_layout.insertWidget(right_layout.count(), self.launch_app)

            final_button = QPushButton("Terminer")
            final_button.setStyleSheet(
                "QPushButton { background: #4d63ff; color: white; border: none; "
                "border-radius: 8px; min-height: 42px; min-width: 150px; }"
            )
            final_button.clicked.connect(
                lambda: self.finish_installation(message)
            )
            right_layout.addWidget(final_button)
        else:
            for button in self.findChildren(QPushButton):
                button.setEnabled(True)
            self.status_label.setText(f"Erreur d'installation : {message}")

    def finish_installation(self, executable):
        if getattr(self, "launch_app", None) and self.launch_app.isChecked():
            try:
                subprocess.Popen(
                    [executable],
                    cwd=str(Path(executable).parent),
                    creationflags=(
                        subprocess.DETACHED_PROCESS
                        | subprocess.CREATE_NEW_PROCESS_GROUP
                        if hasattr(subprocess, "DETACHED_PROCESS")
                        else 0
                    ),
                )
            except Exception as error:
                print(f"Impossible de lancer RjSi Client : {error}")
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
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    splash = QDialog()
    splash.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
    splash.setFixedSize(520, 320)
    splash.setStyleSheet("QDialog { background: #1b2a4e; color: white; border: 1px solid #405279; }")
    splash_layout = QVBoxLayout(splash)
    splash_layout.setContentsMargins(36, 18, 36, 18)
    splash_layout.setAlignment(Qt.AlignCenter)
    splash_layout.setSpacing(8)

    splash_content = QWidget()
    splash_content_layout = QVBoxLayout(splash_content)
    splash_content_layout.setContentsMargins(0, 0, 0, 0)
    splash_content_layout.setSpacing(8)
    splash_content_layout.setAlignment(Qt.AlignCenter)

    splash_logo = QLabel()
    logo_path = resolve_asset(base, "RjSi-Logo-Transparent.png")
    splash_logo.setFixedSize(150, 150)
    splash_logo.setPixmap(
        QPixmap(str(logo_path)).scaled(
            150,
            150,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
    )
    splash_logo.setAlignment(Qt.AlignCenter)
    splash_content_layout.addWidget(splash_logo)

    splash_title = QLabel("RjSi Client")
    splash_title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
    splash_title.setAlignment(Qt.AlignCenter)
    splash_content_layout.addWidget(splash_title)

    splash_layout.addWidget(splash_content)
    splash_status = QLabel("Préparation de l'installation...")
    splash_status.setAlignment(Qt.AlignCenter)
    splash_layout.addWidget(splash_status)
    splash_spinner = QProgressBar()
    splash_spinner.setRange(0, 0)
    splash_spinner.setFixedHeight(8)
    splash_spinner.setTextVisible(False)
    splash_spinner.setStyleSheet(
        "QProgressBar { background: #26365e; border: none; border-radius: 4px; }"
        "QProgressBar::chunk { background: #4d63ff; border-radius: 4px; }"
    )
    splash_layout.addWidget(splash_spinner)
    splash.show()
    app.processEvents()

    if relaunch_as_admin():
        return 0

    window = InstallerWindow()
    QTimer.singleShot(900, lambda: (splash.close(), window.show()))
    return app.exec()


if __name__ == "__main__":
    main()
