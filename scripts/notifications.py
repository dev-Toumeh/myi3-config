from pathlib import Path
import subprocess
from textwrap import fill, shorten

from bar_popup import GLib, Gtk, show_menu


LOG_PATH = Path(GLib.get_user_cache_dir()) / "xfce4" / "notifyd" / "log"


def notification_text(log, group, key):
    try:
        return log.get_string(group, key)
    except GLib.Error:
        return ""


def add_notifications(menu):
    log = GLib.KeyFile()
    try:
        log.load_from_file(str(LOG_PATH), GLib.KeyFileFlags.NONE)
    except GLib.Error as error:
        if error.matches(GLib.file_error_quark(), GLib.FileError.NOENT):
            menu.append(Gtk.MenuItem(label="No recent notifications"))
        else:
            menu.append(Gtk.MenuItem(label="Could not read notification history"))
        return

    groups, _ = log.get_groups()
    entries = []
    for group in groups:
        timestamp = GLib.DateTime.new_from_iso8601(group, None)
        if timestamp:
            entries.append((timestamp.to_unix(), group, timestamp))

    if not entries:
        menu.append(Gtk.MenuItem(label="No recent notifications"))
        return

    for _, group, timestamp in sorted(entries, reverse=True):
        app = notification_text(log, group, "app_name") or "Notification"
        summary = notification_text(log, group, "summary")
        body = notification_text(log, group, "body")
        heading = shorten(app, width=35, placeholder="…")
        heading += "  ·  " + timestamp.to_local().format("%d %b, %H:%M")
        lines = [heading]
        if summary:
            lines.append(fill(shorten(summary, width=120, placeholder="…"), width=52))
        if body:
            lines.append(fill(shorten(body, width=180, placeholder="…"), width=52))
        menu.append(Gtk.MenuItem(label="\n".join(lines)))


def populate_menu(menu):
    add_notifications(menu)
    menu.append(Gtk.SeparatorMenuItem())
    settings = Gtk.MenuItem(label="Notification Settings")
    settings.connect("activate", lambda _: subprocess.Popen(["xfce4-notifyd-config"], start_new_session=True))
    menu.append(settings)


if __name__ == "__main__":
    show_menu("i3-notifications", "Recent notifications", populate_menu)
