"""Compatibility exports for older imports; the UI now lives in Frontend/."""
from Frontend.control_center import AirKeysControlCenter, PROFILES, main

__all__ = ["AirKeysControlCenter", "PROFILES", "main"]

if __name__ == "__main__":
    main()
