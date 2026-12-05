"""Platform profile exports retained for tests and older integrations.

The Tkinter interface has been removed. The desktop UI lives in Frontend/ui/
and is hosted by Frontend/bridge.py.
"""
from app.platforms import android, ios

PROFILES = {"Android": android, "iPhone": ios}


def main():
    from Frontend.bridge import main as launch
    launch()


__all__ = ["PROFILES", "main"]
