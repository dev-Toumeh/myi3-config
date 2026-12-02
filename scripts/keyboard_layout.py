from contextlib import contextmanager
from ctypes import (
    CDLL, POINTER, Structure, byref, c_char_p, c_int, c_ubyte, c_uint,
    c_ushort, c_void_p,
)
import os
import subprocess
import sys


XKB_CORE_KEYBOARD = 0x0100
LAYOUTS = (("DE", "German (Deutsch)"), ("AR", "Arabic (العربية)"))


class KeyboardState(Structure):
    _fields_ = [
        ("group", c_ubyte),
        ("locked_group", c_ubyte),
        ("base_group", c_ushort),
        ("latched_group", c_ushort),
        ("mods", c_ubyte),
        ("base_mods", c_ubyte),
        ("latched_mods", c_ubyte),
        ("locked_mods", c_ubyte),
        ("compat_state", c_ubyte),
        ("grab_mods", c_ubyte),
        ("compat_grab_mods", c_ubyte),
        ("lookup_mods", c_ubyte),
        ("compat_lookup_mods", c_ubyte),
        ("ptr_buttons", c_ushort),
    ]


x11 = CDLL("libX11.so.6")
x11.XOpenDisplay.argtypes = [c_char_p]
x11.XOpenDisplay.restype = c_void_p
x11.XCloseDisplay.argtypes = [c_void_p]
x11.XCloseDisplay.restype = c_int
x11.XkbGetState.argtypes = [c_void_p, c_uint, POINTER(KeyboardState)]
x11.XkbGetState.restype = c_int
x11.XkbLockGroup.argtypes = [c_void_p, c_uint, c_uint]
x11.XkbLockGroup.restype = c_int


@contextmanager
def open_display():
    display = x11.XOpenDisplay(None)
    if not display:
        raise SystemExit("Could not open the X11 display.")
    try:
        yield display
    finally:
        x11.XCloseDisplay(display)


def current_group():
    with open_display() as display:
        state = KeyboardState()
        if x11.XkbGetState(display, XKB_CORE_KEYBOARD, byref(state)) != 0:
            raise SystemExit("Could not read the active keyboard layout.")
        return state.group


def select_group(group):
    with open_display() as display:
        if not x11.XkbLockGroup(display, XKB_CORE_KEYBOARD, group):
            raise SystemExit("Could not switch the keyboard layout.")
    subprocess.run(["pkill", "-RTMIN+12", "-u", str(os.getuid()), "-x", "i3blocks"], check=False)


def populate_menu(menu):
    from bar_popup import Gtk

    active = current_group()
    previous = None
    for group, (_, name) in enumerate(LAYOUTS):
        item = Gtk.RadioMenuItem.new_with_label_from_widget(previous, name)
        item.set_active(group == active)
        item.connect("activate", lambda entry, index: select_group(index) if entry.get_active() else None, group)
        menu.append(item)
        previous = item


def main():
    match sys.argv[1:]:
        case ["--status"]:
            group = current_group()
            print(LAYOUTS[group][0] if group < len(LAYOUTS) else "??")
        case ["--menu"]:
            from bar_popup import show_menu

            show_menu("i3-keyboard-layout", "Keyboard layout", populate_menu)
        case []:
            select_group((current_group() + 1) % len(LAYOUTS))
        case _:
            raise SystemExit("Usage: keyboard_layout.py [--status | --menu]")


if __name__ == "__main__":
    main()
