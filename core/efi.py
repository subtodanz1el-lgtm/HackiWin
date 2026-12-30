
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import plistlib
import shutil


EFI_FOLDERS = [
    "BOOT",
    "OC",
    "OC/ACPI",
    "OC/Drivers",
    "OC/Kexts",
    "OC/Resources",
    "OC/Tools",
]


def create_efi_structure(destination: str) -> dict:
    """Create the basic EFI folder structure."""

    root = Path(destination).expanduser() / "EFI"

    if root.exists():
        raise FileExistsError(
            f"EFI folder already exists: {root}"
        )

    for folder in EFI_FOLDERS:
        (root / folder).mkdir(parents=True, exist_ok=True)

    return {
        "success": True,
        "path": str(root),
        "message": "EFI folder structure created."
    }


def add_component(
    efi_path: str,
    component_path: str,
    category: str
) -> dict:
    """
    Add a supplied component to the EFI project.

    Supported categories:
    BOOT, Drivers, Kexts, ACPI, Tools, Resources
    """

    efi_root = Path(efi_path).expanduser()
    component = Path(component_path).expanduser()

    allowed = {
        "BOOT": efi_root / "BOOT",
        "Drivers": efi_root / "OC" / "Drivers",
        "Kexts": efi_root / "OC" / "Kexts",
        "ACPI": efi_root / "OC" / "ACPI",
        "Tools": efi_root / "OC" / "Tools",
        "Resources": efi_root / "OC" / "Resources",
    }

    if category not in allowed:
        raise ValueError("Unsupported component category.")

    if not component.is_file() or not efi_root.is_dir():
        raise ValueError("Invalid component or EFI folder.")

    target = allowed[category]
    target.mkdir(parents=True, exist_ok=True)

    if component.suffix.lower() == ".zip":
        raise ValueError(
            "ZIP packages must be reviewed and extracted separately."
        )

    destination = target / component.name

    if destination.exists():
        raise FileExistsError(
            f"Component already exists: {destination.name}"
        )

    shutil.copy2(component, destination)

    return {
        "success": True,
        "installed": component.name,
        "category": category
    }


def validate_config(config_path: str) -> dict:
    """Check that config.plist is a readable property list."""

    path = Path(config_path).expanduser()

    if not path.is_file():
        return {
            "valid": False,
            "message": "config.plist is missing."
        }

    try:
        with path.open("rb") as file:
            plistlib.load(file)

        return {
            "valid": True,
            "message": "config.plist syntax is valid."
        }

    except Exception as error:
        return {
            "valid": False,
            "message": str(error)
        }


def validate_efi(efi_path: str) -> dict:
    """Inspect the generated EFI project."""

    root = Path(efi_path).expanduser()

    required = [
        root / "BOOT" / "BOOTx64.efi",
        root / "OC" / "OpenCore.efi",
        root / "OC" / "config.plist",
    ]

    missing = [
        str(file.relative_to(root))
        for file in required
        if not file.is_file()
    ]

    config = validate_config(str(root / "OC" / "config.plist"))

    return {
        "valid": not missing and config["valid"],
        "missing_files": missing,
        "config": config,
        "message": (
            "Required files and plist syntax passed."
            if not missing and config["valid"]
            else "EFI project needs attention."
        )
    }


def export_efi(efi_path: str, destination: str) -> str:
    """Export the generated EFI folder as a ZIP."""

    root = Path(efi_path).expanduser()
    output = Path(destination).expanduser()

    if not root.is_dir():
        raise FileNotFoundError("EFI folder does not exist.")

    output.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for file in root.rglob("*"):
            if file.is_file():
                archive.write(
                    file,
                    "EFI/" + file.relative_to(root).as_posix()
                )

    return str(output)
