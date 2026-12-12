"""Embedded web browser used by Research Studio.

The browser uses an ephemeral Qt WebEngine profile: cookies, cache, and site
storage are not persisted between Flowdesk sessions.
"""
from pathlib import Path
import re

from PySide6.QtCore import Qt, QUrl, QUrlQuery, Signal
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


class ResearchPage(QWebEnginePage):
    """Restrict top-level navigation to ordinary web pages."""

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        # Apply the scheme policy to subframes too. Otherwise a trusted HTTP
        # page could navigate an embedded frame to a local or custom URL.
        scheme = url.scheme().lower()
        if scheme in ("http", "https"):
            return True
        return is_main_frame and url.toString() == "about:blank"


class BrowserView(QWebEngineView):
    def __init__(self, profile, new_tab_callback, parent=None):
        super().__init__(parent)
        self._new_tab_callback = new_tab_callback
        page = ResearchPage(profile, self)
        page.featurePermissionRequested.connect(
            lambda origin, feature, page=page: page.setFeaturePermission(
                origin, feature, QWebEnginePage.PermissionPolicy.PermissionDenied
            )
        )
        self.setPage(page)

    def createWindow(self, window_type):
        # Links that request a new window open in a new in-app tab.
        return self._new_tab_callback()


class ResearchBrowser(QWidget):
    """Tabbed in-app browser with local-only session storage."""

    url_changed = Signal(str)
    title_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.profile = QWebEngineProfile(self)
        self.profile.setHttpCacheType(
            QWebEngineProfile.HttpCacheType.MemoryHttpCache
        )
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies
        )
        self.profile.downloadRequested.connect(self._handle_download)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)
        self.back_button = self._button("←", "Go back", self.go_back)
        self.forward_button = self._button("→", "Go forward", self.go_forward)
        self.reload_button = self._button("↻", "Reload page", self.reload)
        self.home_button = self._button("⌂", "Go to Google", self.go_home)
        toolbar.addWidget(self.back_button)
        toolbar.addWidget(self.forward_button)
        toolbar.addWidget(self.reload_button)
        toolbar.addWidget(self.home_button)

        self.address = QLineEdit()
        self.address.setObjectName("Search")
        self.address.setPlaceholderText("Search the web or enter a website address")
        self.address.setClearButtonEnabled(True)
        self.address.returnPressed.connect(self.navigate)
        toolbar.addWidget(self.address, 1)

        self.go_button = self._button("Go", "Open address", self.navigate)
        self.new_tab_button = self._button("+", "New browser tab", self.add_tab)
        toolbar.addWidget(self.go_button)
        toolbar.addWidget(self.new_tab_button)
        root.addLayout(toolbar)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._sync_current_tab)
        root.addWidget(self.tabs, 1)

        self.status = QLabel("Ready · Browser data is temporary")
        self.status.setObjectName("Muted")
        root.addWidget(self.status)

        self.add_tab()

    @staticmethod
    def _button(text, tooltip, callback):
        button = QPushButton(text)
        button.setObjectName("Secondary")
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def current_view(self):
        view = self.tabs.currentWidget()
        return view if isinstance(view, BrowserView) else None

    def add_tab(self):
        view = BrowserView(self.profile, self.add_tab, self.tabs)
        index = self.tabs.addTab(view, "New tab")
        self.tabs.setCurrentIndex(index)
        view.urlChanged.connect(lambda url, page=view: self._url_changed(page, url))
        view.titleChanged.connect(lambda title, page=view: self._title_changed(page, title))
        view.loadStarted.connect(lambda page=view: self._load_started(page))
        view.loadProgress.connect(lambda progress, page=view: self._load_progress(page, progress))
        view.loadFinished.connect(lambda ok, page=view: self._load_finished(page, ok))
        view.load(QUrl("https://www.google.com/"))
        return view

    def close_tab(self, index):
        if self.tabs.count() <= 1:
            view = self.tabs.widget(0)
            if view:
                view.load(QUrl("about:blank"))
            return
        view = self.tabs.widget(index)
        self.tabs.removeTab(index)
        if view:
            view.deleteLater()

    def _sync_current_tab(self, _index):
        view = self.current_view()
        if not view:
            return
        self.address.setText(
            "" if view.url().toString() == "about:blank" else view.url().toString()
        )
        self._update_navigation_buttons()
        self.url_changed.emit(view.url().toString())
        self.title_changed.emit(view.title())

    def _url_changed(self, page, url):
        if page is self.current_view():
            value = url.toString()
            self.address.setText("" if value == "about:blank" else value)
            self.url_changed.emit(value)
            self._update_navigation_buttons()

    def _title_changed(self, page, title):
        index = self.tabs.indexOf(page)
        if index >= 0:
            self.tabs.setTabText(index, (title or "New tab")[:28])
        if page is self.current_view():
            self.title_changed.emit(title)

    def _load_started(self, page):
        if page is self.current_view():
            self.status.setText("Loading…")

    def _load_progress(self, page, progress):
        if page is self.current_view():
            self.status.setText(f"Loading… {progress}%")

    def _load_finished(self, page, success):
        if page is self.current_view():
            self.status.setText(
                "Page loaded" if success else "The page could not be loaded"
            )
            self._update_navigation_buttons()

    def _update_navigation_buttons(self):
        view = self.current_view()
        self.back_button.setEnabled(bool(view and view.history().canGoBack()))
        self.forward_button.setEnabled(bool(view and view.history().canGoForward()))

    def navigate(self):
        raw = self.address.text().strip()
        if not raw:
            return
        if not re.match(r"^https?://", raw, re.IGNORECASE):
            if any(character.isspace() for character in raw) or (
                "." not in raw and ":" not in raw
            ):
                query = QUrlQuery()
                query.addQueryItem("q", raw)
                url = QUrl("https://duckduckgo.com/")
                url.setQuery(query)
            else:
                raw = "https://" + raw
                url = QUrl(raw)
        else:
            url = QUrl(raw)
        if (
            not url.isValid()
            or url.scheme().lower() not in ("http", "https")
            or not url.host()
        ):
            QMessageBox.warning(
                self, "Invalid address", "Enter a valid HTTP or HTTPS website address."
            )
            return
        view = self.current_view()
        if view:
            view.load(url)

    def load_url(self, value):
        raw = (value or "").strip()
        if not raw:
            return False
        if not re.match(r"^https?://", raw, re.IGNORECASE):
            raw = "https://" + raw
        url = QUrl(raw)
        if (
            not url.isValid()
            or url.scheme().lower() not in ("http", "https")
            or not url.host()
        ):
            return False
        view = self.current_view() or self.add_tab()
        view.load(url)
        return True

    def go_back(self):
        view = self.current_view()
        if view:
            view.back()

    def go_forward(self):
        view = self.current_view()
        if view:
            view.forward()

    def reload(self):
        view = self.current_view()
        if view:
            view.reload()

    def go_home(self):
        view = self.current_view()
        if view:
            view.load(QUrl("https://www.google.com/"))

    def current_url(self):
        view = self.current_view()
        return "" if not view else view.url().toString()

    def current_title(self):
        view = self.current_view()
        return "" if not view else view.title()

    def _handle_download(self, download):
        suggested = Path(download.downloadFileName() or "download").name
        path, _ = QFileDialog.getSaveFileName(
            self, "Save download", str(Path.home() / suggested)
        )
        if not path:
            download.cancel()
            self.status.setText("Download cancelled")
            return
        destination = Path(path)
        download.setDownloadDirectory(str(destination.parent))
        download.setDownloadFileName(destination.name)
        download.accept()
        self.status.setText("Downloading · " + destination.name)
