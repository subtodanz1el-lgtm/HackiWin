
import json
import platform
import shutil
import subprocess

import psutil


def _memory_gb():
    total = psutil.virtual_memory().total
    return f"{total / (1024 ** 3):.1f} GB"


def _detect_windows():
    """Read hardware information using Windows CIM."""
    powershell = shutil.which("powershell") or shutil.which("pwsh")

    if not powershell:
        return {}

    command = r"""
    $cpu = Get-CimInstance Win32_Processor |
        Select-Object -First 1 -ExpandProperty Name

    $gpu = @(Get-CimInstance Win32_VideoController |
        ForEach-Object { $_.Name })

    $board = Get-CimInstance Win32_BaseBoard |
        Select-Object -First 1

    $motherboard = if ($board) {
        "$($board.Manufacturer) $($board.Product)".Trim()
    } else {
        "Not detected"
    }

    [PSCustomObject]@{
        CPU = $cpu
        GPU = ($gpu -join ", ")
        Motherboard = $motherboard
    } | ConvertTo-Json -Compress
    """

    try:
        result = subprocess.run(
            [powershell, "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=20,
            check=True
        )

        return json.loads(result.stdout)

    except (subprocess.SubprocessError, json.JSONDecodeError):
        return {}


def _detect_macos():
    """Read hardware information using macOS System Profiler."""
    try:
        result = subprocess.run(
            [
                "system_profiler",
                "SPHardwareDataType",
                "SPDisplaysDataType",
                "-json"
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )

        data = json.loads(result.stdout)

        hardware_items = data.get("SPHardwareDataType", [])
        display_items = data.get("SPDisplaysDataType", [])

        hardware = hardware_items[0] if hardware_items else {}

        graphics = []

        for display in display_items:
            name = (
                display.get("sppci_model")
                or display.get("spdisplays_device_name")
                or display.get("_name")
            )

            if name and name not in graphics:
                graphics.append(name)

        cpu = (
            hardware.get("chip")
            or hardware.get("cpu_type")
            or "Not detected"
        )

        motherboard = (
            hardware.get("machine_model")
            or hardware.get("model_name")
            or "Not detected"
        )

        return {
            "CPU": cpu,
            "GPU": ", ".join(graphics) or "Not detected",
            "Motherboard": motherboard
        }

    except (subprocess.SubprocessError, json.JSONDecodeError):
        return {}


def get_hardware():
    """
    Return a hardware report for Windows or macOS.
    Hardware detection is read-only.
    """

    system = platform.system()

    details = {}

    if system == "Windows":
        details = _detect_windows()

    elif system == "Darwin":
        details = _detect_macos()

    else:
        return {
            "OS": "Unsupported operating system",
            "CPU": "Not detected",
            "GPU": "Not detected",
            "Motherboard": "Not detected",
            "RAM": "Not detected",
            "Cores": "Not detected",
            "Architecture": platform.machine()
        }

    physical_cores = psutil.cpu_count(logical=False) or 0
    logical_cores = psutil.cpu_count(logical=True) or 0

    return {
        "OS": platform.platform(),
        "CPU": details.get(
            "CPU",
            platform.processor() or "Not detected"
        ),
        "GPU": details.get("GPU") or "Not detected",
        "Motherboard": details.get(
            "Motherboard",
            "Not detected"
        ),
        "RAM": _memory_gb(),
        "Cores": (
            f"{physical_cores} physical / "
            f"{logical_cores} logical"
        ),
        "Architecture": platform.machine()
    }
