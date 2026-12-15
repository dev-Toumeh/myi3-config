import fcntl
import os
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk


def show_menu(name, title, populate):
    lock_path = Path(GLib.get_user_runtime_dir()) / "i3-bar-popup.lock"
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return

        loop = GLib.MainLoop()
        GLib.set_prgname(name)
        menu = Gtk.Menu()
        menu.set_reserve_toggle_size(False)
        heading = Gtk.MenuItem(label=title)
        heading.set_sensitive(False)
        menu.append(heading)
        menu.append(Gtk.SeparatorMenuItem())
        populate(menu)
        menu.connect("deactivate", lambda _: loop.quit())
        menu.connect("unmap", lambda _: loop.quit())
        menu.show_all()

        pointer = Gdk.Display.get_default().get_default_seat().get_pointer()
        screen, mouse_x, mouse_y = pointer.get_position()
        root = screen.get_root_window()
        x = int(os.environ.get("BLOCK_X", mouse_x))
        y = int(os.environ.get("BLOCK_Y", mouse_y))
        anchor = Gdk.Rectangle()
        anchor.x = x + 24
        anchor.y = y - 28
        anchor.width = anchor.height = 1

        event = Gdk.Event.new(Gdk.EventType.BUTTON_PRESS)
        event.window = root
        event.set_device(pointer)
        event.button = int(os.environ.get("BLOCK_BUTTON", 1))
        event.x_root = x
        event.y_root = y

        def open_menu():
            menu.popup_at_rect(root, anchor, Gdk.Gravity.NORTH_EAST, Gdk.Gravity.SOUTH_EAST, event)
            return GLib.SOURCE_REMOVE

        def check_visibility():
            window = menu.get_window()
            if menu.get_mapped() and window is not None and window.is_viewable():
                return GLib.SOURCE_CONTINUE
            loop.quit()
            return GLib.SOURCE_REMOVE

        GLib.idle_add(open_menu)
        GLib.timeout_add(300, check_visibility)
        loop.run()
        menu.destroy()
