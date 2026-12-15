import re
import subprocess

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_foreign("cairo")
from gi.repository import Gdk, GdkPixbuf, GdkX11, Gio, GLib, Gtk


UPOWER_NAME = "org.freedesktop.UPower"
BATTERY_PATH = "/org/freedesktop/UPower/devices/DisplayDevice"
ARTWORK_SCALE = 1.7
WIDGET_WIDTH = 41
WIDGET_HEIGHT = 34


def duration(seconds):
    hours, minutes = divmod(max(1, (seconds + 59) // 60), 60)
    if hours and minutes:
        return f"{hours} h {minutes} min"
    if hours:
        return f"{hours} h"
    return f"{minutes} min"


def dock_frame(window_id):
    while True:
        try:
            tree = subprocess.check_output(
                ["xwininfo", "-id", hex(window_id), "-tree"],
                text=True, stderr=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError:
            return None
        root = re.search(r"Root window id: (0x[0-9a-f]+)", tree)
        parent = re.search(r"Parent window id: (0x[0-9a-f]+)", tree)
        if not root or not parent:
            return None
        if root[1] == parent[1]:
            return window_id
        window_id = int(parent[1], 16)


class BatteryTray(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.i3wm.BatteryTray")
        self.slots = []
        self.position = None

    def do_activate(self):
        if self.slots:
            return
        try:
            self.device = Gio.DBusProxy.new_for_bus_sync(
                Gio.BusType.SYSTEM, Gio.DBusProxyFlags.GET_INVALIDATED_PROPERTIES,
                None, UPOWER_NAME, BATTERY_PATH, UPOWER_NAME + ".Device", None,
            )
        except GLib.Error as error:
            print(f"Battery status is unavailable: {error.message}")
            return

        blank = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, 24, 24)
        blank.fill(0)
        slot = Gtk.StatusIcon.new_from_pixbuf(blank)
        slot.set_name("i3-battery")
        self.slots.append(slot)

        self.window = Gtk.Window(type=Gtk.WindowType.POPUP)
        self.window.set_title("Battery")
        self.window.set_accept_focus(False)
        self.window.set_resizable(False)
        self.drawing = Gtk.DrawingArea()
        self.drawing.set_size_request(WIDGET_WIDTH, WIDGET_HEIGHT)
        self.drawing.connect("draw", self.draw)
        self.window.add(self.drawing)
        self.device.connect("g-properties-changed", self.refresh)
        self.hold()
        self.refresh()
        GLib.timeout_add(200, self.follow_tray)

    def read(self, name, default):
        property_value = self.device.get_cached_property(name)
        return property_value.unpack() if property_value is not None else default

    def tooltip(self, percent, state):
        heading = f"Battery · {percent}%"
        if state == 1:  # Charging
            seconds = self.read("TimeToFull", 0)
            detail = f"{duration(seconds)} until fully charged" if seconds > 0 else "Charging · Estimating time"
        elif state == 2:  # Discharging
            seconds = self.read("TimeToEmpty", 0)
            detail = f"{duration(seconds)} remaining" if seconds > 0 else "On battery · Estimating time"
        else:
            detail = {3: "Empty", 4: "Fully charged", 5: "Plugged in · Not charging", 6: "On battery"}.get(state)
        return f"{heading}\n{detail}" if detail else heading

    def refresh(self, *_):
        self.present = self.read("IsPresent", False) and self.read("Type", 0) == 2
        for slot in self.slots:
            slot.set_visible(self.present)
        self.percent = round(self.read("Percentage", 0))
        self.state = self.read("State", 0)
        self.drawing.set_tooltip_text(self.tooltip(self.percent, self.state))
        self.drawing.queue_draw()
        self.follow_tray()

    def follow_tray(self):
        display = self.window.get_display()
        areas = []
        if self.present:
            slot = self.slots[0]
            ready, _, area, _ = slot.get_geometry()
            if ready:
                foreign = GdkX11.X11Window.foreign_new_for_display(display, slot.get_x11_window_id())
                if foreign and foreign.is_viewable():
                    areas.append(area)
        if len(areas) != 1:
            self.window.hide()
            self.position = None
            return GLib.SOURCE_CONTINUE

        area = areas[0]
        x = area.x + (area.width - WIDGET_WIDTH) // 2
        y = area.y + (area.height - WIDGET_HEIGHT) // 2
        slot_id = self.slots[0].get_x11_window_id()
        position = (x, y, slot_id)
        if position != self.position:
            frame_id = dock_frame(slot_id)
            if frame_id is None:
                return GLib.SOURCE_CONTINUE
            frame = GdkX11.X11Window.foreign_new_for_display(display, frame_id)
            if not frame:
                return GLib.SOURCE_CONTINUE
            self.window.move(x, y)
            self.window.show_all()
            self.window.get_window().restack(frame, True)
            self.position = position
        return GLib.SOURCE_CONTINUE

    def draw(self, _widget, ctx):
        ctx.set_source_rgb(16 / 255, 19 / 255, 24 / 255)
        ctx.paint()
        artwork_size = 24 * ARTWORK_SCALE
        ctx.translate((WIDGET_WIDTH - artwork_size) / 2, (WIDGET_HEIGHT - artwork_size) / 2)
        ctx.scale(ARTWORK_SCALE, ARTWORK_SCALE)
        color = (0.97, 0.46, 0.56) if self.state == 2 and self.percent < 20 else (0.96, 0.97, 0.98)
        ctx.set_source_rgb(*color)
        label = str(self.percent)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        font_size = 16
        ctx.set_font_size(font_size)
        extents = ctx.text_extents(label)
        while extents.width > 15:
            font_size -= 0.5
            ctx.set_font_size(font_size)
            extents = ctx.text_extents(label)
        ctx.move_to(16 - extents.width / 2 - extents.x_bearing, 12 - extents.height / 2 - extents.y_bearing)
        ctx.show_text(label)

        ctx.set_source_rgb(1, 0.80, 0.26)
        ctx.move_to(6.1, 5)
        ctx.line_to(0.5, 12.8)
        ctx.line_to(3.5, 12.8)
        ctx.line_to(2.3, 19)
        ctx.line_to(7.9, 11)
        ctx.line_to(4.8, 11)
        ctx.close_path()
        ctx.fill()


if __name__ == "__main__":
    raise SystemExit(BatteryTray().run())
