
import sys
import platform
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFileDialog, QMessageBox, QStackedWidget,
    QComboBox, QLineEdit, QGridLayout
)

from core.hardware import get_hardware
from core.efi import (
    create_efi_structure,
    add_component,
    validate_efi,
    validate_config,
    export_efi
)
from core.compatibility import analyze_compatibility
from core.usb import detect_usb_devices
from core.installer import get_installer_status


APP_VERSION = "0.3.0"

MACOS_RELEASES = [
    ("High Sierra 10.13", "https://support.apple.com/en-us/102662"),
    ("Mojave 10.14", "https://support.apple.com/en-us/102662"),
    ("Catalina 10.15", "https://support.apple.com/en-us/102662"),
    ("Big Sur 11", "https://support.apple.com/en-us/102662"),
    ("Monterey 12", "https://support.apple.com/en-us/102662"),
    ("Ventura 13", "https://support.apple.com/en-us/102662"),
    ("Sonoma 14", "https://support.apple.com/en-us/102662"),
    ("Sequoia 15", "https://support.apple.com/en-us/102662"),
    ("Tahoe 26", "https://support.apple.com/en-us/102662"),
]

STYLESHEET = """
QMainWindow {
    background: #080d1a;
}

QWidget {
    color: #edf3ff;
    font-family: "Segoe UI", "SF Pro Display", sans-serif;
    font-size: 13px;
}

QFrame#Sidebar, QFrame#GlassCard {
    background: #172541;
    border: 1px solid rgba(160,190,255,55);
    border-radius: 18px;
}

QFrame#HeroCard {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #243d70, stop:0.55 #24305c, stop:1 #422e70
    );
    border: 1px solid rgba(190,210,255,75);
    border-radius: 22px;
}

QLabel#Brand {
    font-size: 25px;
    font-weight: 800;
}

QLabel#PageTitle {
    font-size: 30px;
    font-weight: 800;
    color: white;
}

QLabel#Subtitle, QLabel#CardTitle {
    color: #9eaccb;
}

QLabel#CardValue {
    color: white;
    font-size: 21px;
    font-weight: 750;
}

QPushButton#NavButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 12px;
    text-align: left;
    color: #aab8d5;
    font-weight: 600;
}

QPushButton#NavButton:hover {
    background: #263d66;
    color: white;
}

QPushButton#NavButton:checked {
    background: #304d80;
    border: 1px solid #638bd0;
    color: white;
}

QPushButton#Primary {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #438fff, stop:1 #7658e9
    );
    border: 1px solid #8aafff;
    border-radius: 12px;
    padding: 12px 18px;
    color: white;
    font-weight: 700;
}

QPushButton#Secondary, QComboBox, QLineEdit {
    background: #203657;
    border: 1px solid #536e9d;
    border-radius: 11px;
    padding: 10px 13px;
    color: white;
}

QPushButton:disabled {
    color: #78859e;
    background: #202b40;
}

QTextEdit {
    background: #0c172c;
    border: 1px solid #394f76;
    border-radius: 14px;
    padding: 13px;
    selection-background-color: #426ed0;
}

QComboBox QAbstractItemView {
    background: #172541;
    color: white;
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
"""


def card(title, value, description=""):
    frame = QFrame()
    frame.setObjectName("GlassCard")
    frame.setMinimumHeight(120)

    layout = QVBoxLayout(frame)
    layout.setContentsMargins(17, 15, 17, 15)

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

    return frame, number


def make_button(text, callback, primary=False):
    button = QPushButton(text)
    button.setObjectName("Primary" if primary else "Secondary")
    button.clicked.connect(callback)
    return button


