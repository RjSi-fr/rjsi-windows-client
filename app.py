import ctypes
import ctypes.wintypes
import json
import os
import sys
import subprocess
import tempfile
import urllib.request
import re
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QByteArray, QUrl, Qt, QSize, QEvent, QRect, QTimer
from PySide6.QtGui import QAction, QIcon, QCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QVBoxLayout,
    QWidget,
    QApplication,
    QPushButton,
    QPlainTextEdit,
    QSplashScreen,
    QComboBox,
)
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest


APP_VERSION = "1.42.0"
SITE_URL = "https://rjsi.fr/"

TEXTS = {
    "fr": {
        "settings": "Réglages",
        "about": "À propos",
        "home": "Revenir à la page principale",
        "minimize": "Réduire",
        "fullscreen": "Plein écran",
        "exit_fullscreen": "Quitter le plein écran",
        "close": "Fermer",
        "save": "Enregistrer",
        "reset": "Réinitialiser",
        "language": "Langue de l'interface",
        "username": "Identifiant ou e-mail",
        "password": "Mot de passe",
        "auto_login": "Se connecter automatiquement",
        "check_updates": "Vérifier les mises à jour",
        "update_checking": "Mise à jour : vérification en cours...",
        "update_latest": "Vous utilisez la dernière version.",
        "update_manual": "Mise à jour",
        "update_available": "Mise à jour disponible",
        "later": "Plus tard",
        "install": "Télécharger et installer",
    },
    "en": {
        "settings": "Settings",
        "about": "About",
        "home": "Return to the main page",
        "minimize": "Minimize",
        "fullscreen": "Fullscreen",
        "exit_fullscreen": "Exit fullscreen",
        "close": "Close",
        "save": "Save Changes",
        "reset": "Reset",
        "language": "Interface language",
        "username": "Username or email",
        "password": "Password",
        "auto_login": "Sign in automatically",
        "check_updates": "Check for updates",
        "update_checking": "Update: checking...",
        "update_latest": "You are using the latest version.",
        "update_manual": "Update",
        "update_available": "Update available",
        "later": "Later",
        "install": "Download and install",
    },
}


class DataStore:
    def __init__(self):
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        self.directory = base / "RjSi"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.credentials_file = self.directory / "credentials.bin"
        self.preference_file = self.directory / "login-preference.bin"
        self.language_file = self.directory / "language.txt"

    @staticmethod
    def protect(data: bytes) -> bytes:
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte)),
            ]

        buffer = ctypes.create_string_buffer(data)
        source = DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        destination = DATA_BLOB()
        if not ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(source),
            None,
            None,
            None,
            None,
            0,
            ctypes.byref(destination),
        ):
            raise ctypes.WinError()
        result = ctypes.string_at(destination.pbData, destination.cbData)
        ctypes.windll.kernel32.LocalFree(destination.pbData)
        return result

    @staticmethod
    def unprotect(data: bytes) -> bytes:
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte)),
            ]

        buffer = ctypes.create_string_buffer(data)
        source = DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        destination = DATA_BLOB()
        if not ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(source),
            None,
            None,
            None,
            None,
            0,
            ctypes.byref(destination),
        ):
            raise ctypes.WinError()
        result = ctypes.string_at(destination.pbData, destination.cbData)
        ctypes.windll.kernel32.LocalFree(destination.pbData)
        return result

    def save_credentials(self, username: str, password: str, auto_login: bool):
        payload = json.dumps(
            {"username": username, "password": password, "auto_login": auto_login},
            ensure_ascii=False,
        ).encode("utf-8")
        self.credentials_file.write_bytes(self.protect(payload))

    def load_credentials(self):
        if not self.credentials_file.exists():
            return None
        try:
            payload = self.unprotect(self.credentials_file.read_bytes())
            return json.loads(payload.decode("utf-8"))
        except Exception:
            return None

    def save_preference(self, method: str):
        payload = json.dumps({"method": method}, ensure_ascii=False).encode("utf-8")
        self.preference_file.write_bytes(self.protect(payload))

    def load_preference(self):
        if not self.preference_file.exists():
            return None
        try:
            payload = self.unprotect(self.preference_file.read_bytes())
            return json.loads(payload.decode("utf-8")).get("method")
        except Exception:
            return None

    def reset(self):
        for path in (self.credentials_file, self.preference_file):
            if path.exists():
                path.unlink()

    def load_language(self):
        try:
            value = self.language_file.read_text(encoding="utf-8").strip().lower()
            return "en" if value == "en" else "fr"
        except Exception:
            return "fr"

    def save_language(self, language):
        self.language_file.write_text(
            "en" if language == "en" else "fr",
            encoding="utf-8",
        )


class SecurePage(QWebEnginePage):
    ALLOWED_HOSTS = {
        "rjsi.fr",
        "accounts.google.com",
        "login.microsoftonline.com",
        "login.live.com",
    }

    def acceptNavigationRequest(self, url, _navigation_type, is_main_frame):
        host = url.host().lower()
        if host in self.ALLOWED_HOSTS or host.endswith(".rjsi.fr"):
            return True
        if host.endswith(".google.com") or host.endswith(".microsoft.com"):
            return True
        if is_main_frame:
            show_message(None, "Navigation bloquée", f"Le domaine '{host}' n'est pas autorisé.")
        return False


