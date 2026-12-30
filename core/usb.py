
import platform
import subprocess
import json


def detect_usb_devices():
    """Detect connected USB devices on Windows and macOS."""

    system = platform.system()

    if system == "Windows":
        return _detect_windows_usb()

    if system == "Darwin":
        return _detect_macos_usb()

    return {
        "success": False,
        "devices": [],
        "error": "HackiWin supports Windows and macOS only."
    }


def _detect_windows_usb():
    """Read USB device information using Windows PowerShell."""

    command = r"""
    Get-CimInstance Win32_DiskDrive |
    Where-Object { $_.InterfaceType -eq 'USB' } |
    Select-Object Model, DeviceID, Size, InterfaceType |
    ConvertTo-Json -Compress
    """

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=20,
            check=True
        )

        output = result.stdout.strip()

        if not output:
            devices = []
        else:
            data = json.loads(output)
            devices = data if isinstance(data, list) else [data]

        return {
            "success": True,
            "devices": [
                {
                    "name": item.get("Model", "Unknown"),
                    "device_id": item.get("DeviceID", "Unknown"),
                    "size_bytes": int(item.get("Size") or 0),
                    "interface": item.get("InterfaceType", "USB")
                }
                for item in devices
            ],
            "error": None
        }

    except Exception as error:
        return {
            "success": False,
            "devices": [],
            "error": str(error)
        }


def _detect_macos_usb():
    """Read USB device information using macOS System Profiler."""

    try:
        result = subprocess.run(
            [
                "system_profiler",
                "SPUSBDataType",
                "-json"
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )

        data = json.loads(result.stdout)
        devices = []

        def collect(items):
            for item in items:
                if not isinstance(item, dict):
                    continue

                name = item.get("_name", "Unknown")
                vendor = item.get("manufacturer", "Unknown")

                devices.append({
                    "name": name,
                    "vendor": vendor,
                    "device_id": item.get("serial_num", "Not available"),
                    "interface": "USB"
                })

                children = item.get("_items", [])
                if isinstance(children, list):
                    collect(children)

        for section in data.get("SPUSBDataType", []):
            collect([section])

        return {
            "success": True,
            "devices": devices,
            "error": None
        }

    except Exception as error:
        return {
            "success": False,
            "devices": [],
            "error": str(error)
        }