class HackiWin(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("HackiWin")
        self.resize(1350, 850)
        self.setMinimumSize(950, 650)

        self.current_efi = None
        self.hardware_values = {}

        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(15, 15, 15, 15)
        root.setSpacing(15)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(225)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(15, 25, 15, 20)

        brand = QLabel("✦ HackiWin")
        brand.setObjectName("Brand")
        side.addWidget(brand)

        version = QLabel("VERSION " + APP_VERSION)
        version.setObjectName("Subtitle")
        side.addWidget(version)
        side.addSpacing(25)

        self.pages = QStackedWidget()
        self.nav_buttons = []

        navigation = [
            ("⌂   Overview", 0),
            ("▤   Hardware", 1),
            ("◈   EFI Builder", 2),
            ("◎   Compatibility", 3),
            ("▣   USB Manager", 4),
            ("↓   macOS Downloader", 5),
            ("⚙   Settings", 6),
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
        self.pages.addWidget(self.create_usb())
        self.pages.addWidget(self.create_downloader())
        self.pages.addWidget(self.create_settings())

        content.addWidget(self.pages)
        root.addLayout(content, 1)

        self.setStyleSheet(STYLESHEET)
        self.nav_buttons[0].setChecked(True)

        self.scan_hardware()

    def show_page(self, index):
        names = [
            "Overview", "Hardware", "EFI Builder",
            "Compatibility", "USB Manager",
            "macOS Downloader", "Settings"
        ]

        descriptions = [
            "Your hardware, your tools, your HackiWin.",
            "Explore your computer's hardware.",
            "Create, inspect and validate EFI projects.",
            "Review your hardware information.",
            "Inspect connected USB devices.",
            "Explore macOS installer releases.",
            "HackiWin application settings."
        ]

        self.pages.setCurrentIndex(index)
        self.page_heading.setText(names[index])
        self.page_subtitle.setText(descriptions[index])

    # OVERVIEW

    def create_overview(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(hero)

        welcome = QLabel("Welcome to HackiWin")
        welcome.setStyleSheet("font-size:27px;font-weight:800;")

        description = QLabel(
            "Your desktop toolkit for hardware information, "
            "EFI project management and macOS installer research."
        )
        description.setObjectName("Subtitle")
        description.setWordWrap(True)

        hero_layout.addWidget(welcome)
        hero_layout.addWidget(description)
        layout.addWidget(hero)

        cards = QHBoxLayout()

        self.os_card, self.os_value = card(
            "OPERATING SYSTEM", platform.system(), "Detected platform"
        )
        self.cpu_card, self.cpu_value = card(
            "PROCESSOR", "Not scanned", "CPU information"
        )
        self.ram_card, self.ram_value = card(
            "MEMORY", "Not scanned", "Installed memory"
        )

        for item in (self.os_card, self.cpu_card, self.ram_card):
            cards.addWidget(item)

        layout.addLayout(cards)

        layout.addWidget(
            make_button("Scan hardware", self.scan_hardware, True)
        )
        layout.addWidget(
            make_button("Open EFI Builder", lambda: self.show_page(2))
        )
        layout.addWidget(
            make_button("Open macOS Downloader", lambda: self.show_page(5))
        )

        layout.addStretch()
        return page

    # HARDWARE

    def create_hardware(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.hardware_output = QTextEdit()
        self.hardware_output.setReadOnly(True)

        layout.addWidget(self.hardware_output)
        layout.addWidget(
            make_button("Scan hardware", self.scan_hardware, True)
        )

        return page

    def scan_hardware(self):
        try:
            info = get_hardware()
            self.hardware_values = info

            if hasattr(self, "hardware_output"):
                self.hardware_output.setPlainText(
                    "\n".join(f"{key}: {value}" for key, value in info.items())
                )

            self.cpu_value.setText(str(info.get("CPU", "Unknown")))
            self.ram_value.setText(str(info.get("RAM", "Unknown")))
            self.os_value.setText(platform.system())

        except Exception as error:
            QMessageBox.warning(self, "Hardware error", str(error))

    # EFI BUILDER

    def create_efi(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        intro = QFrame()
        intro.setObjectName("GlassCard")
        intro_layout = QVBoxLayout(intro)

        title = QLabel("EFI Project Manager")
        title.setStyleSheet("font-size:21px;font-weight:800;")

        note = QLabel(
            "Create and inspect EFI folders, add individual files, "
            "validate configuration syntax and export project archives."
        )
        note.setObjectName("Subtitle")
        note.setWordWrap(True)

        intro_layout.addWidget(title)
        intro_layout.addWidget(note)
        layout.addWidget(intro)

        self.efi_location = QLabel("No EFI project selected")
        self.efi_location.setObjectName("Subtitle")
        self.efi_location.setWordWrap(True)
        layout.addWidget(self.efi_location)

        actions = QGridLayout()
        actions.setSpacing(10)

        actions.addWidget(
            make_button("＋ Create EFI", self.build_efi, True), 0, 0
        )
        actions.addWidget(
            make_button("▣ Open EFI folder", self.open_efi), 0, 1
        )
        actions.addWidget(
            make_button("＋ Add component", self.add_efi_component), 1, 0
        )
        actions.addWidget(
            make_button("✓ Validate EFI", self.check_efi), 1, 1
        )
        actions.addWidget(
            make_button("⌘ Check config.plist", self.check_config), 2, 0
        )
        actions.addWidget(
            make_button("↓ Export EFI ZIP", self.save_efi), 2, 1
        )

        layout.addLayout(actions)

        self.component_category = QComboBox()
        self.component_category.addItems([
            "BOOT", "Drivers", "Kexts",
            "ACPI", "Tools", "Resources"
        ])

        layout.addWidget(QLabel("Component destination"))
        layout.addWidget(self.component_category)

        self.efi_output = QTextEdit()
        self.efi_output.setReadOnly(True)
        self.efi_output.setPlaceholderText(
            "EFI project information and validation results..."
        )

        layout.addWidget(self.efi_output, 1)
        return page

    def set_efi(self, path):
        self.current_efi = Path(path)
        self.efi_location.setText(
            "Current project: " + str(self.current_efi)
        )

    def build_efi(self):
        destination = QFileDialog.getExistingDirectory(
            self, "Choose EFI project destination"
        )

        if not destination:
            return

        try:
            result = create_efi_structure(destination)
            self.set_efi(result["path"])

            self.efi_output.setPlainText(
                "EFI project created.\n\n"
                f"Location: {self.current_efi}\n\n"
                "This is a folder structure only. It is not a "
                "bootable EFI and does not contain a generated "
                "OpenCore configuration."
            )

        except Exception as error:
            QMessageBox.warning(self, "EFI creation failed", str(error))

    def open_efi(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select EFI folder or its parent"
        )

        if not folder:
            return

        selected = Path(folder)

        if (selected / "EFI").is_dir():
            selected = selected / "EFI"

        if not selected.is_dir():
            QMessageBox.warning(self, "Invalid folder", "Folder not found.")
            return

        self.set_efi(selected)
        self.inspect_efi_contents()

    def inspect_efi_contents(self):
        if self.current_efi is None:
            return

        lines = [
            "EFI PROJECT CONTENTS",
            "====================",
            str(self.current_efi),
            ""
        ]

        for item in sorted(self.current_efi.rglob("*")):
            relative = item.relative_to(self.current_efi)
            prefix = "[DIR] " if item.is_dir() else "[FILE] "
            lines.append(prefix + str(relative))

        self.efi_output.setPlainText("\n".join(lines))

    def add_efi_component(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No project", "Create or open an EFI project first."
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select individual component file"
        )

        if not file_path:
            return

        try:
            category = self.component_category.currentText()

            result = add_component(
                str(self.current_efi),
                file_path,
                category
            )

            self.efi_output.append(
                f"\nAdded {result['installed']} to {category}."
            )

        except Exception as error:
            QMessageBox.warning(self, "Component error", str(error))

    def check_efi(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No project", "Open or create an EFI project first."
            )
            return

        try:
            result = validate_efi(str(self.current_efi))

            lines = [
                "EFI VALIDATION",
                "==============",
                result["message"],
                "",
                f"Valid structure: {result['valid']}",
                "",
                "Missing required files:"
            ]

            lines.extend(result["missing_files"] or ["None"])
            lines.extend([
                "",
                "Configuration:",
                result["config"]["message"],
                "",
                "Structural validation does not guarantee bootability."
            ])

            self.efi_output.setPlainText("\n".join(lines))

        except Exception as error:
            QMessageBox.warning(self, "Validation error", str(error))

    def check_config(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No project", "Open or create an EFI project first."
            )
            return

        config = self.current_efi / "OC" / "config.plist"

        try:
            result = validate_config(str(config))
            self.efi_output.setPlainText(
                "CONFIGURATION CHECK\n"
                "===================\n\n"
                + result["message"]
                + "\n\nThis checks plist syntax only, not OpenCore correctness."
            )

        except Exception as error:
            QMessageBox.warning(self, "Config check failed", str(error))

    def save_efi(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No project", "Open or create an EFI project first."
            )
            return

        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Export EFI ZIP",
            "HackiWin-EFI.zip",
            "ZIP files (*.zip)"
        )

        if not destination:
            return

        if Path(destination).exists():
            QMessageBox.warning(
                self, "File exists",
                "Choose a new filename to avoid overwriting an existing archive."
            )
            return

        try:
            result = export_efi(str(self.current_efi), destination)
            QMessageBox.information(
                self, "Export complete", f"Saved: {result}"
            )

        except Exception as error:
            QMessageBox.warning(self, "Export failed", str(error))

    # COMPATIBILITY

    def create_compatibility(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.compatibility_output = QTextEdit()
        self.compatibility_output.setReadOnly(True)

        layout.addWidget(self.compatibility_output)
        layout.addWidget(
            make_button("Analyze hardware", self.check_compatibility, True)
        )

        return page

    def check_compatibility(self):
        try:
            hardware = self.hardware_values or get_hardware()
            result = analyze_compatibility(hardware)

            lines = [
                "HARDWARE COMPATIBILITY REPORT",
                "=============================",
                result["summary"],
                "",
                f"CPU vendor: {result['cpu_vendor']}",
                f"GPU vendor: {result['gpu_vendor']}",
                ""
            ]

            for item in result["checks"]:
                lines.extend([
                    f"{item['component']}: {item['status']}",
                    f"  {item['value']}",
                    f"  {item['details']}",
                    ""
                ])

            lines.append(
                "Compatibility is informational, not guaranteed."
            )

            self.compatibility_output.setPlainText("\n".join(lines))

        except Exception as error:
            QMessageBox.warning(self, "Compatibility error", str(error))

    # USB MANAGER

    def create_usb(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        intro = QLabel(
            "USB DEVICE MANAGER\n\n"
            "Inspect connected USB devices. This version does not "
            "erase, partition or write to storage devices."
        )
        intro.setObjectName("Subtitle")
        intro.setWordWrap(True)

        self.usb_output = QTextEdit()
        self.usb_output.setReadOnly(True)

        layout.addWidget(intro)
        layout.addWidget(self.usb_output, 1)
        layout.addWidget(
            make_button("Scan USB devices", self.scan_usb, True)
        )

        return page

    def scan_usb(self):
        try:
            result = detect_usb_devices()

            if not result["success"]:
                self.usb_output.setPlainText(
                    result["error"] or "USB scan failed."
                )
                return

            devices = result["devices"]

            if not devices:
                self.usb_output.setPlainText("No USB devices found.")
                return

            lines = ["CONNECTED USB DEVICES", "======================"]

            for number, device in enumerate(devices, 1):
                lines.extend([
                    "",
                    f"Device {number}",
                    f"Name: {device.get('name', 'Unknown')}",
                    f"Vendor: {device.get('vendor', 'Unknown')}",
                    f"Device ID: {device.get('device_id', 'Unknown')}",
                    f"Interface: {device.get('interface', 'USB')}"
                ])

                if "size_bytes" in device:
                    size = device["size_bytes"] / (1024 ** 3)
                    lines.append(f"Capacity: {size:.2f} GB")

            self.usb_output.setPlainText("\n".join(lines))

        except Exception as error:
            QMessageBox.warning(self, "USB scan failed", str(error))

    # MACOS DOWNLOADER

    def create_downloader(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        intro = QFrame()
        intro.setObjectName("GlassCard")
        intro_layout = QVBoxLayout(intro)

        heading = QLabel("macOS Installer Library")
        heading.setStyleSheet("font-size:22px;font-weight:800;")

        note = QLabel(
            "Choose a macOS release to open Apple's official "
            "download information. Availability and compatibility "
            "depend on the Mac model and release."
        )
        note.setObjectName("Subtitle")
        note.setWordWrap(True)

        intro_layout.addWidget(heading)
        intro_layout.addWidget(note)
        layout.addWidget(intro)

        self.macos_version = QComboBox()

        for name, url in MACOS_RELEASES:
            self.macos_version.addItem(name, url)

        layout.addWidget(QLabel("Select macOS version"))
        layout.addWidget(self.macos_version)

        layout.addWidget(
            make_button(
                "Open official Apple download information",
                self.open_macos_download,
                True
            )
        )

        self.installer_output = QTextEdit()
        self.installer_output.setReadOnly(True)

        layout.addWidget(self.installer_output, 1)

        layout.addWidget(
            make_button(
                "Check local installer status",
                self.check_installer
            )
        )

        self.installer_output.setPlainText(
            "Available release catalogue:\n\n"
            + "\n".join(name for name, url in MACOS_RELEASES)
            + "\n\nSelecting a release opens Apple's official "
            "download information. This catalogue does not directly "
            "download installer files."
        )

        return page

    def open_macos_download(self):
        url = self.macos_version.currentData()

        if url:
            webbrowser.open(url)

    def check_installer(self):
        try:
            result = get_installer_status()

            lines = [
                "LOCAL INSTALLER STATUS",
                "======================",
                f"Platform: {result['platform']}",
                "",
                result["message"],
                "",
                "Detected installers:"
            ]

            installers = result.get("installers", [])

            if installers:
                for installer in installers:
                    lines.extend([
                        "",
                        installer["name"],
                        f"Path: {installer['path']}"
                    ])
            else:
                lines.append("No local installers detected.")

            self.installer_output.setPlainText("\n".join(lines))

        except Exception as error:
            QMessageBox.warning(self, "Installer error", str(error))

    # SETTINGS

    def create_settings(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        about = QFrame()
        about.setObjectName("GlassCard")
        about_layout = QVBoxLayout(about)

        about_layout.addWidget(QLabel("About HackiWin"))
        about_layout.addWidget(QLabel("Version: " + APP_VERSION))
        about_layout.addWidget(
            QLabel("Desktop application • Windows and macOS")
        )
        about_layout.addWidget(
            QLabel("EFI validation and compatibility reports are informational.")
        )

        layout.addWidget(about)
        layout.addStretch()

        return page


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HackiWin")
    app.setFont(QFont("Segoe UI", 10))

    window = HackiWin()
    window.show()

    sys.exit(app.exec())
