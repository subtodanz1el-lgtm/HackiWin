
from pathlib import Path
import platform
import subprocess


APPLE_DOWNLOAD_URL = (
    "https://support.apple.com/en-us/102662"
)

APPLE_INSTALLER_GUIDE_URL = (
    "https://support.apple.com/en-us/101578"
)


def get_platform():
    """Identify the operating system running HackiWin."""

    system = platform.system()

    if system == "Windows":
        return "Windows"

    if system == "Darwin":
        return "macOS"

    return "Unsupported"


def find_macos_installers():
    """Find macOS installer applications on a Mac."""

    if get_platform() != "macOS":
        return []

    applications = Path("/Applications")

    if not applications.exists():
        return []

    installers = []

    for app in applications.glob("Install macOS *.app"):
        installers.append({
            "name": app.name,
            "path": str(app),
            "createinstallmedia_available": (
                app / "Contents" / "Resources" /
                "createinstallmedia"
            ).is_file()
        })

    return installers


def get_installer_status():
    """Return installer assistant information."""

    operating_system = get_platform()

    if operating_system == "Unsupported":
        return {
            "supported": False,
            "platform": operating_system,
            "message": "HackiWin supports Windows and macOS only.",
            "installers": [],
            "download_url": APPLE_DOWNLOAD_URL,
            "guide_url": APPLE_INSTALLER_GUIDE_URL
        }

    if operating_system == "Windows":
        return {
            "supported": True,
            "platform": "Windows",
            "message": (
                "You can view installer information on Windows. "
                "Apple's installer creation utility requires macOS."
            ),
            "installers": [],
            "can_prepare_installer": False,
            "download_url": APPLE_DOWNLOAD_URL,
            "guide_url": APPLE_INSTALLER_GUIDE_URL
        }

    installers = find_macos_installers()

    return {
        "supported": True,
        "platform": "macOS",
        "message": (
            "macOS detected. Check the installer information below."
        ),
        "installers": installers,
        "can_prepare_installer": any(
            item["createinstallmedia_available"]
            for item in installers
        ),
        "download_url": APPLE_DOWNLOAD_URL,
        "guide_url": APPLE_INSTALLER_GUIDE_URL
    }


def get_macos_versions():
    """List installer versions available through Apple's updater."""

    if get_platform() != "macOS":
        return {
            "success": False,
            "versions": [],
            "message": "This feature requires macOS."
        }

    try:
        result = subprocess.run(
            ["softwareupdate", "--list-full-installers"],
            capture_output=True,
            text=True,
            timeout=60
        )

        return {
            "success": result.returncode == 0,
            "versions": [],
            "raw_output": result.stdout,
            "message": (
                "Apple's installer version list was retrieved."
                if result.returncode == 0
                else "Could not retrieve installer versions."
            )
        }

    except (OSError, subprocess.TimeoutExpired) as error:
        return {
            "success": False,
            "versions": [],
            "message": str(error)
        }
