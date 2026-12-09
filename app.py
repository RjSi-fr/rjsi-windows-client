import ctypes
import ctypes.wintypes
import json
import os
import sys
import subprocess
import tempfile
import threading
import urllib.request
import re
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
)
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
)
from PySide6.QtWebEngineWidgets import QWebEngineView


APP_VERSION = "1.15.1"
SITE_URL = "https://rjsi.fr/"


class DataStore:
    def __init__(self):
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        self.directory = base / "RjSi"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.credentials_file = self.directory / "credentials.bin"
        self.preference_file = self.directory / "login-preference.bin"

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
    def __init__(self, title, message, parent=None, confirm=False):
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
            cancel = QPushButton("Close")
            cancel.clicked.connect(self.reject)
            actions.addWidget(cancel)
            accept = QPushButton("Réinitialiser")
            accept.setStyleSheet(
                "QPushButton { background: #4d63ff; color: white; border: none; }"
            )
            accept.clicked.connect(self.accept_confirm)
            actions.addWidget(accept)
        else:
            close = QPushButton("Close")
            close.clicked.connect(self.accept)
            actions.addWidget(close)
        layout.addLayout(actions)

    def accept_confirm(self):
        self.confirmed = True
        self.accept()


def show_message(parent, title, message, confirm=False):
    dialog = RjsiMessageDialog(title, message, parent, confirm)
    dialog.exec()
    return dialog.confirmed


GITHUB_RELEASES_API = (
    "https://api.github.com/repos/RjSi-fr/rjsi-windows-client/releases/latest"
)


def parse_version(value):
    numbers = re.findall(r"\d+", value or "")
    while len(numbers) < 3:
        numbers.append("0")
    return tuple(int(number) for number in numbers[:3])


def fetch_latest_release():
    request = urllib.request.Request(
        GITHUB_RELEASES_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "RjSi-Client-Updater",
        },
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))


class UpdateDialog(RjsiMessageDialog):
    def __init__(self, release, parent=None):
        latest_version = release["tag_name"].lstrip("v")
        notes = (release.get("body") or "Aucune information publiée pour cette mise à jour.").strip()
        super().__init__(
            f"Mise à jour {latest_version}",
            f"Une nouvelle version de RjSi Client est disponible (actuelle : {APP_VERSION}).",
            parent,
            confirm=False,
        )
        self.release = release
        self.setFixedSize(760, 480)
        body = self.findChildren(QPlainTextEdit)
        if body:
            body[0].setPlainText(notes)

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
        layout = self.layout()
        layout.insertWidget(layout.count() - 2, changelog)

        for button in self.findChildren(QPushButton):
            button.hide()

        actions_layout = QHBoxLayout()
        actions_layout.addStretch(1)
        later = QPushButton("Plus tard")
        later.clicked.connect(self.reject)
        actions_layout.addWidget(later)
        install = QPushButton("Télécharger et installer")
        install.setStyleSheet(
            "QPushButton { background: #4d63ff; color: white; border: none; }"
        )
        install.clicked.connect(self.accept_confirm)
        actions_layout.addWidget(install)
        layout.addLayout(actions_layout)


def download_and_install_update(release, parent=None):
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
        show_message(parent, "Échec du téléchargement", f"Impossible de télécharger la mise à jour : {error}")
        return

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
    except Exception as error:
        show_message(parent, "Échec de l'installation", f"Impossible de lancer l'installation : {error}")
        return

    QApplication.quit()


