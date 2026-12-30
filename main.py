
import sys
import platform
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFileDialog, QMessageBox, QStackedWidget,
    QGraphicsDropShadowEffect, QSizePolicy
)

from core.hardware import get_hardware
from core.efi import inspect_efi, export_efi


STYLESHEET = """
QMainWindow {
    background: #080d1a;
}

QWidget {
    color: #edf3ff;
    font-family: "Segoe UI", "SF Pro Display", sans-serif;
    font-size: 13px;
}

QFrame#Sidebar {
    background: rgba(18, 27, 49, 235);
    border: 1px solid rgba(160, 190, 255, 35);
    border-radius: 22px;
}

QFrame#GlassCard {
    background: rgba(31, 45, 75, 190);
    border: 1px solid rgba(180, 205, 255, 45);
    border-radius: 19px;
}

QFrame#HeroCard {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #243d70,
        stop:0.55 #24305c,
        stop:1 #422e70
    );
    border: 1px solid rgba(190, 210, 255, 75);
    border-radius: 23px;
}

QLabel#Brand {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
}

QLabel#PageTitle {
    font-size: 30px;
    font-weight: 800;
    color: #ffffff;
}

QLabel#Subtitle {
    color: #9eaccb;
    font-size: 13px;
}

QLabel#CardTitle {
    color: #9fb3d8;
    font-size: 12px;
    font-weight: 600;
}

QLabel#CardValue {
    color: #ffffff;
    font-size: 21px;
    font-weight: 750;
}

QPushButton#NavButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 13px;
    text-align: left;
    color: #aab8d5;
    font-weight: 600;
}

QPushButton#NavButton:hover {
    background: rgba(100, 145, 230, 35);
    color: white;
}

QPushButton#NavButton:checked {
    background: rgba(77, 132, 235, 65);
    border: 1px solid rgba(125, 175, 255, 75);
    color: white;
}

QPushButton#Primary {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #438fff,
        stop:1 #7658e9
    );
    border: 1px solid rgba(200, 220, 255, 90);
    border-radius: 12px;
    padding: 12px 19px;
    color: white;
    font-weight: 700;
}

QPushButton#Primary:hover {
    background: #659fff;
}

QPushButton#Secondary {
    background: rgba(120, 155, 220, 35);
    border: 1px solid rgba(170, 195, 245, 65);
    border-radius: 12px;
    padding: 11px 17px;
    color: white;
    font-weight: 600;
}

QPushButton#Secondary:hover {
    background: rgba(120, 155, 220, 65);
}

QTextEdit {
    background: rgba(8, 15, 31, 190);
    border: 1px solid rgba(150, 180, 230, 55);
    border-radius: 14px;
    padding: 13px;
    selection-background-color: #426ed0;
}

QScrollBar:vertical {
    background: transparent;
    width: 7px;
}

QScrollBar::handle:vertical {
    background: #526b9b;
    border-radius: 3px;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


def glass_card(title, value, description=""):
    card = QFrame()
    card.setObjectName("GlassCard")
    card.setMinimumHeight(125)

    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(8)

    heading = QLabel(title)
    heading.setObjectName("CardTitle")

    number = QLabel(value)
    number.setObjectName("CardValue")
    number.setWordWrap(True)

    note = QLabel(description)
    note.setObjectName("Subtitle")
    note.setWordWrap(True)

    layout.addWidget(heading)
    layout.addWidget(number)
    layout.addWidget(note)
    layout.addStretch()

    return card, number


class HackiWin(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("HackiWin")
        self.resize(1250, 800)
        self.setMinimumSize(900, 600)

        self.current_efi = None
        self.hardware_values = {}

        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(15, 15, 15, 15)
        root.setSpacing(15)

        # SIDEBAR
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(15, 24, 15, 20)
        side.setSpacing(10)

        brand = QLabel("✦ HackiWin")
        brand.setObjectName("Brand")
        side.addWidget(brand)

        version = QLabel("VERSION 0.2.0")
        version.setObjectName("Subtitle")
        side.addWidget(version)

        side.addSpacing(25)

        self.nav_buttons = []
        self.pages = QStackedWidget()

        navigation = [
            ("⌂   Overview", 0),
            ("▤   Hardware", 1),
            ("◈   EFI Builder", 2),
            ("◎   Compatibility", 3),
            ("▣   Settings", 4)
        ]

        for label, index in navigation:
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.clicked.connect(
                lambda checked=False, i=index: self.show_page(i)
            )
            side.addWidget(button)
            self.nav_buttons.append(button)

        side.addStretch()

        footer = QLabel("HACKIWIN • DESKTOP")
        footer.setObjectName("Subtitle")
        side.addWidget(footer)

        root.addWidget(sidebar)

        # MAIN CONTENT
        content = QVBoxLayout()
        content.setContentsMargins(5, 5, 5, 5)
        content.setSpacing(15)

        self.page_heading = QLabel("Overview")
        self.page_heading.setObjectName("PageTitle")

        self.page_subtitle = QLabel(
            "Your hardware, your tools, your HackiWin."
        )
        self.page_subtitle.setObjectName("Subtitle")

        content.addWidget(self.page_heading)
        content.addWidget(self.page_subtitle)

        self.pages.addWidget(self.create_overview())
        self.pages.addWidget(self.create_hardware())
        self.pages.addWidget(self.create_efi())
        self.pages.addWidget(self.create_compatibility())
        self.pages.addWidget(self.create_settings())

        content.addWidget(self.pages)
        root.addLayout(content, 1)

        self.setStyleSheet(STYLESHEET)

        self.nav_buttons[0].setChecked(True)
        self.scan_hardware()

    def show_page(self, index):
        names = [
            "Overview",
            "Hardware",
            "EFI Builder",
            "Compatibility",
            "Settings"
        ]

        subtitles = [
            "Your hardware, your tools, your HackiWin.",
            "Explore your computer's hardware.",
            "Inspect and export EFI folders.",
            "Explore macOS hardware compatibility.",
            "HackiWin application settings."
        ]

        self.pages.setCurrentIndex(index)
        self.page_heading.setText(names[index])
        self.page_subtitle.setText(subtitles[index])

    def create_overview(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 5, 0, 0)
        layout.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("HeroCard")

        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(25, 22, 25, 22)

        welcome = QLabel("Welcome to HackiWin")
        welcome.setStyleSheet(
            "font-size: 26px; font-weight: 800;"
        )

        description = QLabel(
            "A modern desktop toolkit for exploring hardware "
            "and managing EFI folders."
        )
        description.setObjectName("Subtitle")
        description.setWordWrap(True)

        hero_layout.addWidget(welcome)
        hero_layout.addWidget(description)

        layout.addWidget(hero)

        cards = QHBoxLayout()
        cards.setSpacing(12)

        self.os_card, self.os_value = glass_card(
            "OPERATING SYSTEM", platform.system(), "Detected platform"
        )

        self.cpu_card, self.cpu_value = glass_card(
            "PROCESSOR", "Not scanned", "CPU information"
        )

        self.ram_card, self.ram_value = glass_card(
            "MEMORY", "Not scanned", "Installed system memory"
        )

        for card in (
            self.os_card, self.cpu_card, self.ram_card
        ):
            cards.addWidget(card)

        layout.addLayout(cards)

        actions = QFrame()
        actions.setObjectName("GlassCard")
        action_layout = QVBoxLayout(actions)
        action_layout.setContentsMargins(20, 20, 20, 20)

        action_title = QLabel("Quick actions")
        action_title.setStyleSheet(
            "font-size: 18px; font-weight: 750;"
        )

        scan_button = QPushButton("Scan hardware")
        scan_button.setObjectName("Primary")
        scan_button.clicked.connect(self.scan_hardware)

        efi_button = QPushButton("Open EFI Builder")
        efi_button.setObjectName("Secondary")
        efi_button.clicked.connect(
            lambda: self.show_page(2)
        )

        action_layout.addWidget(action_title)
        action_layout.addWidget(scan_button)
        action_layout.addWidget(efi_button)

        layout.addWidget(actions)
        layout.addStretch()

        return page

    def create_hardware(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.hardware_output = QTextEdit()
        self.hardware_output.setReadOnly(True)

        scan = QPushButton("Scan hardware")
        scan.setObjectName("Primary")
        scan.clicked.connect(self.scan_hardware)

        layout.addWidget(self.hardware_output)
        layout.addWidget(scan)

        return page

    def create_efi(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        intro = QFrame()
        intro.setObjectName("GlassCard")
        intro_layout = QVBoxLayout(intro)

        intro_layout.addWidget(QLabel("EFI Inspector"))
        intro_layout.addWidget(QLabel(
            "Import an existing EFI folder to inspect its "
            "structure and configuration file."
        ))

        self.efi_output = QTextEdit()
        self.efi_output.setReadOnly(True)
        self.efi_output.setPlaceholderText(
            "Your EFI inspection results will appear here..."
        )

        import_button = QPushButton("Import EFI folder")
        import_button.setObjectName("Primary")
        import_button.clicked.connect(self.load_efi)

        export_button = QPushButton("Export EFI ZIP")
        export_button.setObjectName("Secondary")
        export_button.clicked.connect(self.save_efi)

        buttons = QHBoxLayout()
        buttons.addWidget(import_button)
        buttons.addWidget(export_button)

        layout.addWidget(intro)
        layout.addWidget(self.efi_output, 1)
        layout.addLayout(buttons)

        return page

    def create_compatibility(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        card = QFrame()
        card.setObjectName("GlassCard")
        card_layout = QVBoxLayout(card)

        title = QLabel("macOS Compatibility")
        title.setStyleSheet(
            "font-size: 21px; font-weight: 750;"
        )

        description = QLabel(
            "Hardware compatibility analysis is being developed. "
            "Results will distinguish confirmed support, "
            "uncertain support and unsupported hardware."
        )
        description.setWordWrap(True)
        description.setObjectName("Subtitle")

        card_layout.addWidget(title)
        card_layout.addWidget(description)

        layout.addWidget(card)
        layout.addStretch()

        return page

    def create_settings(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        card = QFrame()
        card.setObjectName("GlassCard")
        card_layout = QVBoxLayout(card)

        card_layout.addWidget(QLabel("About HackiWin"))
        card_layout.addWidget(
            QLabel("Version: 0.2.0")
        )
        card_layout.addWidget(
            QLabel("Desktop application • Windows and macOS")
        )

        layout.addWidget(card)
        layout.addStretch()

        return page

    def scan_hardware(self):
        try:
            info = get_hardware()
            self.hardware_values = info

            if hasattr(self, "hardware_output"):
                self.hardware_output.setPlainText(
                    "\n".join(
                        f"{key}: {value}"
                        for key, value in info.items()
                    )
                )

            if hasattr(self, "cpu_value"):
                self.cpu_value.setText(
                    info.get("Processor", "Unknown")
                )
                self.ram_value.setText(
                    info.get("Memory", "Unknown")
                )
                self.os_value.setText(platform.system())

        except Exception as error:
            QMessageBox.warning(
                self, "Hardware scan failed", str(error)
            )

    def load_efi(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select EFI folder"
        )

        if not folder:
            return

        self.current_efi = Path(folder)

        try:
            results = inspect_efi(folder)

            lines = []
            for result in results:
                status = (
                    "PASS" if result["passed"] else "CHECK"
                )
                lines.append(
                    f"[{status}] {result['name']}\n"
                    f"    {result['message']}"
                )

            self.efi_output.setPlainText("\n\n".join(lines))

        except Exception as error:
            QMessageBox.warning(
                self, "EFI inspection failed", str(error)
            )

    def save_efi(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No EFI selected",
                "Import an EFI folder first."
            )
            return

        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Export EFI",
            "HackiWin-EFI.zip",
            "ZIP files (*.zip)"
        )

        if not destination:
            return

        try:
            export_efi(self.current_efi, destination)

            QMessageBox.information(
                self, "Export complete",
                "Your EFI ZIP was exported successfully."
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Export failed", str(error)
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HackiWin")
    app.setFont(QFont("Segoe UI", 10))

    window = HackiWin()
    window.show()

    sys.exit(app.exec())
