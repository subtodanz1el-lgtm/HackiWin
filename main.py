
import sys
import platform
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFileDialog, QMessageBox, QStackedWidget,
    QComboBox
)

from core.hardware import get_hardware
from core.efi import (
    create_efi_structure,
    add_component,
    validate_efi,
    export_efi
)
from core.compatibility import analyze_compatibility
from core.usb import detect_usb_devices
from core.installer import get_installer_status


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
    background: rgba(25, 39, 68, 220);
    border: 1px solid rgba(160, 190, 255, 45);
    border-radius: 19px;
}
QFrame#HeroCard {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #243d70, stop:0.55 #24305c, stop:1 #422e70
    );
    border: 1px solid rgba(190, 210, 255, 75);
    border-radius: 23px;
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
        stop:0 #438fff, stop:1 #7658e9
    );
    border: 1px solid rgba(200, 220, 255, 90);
    border-radius: 12px;
    padding: 12px 19px;
    color: white;
    font-weight: 700;
}
QPushButton#Secondary, QComboBox {
    background: rgba(120, 155, 220, 35);
    border: 1px solid rgba(170, 195, 245, 65);
    border-radius: 12px;
    padding: 10px 14px;
    color: white;
}
QTextEdit {
    background: rgba(8, 15, 31, 190);
    border: 1px solid rgba(150, 180, 230, 55);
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


def glass_card(title, value, description=""):
    card = QFrame()
    card.setObjectName("GlassCard")
    card.setMinimumHeight(125)

    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)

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

        brand = QLabel("✦ HackiWin")
        brand.setObjectName("Brand")
        side.addWidget(brand)

        version = QLabel("VERSION 0.2.0")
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
            ("↓   Installer", 5),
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
        self.pages.addWidget(self.create_usb())
        self.pages.addWidget(self.create_installer())
        self.pages.addWidget(self.create_settings())

        content.addWidget(self.pages)
        root.addLayout(content, 1)

        self.setStyleSheet(STYLESHEET)
        self.nav_buttons[0].setChecked(True)

        self.scan_hardware()

    def show_page(self, index):
        names = [
            "Overview", "Hardware", "EFI Builder",
            "Compatibility", "USB Manager", "Installer",
            "Settings"
        ]

        subtitles = [
            "Your hardware, your tools, your HackiWin.",
            "Explore your computer's hardware.",
            "Create and inspect EFI project structures.",
            "Review hardware information.",
            "View connected USB devices.",
            "macOS installer information and preparation.",
            "HackiWin application settings."
        ]

        self.pages.setCurrentIndex(index)
        self.page_heading.setText(names[index])
        self.page_subtitle.setText(subtitles[index])

    def create_overview(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(hero)

        welcome = QLabel("Welcome to HackiWin")
        welcome.setStyleSheet("font-size: 26px; font-weight: 800;")

        description = QLabel(
            "A modern desktop toolkit for exploring hardware "
            "and managing EFI projects."
        )
        description.setObjectName("Subtitle")
        description.setWordWrap(True)

        hero_layout.addWidget(welcome)
        hero_layout.addWidget(description)
        layout.addWidget(hero)

        cards = QHBoxLayout()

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

        scan = QPushButton("Scan hardware")
        scan.setObjectName("Primary")
        scan.clicked.connect(self.scan_hardware)
        layout.addWidget(scan)

        efi = QPushButton("Open EFI Builder")
        efi.setObjectName("Secondary")
        efi.clicked.connect(lambda: self.show_page(2))
        layout.addWidget(efi)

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
        layout.setSpacing(12)

        intro = QFrame()
        intro.setObjectName("GlassCard")
        intro_layout = QVBoxLayout(intro)

        intro_layout.addWidget(QLabel("EFI Project Builder"))

        note = QLabel(
            "Create an EFI folder structure, add supplied files, "
            "validate its structure and export a ZIP. "
            "A folder structure alone is not a bootable EFI."
        )
        note.setObjectName("Subtitle")
        note.setWordWrap(True)
        intro_layout.addWidget(note)

        layout.addWidget(intro)

        self.efi_output = QTextEdit()
        self.efi_output.setReadOnly(True)
        self.efi_output.setPlaceholderText(
            "EFI builder messages will appear here..."
        )
        layout.addWidget(self.efi_output, 1)

        create_button = QPushButton("Create EFI project")
        create_button.setObjectName("Primary")
        create_button.clicked.connect(self.build_efi)

        self.component_category = QComboBox()
        self.component_category.addItems([
            "BOOT", "Drivers", "Kexts",
            "ACPI", "Tools", "Resources"
        ])

        add_button = QPushButton("Add component file")
        add_button.setObjectName("Secondary")
        add_button.clicked.connect(self.add_efi_component)

        validate_button = QPushButton("Validate EFI")
        validate_button.setObjectName("Secondary")
        validate_button.clicked.connect(self.check_efi)

        export_button = QPushButton("Export EFI ZIP")
        export_button.setObjectName("Secondary")
        export_button.clicked.connect(self.save_efi)

        layout.addWidget(create_button)
        layout.addWidget(self.component_category)

        buttons = QHBoxLayout()
        buttons.addWidget(add_button)
        buttons.addWidget(validate_button)
        buttons.addWidget(export_button)
        layout.addLayout(buttons)

        return page

    def create_compatibility(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.compatibility_output = QTextEdit()
        self.compatibility_output.setReadOnly(True)

        button = QPushButton("Analyze hardware")
        button.setObjectName("Primary")
        button.clicked.connect(self.check_compatibility)

        layout.addWidget(self.compatibility_output)
        layout.addWidget(button)
        return page

    def create_usb(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.usb_output = QTextEdit()
        self.usb_output.setReadOnly(True)

        button = QPushButton("Scan USB devices")
        button.setObjectName("Primary")
        button.clicked.connect(self.scan_usb)

        layout.addWidget(self.usb_output)
        layout.addWidget(button)
        return page

    def create_installer(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        self.installer_output = QTextEdit()
        self.installer_output.setReadOnly(True)

        button = QPushButton("Check installer information")
        button.setObjectName("Primary")
        button.clicked.connect(self.check_installer)

        layout.addWidget(self.installer_output)
        layout.addWidget(button)
        return page

    def create_settings(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        card = QFrame()
        card.setObjectName("GlassCard")
        card_layout = QVBoxLayout(card)

        card_layout.addWidget(QLabel("About HackiWin"))
        card_layout.addWidget(QLabel("Version: 0.2.0"))
        card_layout.addWidget(
            QLabel("Desktop application • Windows and macOS")
        )

        layout.addWidget(card)
        layout.addStretch()
        return page

    # HARDWARE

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

            self.cpu_value.setText(info.get("CPU", "Unknown"))
            self.ram_value.setText(info.get("RAM", "Unknown"))
            self.os_value.setText(platform.system())

        except Exception as error:
            QMessageBox.warning(
                self, "Hardware scan failed", str(error)
            )

    # EFI BUILDER

    def build_efi(self):
        destination = QFileDialog.getExistingDirectory(
            self, "Choose where to create the EFI project"
        )

        if not destination:
            return

        try:
            result = create_efi_structure(destination)
            self.current_efi = Path(result["path"])

            self.efi_output.setPlainText(
                "EFI project structure created.\n\n"
                f"Location: {self.current_efi}\n\n"
                "This is a starter folder structure, not a "
                "bootable EFI. Required verified components "
                "and a compatible configuration are still needed."
            )

        except Exception as error:
            QMessageBox.warning(
                self, "EFI creation failed", str(error)
            )

    def add_efi_component(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No project",
                "Create an EFI project first."
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select a component file"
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
            QMessageBox.warning(
                self, "Component error", str(error)
            )

    def check_efi(self):
        if self.current_efi is None:
            folder = QFileDialog.getExistingDirectory(
                self, "Select EFI folder"
            )

            if not folder:
                return

            selected = Path(folder)
            self.current_efi = (
                selected / "EFI"
                if (selected / "EFI").is_dir()
                else selected
            )

        try:
            result = validate_efi(str(self.current_efi))

            lines = [
                "EFI VALIDATION",
                "==============",
                result["message"],
                "",
                f"Valid structure: {result['valid']}",
                "",
                "Missing files:"
            ]

            if result["missing_files"]:
                lines.extend(result["missing_files"])
            else:
                lines.append("None")

            lines.extend([
                "",
                "Configuration:",
                result["config"]["message"],
                "",
                "Note: structural validation does not guarantee "
                "hardware compatibility or successful booting."
            ])

            self.efi_output.setPlainText("\n".join(lines))

        except Exception as error:
            QMessageBox.warning(
                self, "Validation failed", str(error)
            )

    def save_efi(self):
        if self.current_efi is None:
            QMessageBox.warning(
                self, "No EFI project",
                "Create or select an EFI project first."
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
            export_efi(
                str(self.current_efi),
                destination
            )

            QMessageBox.information(
                self, "Export complete",
                "EFI project ZIP exported successfully."
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Export failed", str(error)
            )

    # COMPATIBILITY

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
                "Compatibility is not guaranteed. "
                "Exact component and OS support require verification."
            )

            self.compatibility_output.setPlainText(
                "\n".join(lines)
            )

        except Exception as error:
            QMessageBox.warning(
                self, "Compatibility error", str(error)
            )

    # USB MANAGER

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
                self.usb_output.setPlainText(
                    "No USB devices found."
                )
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
            QMessageBox.warning(
                self, "USB scan failed", str(error)
            )

    # INSTALLER ASSISTANT

    def check_installer(self):
        try:
            result = get_installer_status()

            lines = [
                "MACOS INSTALLER ASSISTANT",
                "=========================",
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
                        f"Path: {installer['path']}",
                        "Installer utility available: "
                        f"{installer['createinstallmedia_available']}"
                    ])
            else:
                lines.append("No local installers detected.")

            lines.extend([
                "",
                "Official Apple download information:",
                result["download_url"],
                "",
                "Apple installation guide:",
                result["guide_url"]
            ])

            self.installer_output.setPlainText(
                "\n".join(lines)
            )

        except Exception as error:
            QMessageBox.warning(
                self, "Installer check failed", str(error)
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HackiWin")
    app.setFont(QFont("Segoe UI", 10))

    window = HackiWin()
    window.show()

    sys.exit(app.exec())