class SettingsDialog(QDialog):
    def __init__(self, store: DataStore, parent=None):
        super().__init__(parent)
        self.store = store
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
        self.auto_login = QCheckBox("Se connecter automatiquement")
        self.auto_login.setChecked(True)

        credentials = store.load_credentials()
        if credentials:
            self.username.setText(credentials.get("username", ""))
            self.password.setText(credentials.get("password", ""))
            self.auto_login.setChecked(credentials.get("auto_login", True))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 28)
        layout.setSpacing(14)
        title = QLabel("Réglages")
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(title)

        fields = QHBoxLayout()
        fields.setSpacing(18)
        left = QVBoxLayout()
        left.addWidget(QLabel("Identifiant ou e-mail"))
        left.addWidget(self.username)
        right = QVBoxLayout()
        right.addWidget(QLabel("Mot de passe"))
        right.addWidget(self.password)
        fields.addLayout(left)
        fields.addLayout(right)
        layout.addLayout(fields)
        layout.addWidget(self.auto_login)
        layout.addStretch(1)

        buttons = QDialogButtonBox()
        close = buttons.addButton("Close", QDialogButtonBox.RejectRole)
        reset = buttons.addButton("Réinitialiser", QDialogButtonBox.ActionRole)
        save = buttons.addButton("Save Changes", QDialogButtonBox.AcceptRole)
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
        username = self.username.text().strip()
        password = self.password.text()
        if not username or not password:
            show_message(self, "Informations manquantes", "Renseignez l'identifiant et le mot de passe.")
            return
        self.store.save_credentials(username, password, self.auto_login.isChecked())
        self.store.save_preference("email")
        show_message(self, "Connexion enregistrée", "Les identifiants ont été enregistrés et chiffrés.")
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
        title = QLabel("À propos")
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 700;")
        layout.addWidget(title)
        layout.addWidget(QLabel("RjSi Client"))
        description = QLabel(
            "Application bureau dédiée à l'application web RjSi.\n\n"
            "Elle ouvre rjsi.fr dans un navigateur Chromium sécurisé, "
            "mémorise la méthode de connexion choisie et chiffre les "
            "identifiants avec DPAPI Windows."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addWidget(QLabel(f"Version {APP_VERSION}"))
        layout.addWidget(QLabel("https://rjsi.fr"))
        self.update_status = QLabel("Mise à jour : vérification au lancement.")
        self.update_status.setWordWrap(True)
        layout.addWidget(self.update_status)
        layout.addStretch(1)
        update_button = QPushButton("Vérifier les mises à jour")
        update_button.clicked.connect(self.check_updates)
        close = QPushButton("Close")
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
        self.login_method = self.store.load_preference()
        self.credentials_applied = False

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

        home = QPushButton()
        home.setFixedSize(42, 42)
        home.setIcon(QIcon(str(assets_directory / "icons" / "ri--refresh-line.svg")))
        home.setIconSize(QSize(18, 18))
        home.setToolTip("Revenir à la page principale")
        home.setStyleSheet(button_style)
        home.clicked.connect(self.reset_view)
        title_layout.addWidget(home)

        settings = QPushButton()
        settings.setFixedSize(42, 42)
        settings.setIcon(QIcon(str(assets_directory / "icons" / "ri--settings-3-line.svg")))
        settings.setIconSize(QSize(18, 18))
        settings.setToolTip("Réglages de connexion")
        settings.setStyleSheet(button_style)
        settings.clicked.connect(self.open_settings)
        title_layout.addWidget(settings)

        about = QPushButton()
        about.setFixedSize(42, 42)
        about.setIcon(QIcon(str(assets_directory / "icons" / "ri--information-2-line.svg")))
        about.setIconSize(QSize(18, 18))
        about.setToolTip("À propos")
        about.setStyleSheet(button_style)
        about.clicked.connect(self.open_about)
        title_layout.addWidget(about)

        minimize = QPushButton()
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

        close = QPushButton()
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
        self.load_site()
        QTimer.singleShot(2500, lambda: self.check_updates(manual=False))

    def check_updates(self, manual=False):
        if hasattr(self, "about_dialog"):
            self.about_dialog.update_status.setText(
                "Mise à jour : vérification en cours..."
            )

        def worker():
            try:
                release = fetch_latest_release()
                latest = parse_version(release.get("tag_name", ""))
                current = parse_version(APP_VERSION)
                if latest > current:
                    QTimer.singleShot(
                        0,
                        lambda: self.offer_update(release, manual),
                    )
                else:
                    QTimer.singleShot(
                        0,
                        lambda: self.report_update_status(
                            "Vous utilisez la dernière version.",
                            manual,
                        ),
                    )
            except Exception as error:
                QTimer.singleShot(
                    0,
                    lambda: self.report_update_status(
                        f"Impossible de vérifier : {error}",
                        manual,
                    ),
                )

        threading.Thread(target=worker, daemon=True).start()

    def offer_update(self, release, manual):
        latest_version = release.get("tag_name", "").lstrip("v")
        self.about_dialog.update_status.setText(
            f"Mise à jour disponible : {latest_version}"
        )
        dialog = UpdateDialog(release, self)
        dialog.exec()
        if dialog.confirmed:
            download_and_install_update(release, self)

    def report_update_status(self, message, manual):
        self.about_dialog.update_status.setText(f"Mise à jour : {message}")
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
    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
