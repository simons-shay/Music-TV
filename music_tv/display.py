"""Show the picture and switch the TV on and off."""

import os
import platform
import subprocess

from .artwork import CURRENT_IMAGE


def show_image():
    print("[Display] Refreshing TV screen...")
    system = platform.system()
    if system == "Windows":
        os.startfile(CURRENT_IMAGE)
        return
    if system == "Darwin":
        subprocess.run(["open", str(CURRENT_IMAGE)], check=False)
        return
    try:
        subprocess.run(["pkill", "feh"], stderr=subprocess.DEVNULL, check=False)
        subprocess.Popen(
            ["feh", "-F", "-Z", "-Y", "--hide-pointer", str(CURRENT_IMAGE)],
            start_new_session=True,
        )
    except FileNotFoundError:
        print(f"[Display Error] Install feh to see the artwork. It is saved at {CURRENT_IMAGE}")


def set_tv_power(turn_on):
    """Switch the TV over HDMI-CEC. Does nothing on Windows and macOS."""
    print(f"[TV Control] Turning TV {'ON' if turn_on else 'OFF'}...")
    if platform.system() != "Linux":
        return
    # "as" makes this device the active source, so the TV switches to its input.
    for command in ("on 0", "as") if turn_on else ("standby 0",):
        try:
            subprocess.run(
                ["cec-client", "-s", "-d", "1"],
                input=command, text=True, check=False,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            print("[TV Control] cec-client isn't installed, so TV power is left alone.")
            return
