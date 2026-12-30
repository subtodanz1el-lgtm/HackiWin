
def _detect_cpu_vendor(cpu_name: str) -> str:
    name = cpu_name.lower()

    if "apple" in name or "m1" in name or "m2" in name or "m3" in name or "m4" in name or "m5" in name:
        return "Apple"

    if "intel" in name:
        return "Intel"

    if "amd" in name or "ryzen" in name:
        return "AMD"

    return "Unknown"


def _detect_gpu_vendor(gpu_name: str) -> str:
    name = gpu_name.lower()
    vendors = []

    if "nvidia" in name or "geforce" in name or "quadro" in name:
        vendors.append("NVIDIA")

    if "amd" in name or "radeon" in name:
        vendors.append("AMD")

    if "intel" in name or "arc" in name:
        vendors.append("Intel")

    if "apple" in name:
        vendors.append("Apple")

    return ", ".join(vendors) if vendors else "Unknown"


def analyze_compatibility(hardware: dict) -> dict:
    """
    Analyze detected hardware and produce a cautious
    compatibility overview.

    This is an informational checker, not a guarantee
    that a particular macOS version will run.
    """

    cpu = str(hardware.get("CPU", "Not detected"))
    gpu = str(hardware.get("GPU", "Not detected"))
    motherboard = str(
        hardware.get("Motherboard", "Not detected")
    )
    ram = str(hardware.get("RAM", "Not detected"))
    operating_system = str(
        hardware.get("OS", "Not detected")
    )
    architecture = str(
        hardware.get("Architecture", "Not detected")
    )

    checks = []
    warnings = []

    # CPU
    cpu_vendor = _detect_cpu_vendor(cpu)

    if cpu_vendor == "Unknown":
        checks.append({
            "component": "CPU",
            "value": cpu,
            "status": "Needs review",
            "details": "CPU vendor could not be identified."
        })
    else:
        checks.append({
            "component": "CPU",
            "value": cpu,
            "status": "Detected",
            "details": (
                f"{cpu_vendor} processor identified. "
                "Exact model support requires separate research."
            )
        })

    # GPU
    gpu_vendor = _detect_gpu_vendor(gpu)

    if gpu_vendor == "Unknown":
        checks.append({
            "component": "GPU",
            "value": gpu,
            "status": "Needs review",
            "details": "GPU vendor could not be identified."
        })
    else:
        checks.append({
            "component": "GPU",
            "value": gpu,
            "status": "Detected",
            "details": (
                f"{gpu_vendor} graphics hardware identified. "
                "Exact model and driver support need verification."
            )
        })

    # Motherboard
    if motherboard == "Not detected":
        checks.append({
            "component": "Motherboard",
            "value": motherboard,
            "status": "Needs review",
            "details": "Motherboard model was not detected."
        })
    else:
        checks.append({
            "component": "Motherboard",
            "value": motherboard,
            "status": "Detected",
            "details": (
                "Model identified. Chipset and firmware "
                "details require separate verification."
            )
        })

    # Memory
    if ram == "Not detected":
        checks.append({
            "component": "RAM",
            "value": ram,
            "status": "Needs review",
            "details": "Memory information is unavailable."
        })
    else:
        checks.append({
            "component": "RAM",
            "value": ram,
            "status": "Detected",
            "details": "Memory capacity detected."
        })

    # Operating system
    if "windows" in operating_system.lower():
        app_platform = "Windows"
    elif "darwin" in operating_system.lower() or "mac" in operating_system.lower():
        app_platform = "macOS"
    else:
        app_platform = "Unknown"

    checks.append({
        "component": "Operating System",
        "value": operating_system,
        "status": (
            "Supported by HackiWin"
            if app_platform in ("Windows", "macOS")
            else "Not identified"
        ),
        "details": (
            "HackiWin desktop platform detected."
            if app_platform in ("Windows", "macOS")
            else "This platform is not currently supported."
        )
    })

    # Architecture
    checks.append({
        "component": "Architecture",
        "value": architecture,
        "status": (
            "Detected"
            if architecture != "Not detected"
            else "Needs review"
        ),
        "details": "Processor architecture reported by the operating system."
    })

    for check in checks:
        if check["status"] == "Needs review":
            warnings.append(
                f'{check["component"]}: {check["details"]}'
            )

    return {
        "summary": "Manual compatibility verification required",
        "cpu_vendor": cpu_vendor,
        "gpu_vendor": gpu_vendor,
        "checks": checks,
        "warnings": warnings,
        "hardware": hardware,
        "is_guaranteed_compatible": False
    }
