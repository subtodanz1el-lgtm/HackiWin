
import sys
import platform
import subprocess
import psutil

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QPushButton, QTabWidget, QTextEdit
)
from PySide6.QtCore import Qt


def get_hardware():
    details = [
        f"Computer: {platform.node()}",
        f"Windows: {platform.platform()}",
        f"Architecture: {platform.machine()}",
        f"Processor: {platform.processor()}",
        f"RAM: {round(psutil.virtual_memory().total / (1024**3), 2)} GB",
        f"CPU cores: {psutil.cpu_count(logical=False)} physical",
        f"CPU threads: {psutil.cpu_count(logical=True)} logical",
    ]

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name"],
            capture_output=True, text=True, timeout=10
        )
        details.append("Graphics:\n" + (result.stdout.strip() or "Not detected"))
    except Exception:
        details.append("Graphics: Detection unavailable")

    return "\n".join(details)


class HackiWin(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HackiWin")
        self.resize(1000, 680)

        tabs = QTabWidget()
        self.setCentralWidget(tabs)

        hardware_page = QWidget()
        layout = QVBoxLayout(hardware_page)

        title = QLabel("HackiWin")
        title.setObjectName("title")

        subtitle = QLabel("Your PC hardware overview")
        self.output = QTextEdit()
        self.output.setReadOnly(True)

        scan = QPushButton("Scan hardware")
        scan.clicked.connect(self.scan_hardware)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.output)
        layout.addWidget(scan)

        tabs.addTab(hardware_page, "Hardware")

        info_page = QWidget()
        info_layout = QVBoxLayout(info_page)
        info_layout.addWidget(QLabel("HackiWin EFI Manager"))
        info_layout.addWidget(QLabel(
            "EFI validation and export features are coming next."
        ))
        tabs.addTab(info_page, "EFI Manager")

        usb_page = QWidget()
        usb_layout = QVBoxLayout(usb_page)
        usb_layout.addWidget(QLabel("USB Manager"))
        usb_layout.addWidget(QLabel(
            "USB inventory features are coming next."
        ))
        tabs.addTab(usb_page, "USB Manager")

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #101629;
                color: #edf3ff;
                font-size: 14px;
            }
            QTabWidget::pane {
                border: 1px solid #35415c;
                border-radius: 12px;
            }
            QTabBar::tab {
                background: #1b2740;
                padding: 14px 22px;
                border-radius: 8px;
                margin: 4px;
            }
            QTabBar::tab:selected {
                background: #315b9c;
            }
            QLabel#title {
                font-size: 32px;
                font-weight: bold;
                color: #8bc5ff;
            }
            QTextEdit {
                background: #18243a;
                border: 1px solid #35415c;
                border-radius: 12px;
                padding: 12px;
            }
            QPushButton {
                background: #367de5;
                border-radius: 10px;
                padding: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #5599ff;
            }
        """)

        self.scan_hardware()

    def scan_hardware(self):
        self.output.setPlainText(get_hardware())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HackiWin()
    window.show()
    sys.exit(app.exec())
