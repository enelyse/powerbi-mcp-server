from __future__ import annotations

from typing import Optional

# Logging
LOG_LEVEL: str = "INFO"

# Path to Analysis Services DLLs (optional)
CUSTOM_TOM_DLL_PATH: Optional[str] = None  # Or: r"C:\Program Files\..."


def get_tom_dll_path() -> Optional[str]:
    """Return the configured path to the TOM DLL, if any."""
    return CUSTOM_TOM_DLL_PATH