class RjsiMessageDialog(QDialog):
    def __init__(self, title, message, parent=None, confirm=False, language="fr"):
        super().__init__(parent)
        self.confirmed = False
        self.language = language
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setModal(True)
        self.setFixedSize(520, 220)
        self.setStyleSheet("""
            QDialog {
                background: #1b2a4e;
                color: #e9eef9;
                border: 1px solid #405279;
                border-radius: 8px;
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
        layout.setSpacing(18)
        heading = QLabel(title)
        heading.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(heading)
        body = QLabel(message)
        body.setWordWrap(True)
        layout.addWidget(body)
        layout.addStretch(1)
        actions = QHBoxLayout()
        actions.addStretch(1)
        if confirm:
            cancel = QPushButton(TEXTS[self.language]["close"])
            cancel.clicked.connect(self.reject)
            actions.addWidget(cancel)
            accept = QPushButton(TEXTS[self.language]["reset"])
            accept.setStyleSheet(
                "QPushButton { background: #4d63ff; color: white; border: none; }"
            )
            accept.clicked.connect(self.accept_confirm)
            actions.addWidget(accept)
        else:
            close = QPushButton(TEXTS[self.language]["close"])
            close.clicked.connect(self.accept)
            actions.addWidget(close)
        layout.addLayout(actions)

    def accept_confirm(self):
        self.confirmed = True
        self.accept()


def show_message(parent, title, message, confirm=False):
    language = getattr(parent, "language", "fr") if parent else "fr"
    dialog = RjsiMessageDialog(title, message, parent, confirm, language)
    dialog.exec()
    return dialog.confirmed


GITHUB_RELEASES_API = (
    "https://api.github.com/repos/RjSi-fr/rjsi-windows-client/releases/latest"
)
GITHUB_RELEASES_LIST_API = (
    "https://api.github.com/repos/RjSi-fr/rjsi-windows-client/releases"
)


def parse_version(value):
    numbers = re.findall(r"\d+", value or "")
    while len(numbers) < 3:
        numbers.append("0")
    return tuple(int(number) for number in numbers[:3])


def log_update_event(message):
    try:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        directory = base / "RjSi"
        directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with (directory / "update.log").open("a", encoding="utf-8") as log:
            log.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass


def fetch_latest_release():
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "RjSi-Client-Updater",
    }

    try:
        request = urllib.request.Request(
            GITHUB_RELEASES_API,
            headers=headers,
        )
        with urllib.request.urlopen(request, timeout=6) as response:
            release = json.loads(response.read().decode("utf-8"))
            if not release.get("draft") and not release.get("prerelease"):
                return release
    except Exception:
        pass

    request = urllib.request.Request(
        GITHUB_RELEASES_LIST_API,
        headers=headers,
    )
    with urllib.request.urlopen(request, timeout=6) as response:
        releases = json.loads(response.read().decode("utf-8"))
    for release in releases:
        if not release.get("draft") and not release.get("prerelease"):
            return release
    raise RuntimeError("Aucune Release publiée trouvée.")


class UpdateDialog(RjsiMessageDialog):
    def __init__(self, release, parent=None, language="fr"):
        self.language = language
        latest_version = release["tag_name"].lstrip("v")
        release_body = (release.get("body") or "").strip()
        release_body = re.sub(
            r"\*\*Full Changelog\*\*:.*",
            "",
            release_body,
            flags=re.DOTALL,
        ).strip()
        details = release_body or (
            "Corrections générales et améliorations de stabilité."
        )
        notes = (
            "MODIFICATIONS EN FRANÇAIS\n"
            f"{details}\n\n"
            "ENGLISH CHANGES\n"
            "General fixes and stability improvements."
        )
        heading = (
            f"Mise à jour {latest_version}"
            if language == "fr"
            else f"Update {latest_version}"
        )
        message = (
            f"Une nouvelle version de RjSi Client est disponible (actuelle : {APP_VERSION})."
            if language == "fr"
            else f"A new RjSi Client version is available (current: {APP_VERSION})."
        )
        super().__init__(
            heading,
            message,
            parent,
            confirm=False,
        )
        self.release = release
        self.setFixedSize(760, 480)

        layout = self.layout()
        heading_label = layout.itemAt(0).widget()
        if heading_label:
            layout.removeWidget(heading_label)
            heading_label.setParent(None)

        heading_row = QHBoxLayout()
        logo_path = (
            Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
            / "assets"
            / "RjSi-Logo-Transparent.png"
        )
        if not logo_path.exists():
            logo_path = Path(__file__).resolve().parent / "assets" / "RjSi-Logo-Transparent.png"
        logo_label = QLabel()
        logo_label.setFixedSize(58, 58)
        logo_label.setPixmap(
            QIcon(str(logo_path)).pixmap(58, 58)
        )
        logo_label.setAlignment(Qt.AlignCenter)
        heading_row.addWidget(logo_label)

        heading_title = QLabel(heading)
        heading_title.setStyleSheet("color: white; font-size: 26px; font-weight: 700;")
        heading_row.addWidget(heading_title)
        heading_row.addStretch(1)
        layout.insertLayout(0, heading_row)

        changelog = QPlainTextEdit()
        changelog.setPlainText(notes)
        changelog.setReadOnly(True)
        changelog.setStyleSheet("""
            QPlainTextEdit {
                background: #26365e;
                color: #d8dfef;
                border: 1px solid #405279;
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }
        """)
        layout.insertWidget(layout.count() - 2, changelog)

        for button in self.findChildren(QPushButton):
            button.hide()

        actions_layout = QHBoxLayout()
        actions_layout.addStretch(1)
        later = QPushButton("Plus tard" if self.language == "fr" else "Later")
        later.clicked.connect(self.reject)
        actions_layout.addWidget(later)
        install = QPushButton(
            "Télécharger et installer"
            if self.language == "fr"
            else "Download and install"
        )
        install.setStyleSheet(
            "QPushButton { background: #4d63ff; color: white; border: none; }"
        )
        install.clicked.connect(self.accept_confirm)
        actions_layout.addWidget(install)
        layout.addLayout(actions_layout)

        self.download_status = None
        self.download_progress = None
        install.clicked.disconnect()
        install.clicked.connect(self.start_download)

    def start_download(self):
        for button in self.findChildren(QPushButton):
            button.hide()

        layout = self.layout()
        self.download_status = QLabel(
            "Téléchargement de la mise à jour..."
            if self.language == "fr"
            else "Downloading update..."
        )
        self.download_status.setStyleSheet(
            "color: #d8dfef; font-size: 15px;"
        )
        self.download_progress = QProgressBar()
        self.download_progress.setRange(0, 0)
        self.download_progress.setFixedHeight(8)
        self.download_progress.setTextVisible(False)
        self.download_progress.setStyleSheet(
            "QProgressBar { background: #26365e; border: none; border-radius: 4px; }"
            "QProgressBar::chunk { background: #4d63ff; border-radius: 4px; }"
        )
        layout.insertWidget(layout.count() - 1, self.download_status)
        layout.insertWidget(layout.count() - 1, self.download_progress)

        import threading

        def worker():
            download_and_install_update(self.release, self.parent(), threaded=True)

        threading.Thread(target=worker, daemon=True).start()


def download_and_install_update(release, parent=None, threaded=False):
    assets = release.get("assets") or []
    setup_asset = next(
        (
            asset
            for asset in assets
            if str(asset.get("name", "")).lower().endswith(".exe")
            and "setup" in str(asset.get("name", "")).lower()
        ),
        None,
    )
    if setup_asset is None:
        show_message(parent, "Mise à jour indisponible", "Aucun programme d'installation n'est joint à cette version.")
        return

    download_dir = tempfile.mkdtemp(prefix="RjSi-update-")
    installer_path = Path(download_dir) / setup_asset["name"]
    try:
        urllib.request.urlretrieve(
            setup_asset["browser_download_url"],
            str(installer_path),
        )
    except Exception as error:
        message = f"Impossible de télécharger la mise à jour : {error}"
        if threaded:
            QTimer.singleShot(
                0,
                lambda: show_message(parent, "Échec du téléchargement", message),
            )
        else:
            show_message(parent, "Échec du téléchargement", message)
        return

    def launch():
        try:
            QApplication.closeAllWindows()
            QApplication.processEvents()

            helper_path = Path(download_dir) / "update.cmd"
            helper_path.write_text(
                "@echo off\r\n"
                ":wait\r\n"
                "tasklist /FI \"IMAGENAME eq RjSiClient.exe\" 2>NUL | find /I /N \"RjSiClient.exe\">NUL\r\n"
                "if \"%ERRORLEVEL%\"==\"0\" (\r\n"
                "  timeout /t 1 /nobreak >NUL\r\n"
                "  goto wait\r\n"
                ")\r\n"
                f"\"{installer_path}\" /NORESTART /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS\r\n",
                encoding="utf-8",
            )
            subprocess.Popen(
                ["cmd.exe", "/C", str(helper_path)],
                cwd=str(download_dir),
                creationflags=(
                    subprocess.CREATE_NEW_PROCESS_GROUP
                    | subprocess.DETACHED_PROCESS
                    if hasattr(subprocess, "DETACHED_PROCESS")
                    else 0
                ),
            )
            QTimer.singleShot(250, QApplication.quit)
        except Exception as error:
            show_message(parent, "Échec de l'installation", f"Impossible de lancer l'installation : {error}")

    if threaded:
        QTimer.singleShot(0, launch)
    else:
        launch()


class SettingsDialog(QDialog):
    def __init__(self, store: DataStore, parent=None):
        super().__init__(parent)
        self.store = store
        self.language = store.load_language()
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setWindowTitle("Réglages de connexion")
        self.setModal(False)
        self.setMinimumSize(720, 360)
        self.setStyleSheet("""
            QDialog {
                background: #1b2a4e;
                color: #e9eef9;
            }
            QLabel {
                color: #b7c2d8;
                font-size: 14px;
            }
            QLineEdit {
                background: #26365e;
                color: #f5f7fb;
                border: 1px solid #405279;
                border-radius: 8px;
                min-height: 44px;
                padding: 0 12px;
                selection-background-color: #4d63ff;
            }
            QCheckBox {
                color: #d8dfef;
                spacing: 8px;
            }
            QComboBox {
                background: #26365e;
                color: #f5f7fb;
                border: 1px solid #405279;
                border-radius: 8px;
                min-height: 44px;
                min-width: 180px;
                padding: 0 12px;
            }
            QComboBox::drop-down {
                border: none;
                width: 32px;
            }
            QComboBox QAbstractItemView {
                background: #26365e;
                color: #f5f7fb;
                border: 1px solid #405279;
                selection-background-color: #4d63ff;
                selection-color: white;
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
            QPushButton[text="Enregistrer"] {
                background: #4d63ff;
                color: white;
                border: none;
            }
        """)

        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.auto_login = QCheckBox(TEXTS[self.language]["auto_login"])
        self.auto_login.setChecked(True)

        credentials = store.load_credentials()
        if credentials:
            self.username.setText(credentials.get("username", ""))
            self.password.setText(credentials.get("password", ""))
            self.auto_login.setChecked(credentials.get("auto_login", True))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 28)
        layout.setSpacing(14)
        title = QLabel(TEXTS[self.language]["settings"])
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(title)

        language_row = QHBoxLayout()
        language_label = QLabel(TEXTS[self.language]["language"])
        self.language_combo = QComboBox()
        self.language_combo.addItem("Français", "fr")
        self.language_combo.addItem("English", "en")
        for index in range(self.language_combo.count()):
            if self.language_combo.itemData(index) == self.language:
                self.language_combo.setCurrentIndex(index)
                break
        language_row.addWidget(language_label)
        language_row.addStretch(1)
        language_row.addWidget(self.language_combo)
        layout.addLayout(language_row)

        fields = QHBoxLayout()
        fields.setSpacing(18)
        left = QVBoxLayout()
        left.addWidget(QLabel(TEXTS[self.language]["username"]))
        left.addWidget(self.username)
        right = QVBoxLayout()
        right.addWidget(QLabel(TEXTS[self.language]["password"]))
        right.addWidget(self.password)
        fields.addLayout(left)
        fields.addLayout(right)
        layout.addLayout(fields)
        layout.addWidget(self.auto_login)
        layout.addStretch(1)

        buttons = QDialogButtonBox()
        close = buttons.addButton(TEXTS[self.language]["close"], QDialogButtonBox.RejectRole)
        reset = buttons.addButton(TEXTS[self.language]["reset"], QDialogButtonBox.ActionRole)
        save = buttons.addButton(TEXTS[self.language]["save"], QDialogButtonBox.AcceptRole)
        reset.setStyleSheet(
            "QPushButton { min-width: 150px; background: #26365e; "
            "border: 1px solid #405279; }"
        )
        save.setStyleSheet(
            "QPushButton { min-width: 170px; background: #4d63ff; "
            "color: white; border: none; }"
        )
        buttons.setCenterButtons(False)
        close.clicked.connect(self.reject)
        buttons.accepted.connect(self.save)
        reset.clicked.connect(self.reset)
        layout.addWidget(buttons)

    def save(self):
        language = self.language_combo.currentData()
        language_changed = language != self.store.load_language()
        old_credentials = self.store.load_credentials() or {}
        username = self.username.text().strip()
        password = self.password.text()
        auto_login = self.auto_login.isChecked()
        credentials_changed = (
            not old_credentials
            or old_credentials.get("username") != username
            or old_credentials.get("password") != password
            or old_credentials.get("auto_login") != auto_login
        )

        if language_changed:
            self.store.save_language(language)
        parent = self.parent()
        if hasattr(parent, "apply_language") and language_changed:
            parent.apply_language(language)

        if credentials_changed and (not username or not password):
            show_message(self, "Informations manquantes", "Renseignez l'identifiant et le mot de passe.")
            return
        if credentials_changed:
            self.store.save_credentials(username, password, auto_login)
            self.store.save_preference("email")

        if language_changed and credentials_changed:
            message = (
                "Langue et identifiants enregistrés."
                if language == "fr"
                else "Language and credentials saved."
            )
        elif language_changed:
            message = (
                "Langue enregistrée."
                if language == "fr"
                else "Language saved."
            )
        elif credentials_changed:
            message = (
                "Identifiants enregistrés et chiffrés."
                if language == "fr"
                else "Credentials saved and encrypted."
            )
        else:
            message = (
                "Aucune modification à enregistrer."
                if language == "fr"
                else "No changes to save."
            )
        show_message(self, TEXTS[language]["settings"], message)
        self.accept()

    def reset(self):
        confirmed = show_message(
            self,
            "Réinitialisation",
            "Effacer les identifiants, la méthode mémorisée et les cookies du site ?",
            confirm=True,
        )
        if confirmed:
            self.store.reset()
            self.username.clear()
            self.password.clear()
            self.auto_login.setChecked(True)
            parent = self.parent()
            if hasattr(parent, "reset_browser"):
                parent.reset_browser()


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.language = parent.language if parent and hasattr(parent, "language") else "fr"
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setWindowTitle("À propos")
        self.setModal(False)
        self.setMinimumSize(720, 360)
        self.setStyleSheet("""
            QDialog {
                background: #1b2a4e;
                color: #e9eef9;
            }
            QLabel {
                color: #b7c2d8;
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
        layout.setSpacing(14)
        title = QLabel(TEXTS[self.language]["about"])
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(title)
        layout.addWidget(QLabel("RjSi Client"))
        if self.language == "en":
            description_text = (
                "Desktop application dedicated to the RjSi web application.\n\n"
                "It opens rjsi.fr in a secure Chromium browser, remembers "
                "the selected sign-in method and encrypts credentials with Windows DPAPI."
            )
        else:
            description_text = (
                "Application bureau dédiée à l'application web RjSi.\n\n"
                "Elle ouvre rjsi.fr dans un navigateur Chromium sécurisé, "
                "mémorise la méthode de connexion choisie et chiffre les "
                "identifiants avec DPAPI Windows."
            )
        description = QLabel(description_text)
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addWidget(QLabel(f"{'Version' if self.language == 'fr' else 'Version'} {APP_VERSION}"))
        layout.addWidget(QLabel("https://rjsi.fr"))
        status_text = (
            "Dernière vérification : vérification au lancement."
            if self.language == "fr"
            else "Last check: checking at startup."
        )
        self.update_status = QLabel(status_text)
        self.update_status.setWordWrap(True)
        layout.addWidget(self.update_status)
        layout.addStretch(1)
        update_button = QPushButton(TEXTS[self.language]["check_updates"])
        update_button.clicked.connect(self.check_updates)
        close = QPushButton(TEXTS[self.language]["close"])
        close.setFixedWidth(150)
        close.clicked.connect(self.accept)
        actions = QHBoxLayout()
        actions.addStretch(1)
        actions.addWidget(update_button)
        actions.addWidget(close)
        layout.addLayout(actions)

    def check_updates(self):
        parent = self.parent()
        if hasattr(parent, "check_updates"):
            parent.check_updates(manual=True)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = DataStore()
        self.language = self.store.load_language()
        self.login_method = self.store.load_preference()
        self.credentials_applied = False
        self._update_in_progress = False

        self.setWindowTitle("RjSi")
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setMinimumSize(800, 600)
        screen_geometry = self.screen().availableGeometry()
        normal_width = min(1180, screen_geometry.width())
        normal_height = min(720, screen_geometry.height())
        normal_x = screen_geometry.x() + (screen_geometry.width() - normal_width) // 2
        normal_y = screen_geometry.y() + (screen_geometry.height() - normal_height) // 2
        from PySide6.QtCore import QRect
        self._normal_geometry = QRect(normal_x, normal_y, normal_width, normal_height)
        self.showMaximized()
        self._resize_border = 8
        self._last_resize_edge = None
        QApplication.instance().installEventFilter(self)
        assets_directory = (
            Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
            / "assets"
        )
        self.setWindowIcon(QIcon(str(assets_directory / "RjSi.ico")))

        title_bar = QWidget()
        title_bar.setFixedHeight(42)
        title_bar.setStyleSheet("background: #111827;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(10, 0, 0, 0)
        title_layout.setSpacing(0)

        logo_label = QLabel()
        logo_label.setPixmap(
            QIcon(str(assets_directory / "RjSi.ico")).pixmap(26, 26)
        )
        title_layout.addWidget(logo_label)
        title_label = QLabel("RjSi")
        title_label.setStyleSheet(
            "color: #F9FAFB; font-size: 15px; font-weight: 600;"
        )
        title_layout.addWidget(title_label)
        title_layout.addStretch(1)

        button_style = (
            "QPushButton { color: white; background: #111827; border: none;"
            "padding: 12px; }"
            "QPushButton:hover { background: #1f2937; }"
        )

        self.home_button = QPushButton()
        home = self.home_button
        home.setFixedSize(42, 42)
        home.setIcon(QIcon(str(assets_directory / "icons" / "ri--refresh-line.svg")))
        home.setIconSize(QSize(18, 18))
        home.setToolTip("Revenir à la page principale")
        home.setStyleSheet(button_style)
        home.clicked.connect(self.reset_view)
        title_layout.addWidget(home)

        self.settings_button = QPushButton()
        settings = self.settings_button
        settings.setFixedSize(42, 42)
        settings.setIcon(QIcon(str(assets_directory / "icons" / "ri--settings-3-line.svg")))
        settings.setIconSize(QSize(18, 18))
        settings.setToolTip("Réglages de connexion")
        settings.setStyleSheet(button_style)
        settings.clicked.connect(self.open_settings)
        title_layout.addWidget(settings)

        self.about_button = QPushButton()
        about = self.about_button
        about.setFixedSize(42, 42)
        about.setIcon(QIcon(str(assets_directory / "icons" / "ri--information-2-line.svg")))
        about.setIconSize(QSize(18, 18))
        about.setToolTip("À propos")
        about.setStyleSheet(button_style)
        about.clicked.connect(self.open_about)
        title_layout.addWidget(about)

        self.minimize_button = QPushButton()
        minimize = self.minimize_button
        minimize.setFixedSize(42, 42)
        minimize.setIcon(QIcon(str(assets_directory / "icons" / "ri--subtract-line.svg")))
        minimize.setIconSize(QSize(18, 18))
        minimize.setToolTip("Réduire")
        minimize.setStyleSheet(button_style)
        minimize.clicked.connect(self.showMinimized)
        title_layout.addWidget(minimize)

        self.fullscreen_button = QPushButton()
        self.fullscreen_button.setFixedSize(42, 42)
        self.fullscreen_button.setIcon(QIcon(str(assets_directory / "icons" / "ri--fullscreen-line.svg")))
        self.fullscreen_button.setIconSize(QSize(18, 18))
        self.fullscreen_button.setToolTip("Plein écran")
        self.fullscreen_button.setStyleSheet(button_style)
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        title_layout.addWidget(self.fullscreen_button)

        self.close_button = QPushButton()
        close = self.close_button
        close.setFixedSize(42, 42)
        close.setIcon(QIcon(str(assets_directory / "icons" / "ri--close-circle-line.svg")))
        close.setIconSize(QSize(18, 18))
        close.setToolTip("Fermer")
        close.setStyleSheet(button_style)
        close.clicked.connect(self.close)
        title_layout.addWidget(close)

        title_bar.mousePressEvent = self.title_bar_mouse_press
        title_bar.mouseDoubleClickEvent = self.title_bar_mouse_double_click
        self.setMenuWidget(title_bar)

        profile = QWebEngineProfile("RjSiProfile", self)
        profile.setPersistentCookiesPolicy(QWebEngineProfile.AllowPersistentCookies)
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        profile.setPersistentStoragePath(str(base / "RjSi" / "QtWebEngine"))
        profile.setCachePath(str(base / "RjSi" / "QtWebEngine" / "Cache"))

        page = SecurePage(profile, self)
        self.web = QWebEngineView(self)
        self.web.setPage(page)
        self.setCentralWidget(self.web)
        self.web.loadFinished.connect(self.on_load_finished)
        self.web.urlChanged.connect(self.on_url_changed)

        self.settings_dialog = SettingsDialog(self.store, self)
        self.about_dialog = AboutDialog(self)
        self.apply_language(self.language)
        self.load_site()
        QTimer.singleShot(2500, lambda: self.check_updates(manual=False))

    def apply_language(self, language):
        self.language = "en" if language == "en" else "fr"
        texts = TEXTS[self.language]

        self.home_button.setToolTip(texts["home"])
        self.settings_button.setToolTip(texts["settings"])
        self.about_button.setToolTip(texts["about"])
        self.minimize_button.setToolTip(texts["minimize"])
        self.fullscreen_button.setToolTip(texts["fullscreen"])
        self.close_button.setToolTip(texts["close"])

        if hasattr(self, "settings_dialog"):
            try:
                self.settings_dialog.close()
            except Exception:
                pass
        if hasattr(self, "about_dialog"):
            try:
                self.about_dialog.close()
            except Exception:
                pass

        self.settings_dialog = SettingsDialog(self.store, self)
        self.about_dialog = AboutDialog(self)

    def check_updates(self, manual=False):
        if getattr(self, "_update_in_progress", False):
            if manual:
                show_message(
                    self,
                    TEXTS[self.language]["update_manual"],
                    TEXTS[self.language]["update_checking"],
                )
            return

        self._update_in_progress = True
        self._update_manual = manual
        self._update_phase = "latest"
        if hasattr(self, "about_dialog"):
            self.about_dialog.update_status.setText(
                TEXTS[self.language]["update_checking"]
            )
        log_update_event(f"Vérification demandée, locale={APP_VERSION}, manuelle={manual}")
        self._start_update_request(GITHUB_RELEASES_API)

    def _start_update_request(self, url):
        if not hasattr(self, "_update_manager"):
            self._update_manager = QNetworkAccessManager(self)
        if hasattr(self, "_update_timeout"):
            self._update_timeout.stop()
            self._update_timeout.deleteLater()

        request = QNetworkRequest(QUrl(url))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(b"User-Agent", b"RjSi-Client-Updater")
        reply = self._update_manager.get(request)
        self._update_reply = reply

        reply.finished.connect(lambda: self._handle_update_reply(reply))
        self._update_timeout = QTimer(self)
        self._update_timeout.setSingleShot(True)
        self._update_timeout.timeout.connect(
            lambda: self._abort_update_check("Délai de vérification dépassé.")
        )
        self._update_timeout.start(8000)

    def _abort_update_check(self, reason):
        reply = getattr(self, "_update_reply", None)
        self._update_reply = None
        if reply is not None:
            reply.abort()
        timeout = getattr(self, "_update_timeout", None)
        if timeout is not None:
            timeout.stop()
        message = (
            f"Erreur lors de la vérification : {reason}"
            if self.language == "fr"
            else f"Update check error: {reason}"
        )
        log_update_event(message)
        self.report_update_status(message, getattr(self, "_update_manual", False))

    def _handle_update_reply(self, reply):
        if reply is not getattr(self, "_update_reply", None):
            reply.deleteLater()
            return
        self._update_reply = None
        timeout = getattr(self, "_update_timeout", None)
        if timeout is not None:
            timeout.stop()

        if reply.error() != QNetworkReply.NetworkError.NoError:
            error_text = reply.errorString()
            reply.deleteLater()
            if getattr(self, "_update_phase", "latest") == "latest":
                self._update_phase = "list"
                self._start_update_request(GITHUB_RELEASES_LIST_API)
                return
            self._abort_update_check(error_text)
            return

        try:
            data = json.loads(bytes(reply.readAll()).decode("utf-8"))
        except Exception as error:
            reply.deleteLater()
            if getattr(self, "_update_phase", "latest") == "latest":
                self._update_phase = "list"
                self._start_update_request(GITHUB_RELEASES_LIST_API)
            else:
                self._abort_update_check(str(error))
            return

        reply.deleteLater()
        if getattr(self, "_update_phase", "latest") == "latest":
            release = data if isinstance(data, dict) else None
            if not release or release.get("draft") or release.get("prerelease"):
                self._update_phase = "list"
                self._start_update_request(GITHUB_RELEASES_LIST_API)
                return
        else:
            release = next(
                (
                    item
                    for item in data
                    if isinstance(item, dict)
                    and not item.get("draft")
                    and not item.get("prerelease")
                ),
                None,
            ) if isinstance(data, list) else None
            if release is None:
                self._abort_update_check("Aucune Release publiée trouvée.")
                return

        latest = parse_version(release.get("tag_name", ""))
        current = parse_version(APP_VERSION)
        log_update_event(
            f"Réponse reçue, locale={APP_VERSION}, distante={release.get('tag_name')}"
        )
        if latest > current:
            self.offer_update(release, getattr(self, "_update_manual", False))
        else:
            message = (
                "Vous utilisez la dernière version."
                if self.language == "fr"
                else "You are using the latest version."
            )
            self.report_update_status(
                message,
                getattr(self, "_update_manual", False),
            )

    def offer_update(self, release, manual):
        self._update_in_progress = False
        latest_version = release.get("tag_name", "").lstrip("v")
        status = (
            f"Mise à jour disponible : {latest_version}"
            if self.language == "fr"
            else f"Update available: {latest_version}"
        )
        self.about_dialog.update_status.setText(status)
        dialog = UpdateDialog(release, self, language=self.language)
        dialog.exec()

    def report_update_status(self, message, manual):
        self._update_in_progress = False
        prefix = "Mise à jour :" if self.language == "fr" else "Update:"
        self.about_dialog.update_status.setText(f"{prefix} {message}")
        if manual:
            show_message(self, "Mise à jour", message)

    def load_site(self):
        self.credentials_applied = False
        self.web.setUrl(QUrl(SITE_URL))

    def reset_view(self):
        self.credentials_applied = False
        self.web.setUrl(QUrl(SITE_URL))

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.fullscreen_button.setToolTip("Plein écran")
        else:
            self.showFullScreen()
            self.fullscreen_button.setToolTip("Quitter le plein écran")

    def title_bar_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            window_handle = self.windowHandle()
            if hasattr(window_handle, "startSystemMove"):
                window_handle.startSystemMove()
        event.accept()

    def title_bar_mouse_double_click(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_fullscreen()
        event.accept()

    def resize_edge_at(self, global_position):
        if self.isFullScreen():
            return None

        rect = self.frameGeometry()
        x = global_position.x()
        y = global_position.y()
        border = self._resize_border

        left = x <= rect.left() + border
        right = x >= rect.right() - border
        top = y <= rect.top() + border
        bottom = y >= rect.bottom() - border

        if left and top:
            return Qt.TopEdge | Qt.LeftEdge
        if right and top:
            return Qt.TopEdge | Qt.RightEdge
        if left and bottom:
            return Qt.BottomEdge | Qt.LeftEdge
        if right and bottom:
            return Qt.BottomEdge | Qt.RightEdge
        if left:
            return Qt.LeftEdge
        if right:
            return Qt.RightEdge
        if top:
            return Qt.TopEdge
        if bottom:
            return Qt.BottomEdge
        return None

    def eventFilter(self, watched, event):
        if sys.platform.startswith("win"):
            if event.type() in (QEvent.MouseMove, QEvent.HoverMove):
                position = getattr(event, "globalPosition", lambda: None)()
                if position is not None:
                    edge = self.resize_edge_at(position.toPoint())
                    cursors = {
                        Qt.LeftEdge: Qt.SizeHorCursor,
                        Qt.RightEdge: Qt.SizeHorCursor,
                        Qt.TopEdge: Qt.SizeVerCursor,
                        Qt.BottomEdge: Qt.SizeVerCursor,
                        Qt.TopEdge | Qt.LeftEdge: Qt.SizeFDiagCursor,
                        Qt.BottomEdge | Qt.RightEdge: Qt.SizeFDiagCursor,
                        Qt.TopEdge | Qt.RightEdge: Qt.SizeBDiagCursor,
                        Qt.BottomEdge | Qt.LeftEdge: Qt.SizeBDiagCursor,
                    }
                    self.setCursor(cursors.get(edge, Qt.ArrowCursor))

            if event.type() == QEvent.MouseButtonPress:
                mouse_event = getattr(event, "button", lambda: None)
                if mouse_event and event.button() == Qt.LeftButton:
                    position = getattr(event, "globalPosition", lambda: None)()
                    if position is not None:
                        edge = self.resize_edge_at(position.toPoint())
                        if edge is not None:
                            window_handle = self.windowHandle()
                            if hasattr(window_handle, "startSystemResize"):
                                window_handle.startSystemResize(edge)
                                return True

        return super().eventFilter(watched, event)


    def reset_browser(self):
        self.login_method = None
        cookie_store = self.web.page().profile().cookieStore()
        cookie_store.deleteAllCookies()
        self.web.page().profile().clearAllVisitedLinks()
        self.load_site()

    def open_settings(self):
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def open_about(self):
        self.about_dialog.show()
        self.about_dialog.raise_()
        self.about_dialog.activateWindow()

    def on_url_changed(self, url: QUrl):
        host = url.host().lower()
        if "accounts.google.com" in host or host.endswith(".google.com"):
            self.login_method = "google"
            self.store.save_preference("google")
        elif "login.microsoftonline.com" in host or "login.live.com" in host:
            self.login_method = "microsoft"
            self.store.save_preference("microsoft")

    def on_load_finished(self, success):
        if not success:
            return
        host = self.web.url().host().lower()
        if host not in {"rjsi.fr"} and not host.endswith(".rjsi.fr"):
            return

        if self.login_method in {"google", "microsoft"}:
            provider = "google" if self.login_method == "google" else "microsoft"
            script = (
                "(() => {"
                "const items=[...document.querySelectorAll('button,a,[role=button]')];"
                f"const item=items.find(el => (el.textContent || '').toLowerCase().includes('{provider}'));"
                "if(item){item.click(); return true;} return false;"
                "})()"
            )
            self.web.page().runJavaScript(script)
            return

        credentials = self.store.load_credentials()
        if not credentials or self.credentials_applied:
            return

        username = json.dumps(credentials["username"], ensure_ascii=False)
        password = json.dumps(credentials["password"], ensure_ascii=False)
        auto_login = "true" if credentials.get("auto_login", True) else "false"
        script = f"""
        (() => {{
          const username = {username};
          const password = {password};
          const candidates = [
            'input[type=email]', 'input[name*=email i]', 'input[name*=user i]',
            'input[name*=login i]', 'input[autocomplete=username]',
            'input[placeholder*=email i]', 'input[placeholder*=utilisateur i]'
          ];
          let user = null;
          for (const selector of candidates) {{
            user = document.querySelector(selector);
            if (user) break;
          }}
          const pass = document.querySelector(
            'input[type=password], input[name*=pass i], input[autocomplete=current-password]'
          );
          if (user) {{
            user.value = username;
            user.dispatchEvent(new Event('input', {{bubbles:true}}));
            user.dispatchEvent(new Event('change', {{bubbles:true}}));
          }}
          if (pass) {{
            pass.value = password;
            pass.dispatchEvent(new Event('input', {{bubbles:true}}));
            pass.dispatchEvent(new Event('change', {{bubbles:true}}));
          }}
          if ({auto_login} && user && pass) {{
            setTimeout(() => {{
              const form = pass.closest('form');
              if (form) {{
                const submit = form.querySelector('button[type=submit], input[type=submit], button');
                if (submit) submit.click();
                else form.requestSubmit();
              }}
            }}, 500);
          }}
        }})()
        """
        self.web.page().runJavaScript(script)
        self.credentials_applied = True


def main():
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "0")
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("RjSi Client")
    app.setOrganizationName("RjSi")
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    icon_path = base / "assets" / "RjSi.ico"
    splash_pixmap = QIcon(str(icon_path)).pixmap(220, 220)
    splash = QSplashScreen(splash_pixmap)
    splash.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint)
    splash.show()
    app.processEvents()
    window = MainWindow()
    window.showMaximized()
    QTimer.singleShot(1400, splash.close)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
