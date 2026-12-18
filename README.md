# My i3 Window manager documentation

My personal [i3](https://i3wm.org/) setup for Debian: a dark theme with gaps, a bottom bar
built on [i3blocks](https://github.com/vivien/i3blocks), a German/Arabic keyboard switcher,
screenshots, audio controls, auto-lock and three-monitor workspaces.

<p align="center">
  <img src="docs/screenshot.jpg" alt="Desktop with the i3 bar" width="800">
</p>

## Installation

```sh
# 1. Back up any existing config
mv ~/.config/i3 ~/.config/i3.bak 2>/dev/null

# 2. Clone
git clone git@github.com:dev-Toumeh/myi3-config.git ~/.config/i3
cd ~/.config/i3

# 3. Create the machine-specific config (required, see below)
cp config.local.example config.local
$EDITOR config.local

# 4. Check the config, then restart i3 in place
i3 -C -c ~/.config/i3/config
i3-msg restart        # or press $mod+Shift+r
```

> Use **restart** (`$mod+Shift+r`), not reload, after changes. A reload does not re-run
> `exec_always` commands, so the bar helpers, auto-lock and xrandr layout would not update.

## Machine-specific settings: `config.local`

`config` is shared and contains no user or machine paths. Paths are built from `$HOME`.
Anything that depends on a specific computer lives in **`config.local`**. That file is
listed in `.gitignore` and never committed. `config.local.example` is the template.

`config.local` currently holds:

| Setting | Why it is local |
|---|---|
| `exec_always xrandr ...` | Monitor names, resolutions and positions differ per machine (`xrandr --query`). |
| Notification daemon (`xfce4-notifyd`) | Its path depends on distro and architecture. |

**Important i3 limitation:** `config.local` is included at the **end** of `config`.
It can use variables defined in `config` (`$fm`, `$i3_scripts`, ...), but variables
defined with `set` inside `config.local` are **not** visible in `config`. Put complete
directives (`exec`, `workspace ... output ...`, `bindsym ...`) there, not variables
meant for the main file.

A related i3 rule: a variable whose value contains another i3 variable is not
expanded reliably. Use i3 variables directly in the command, or move logic into a
script in `scripts/`.

Screenshots are saved to `$SCREENSHOT_DIR`, default `~/Pictures/Screenshots`
(`scripts/screenshot`).

### Settings in `config` you may need to change

| Variable / place | Default | Meaning |
|---|---|---|
| `$fm`, `$sm`, `$tm` | `DP-0.1`, `DP-0.2`, `DP-4` | First, second and third monitor. Workspaces 1–4, 5–8 and 9–10 go to them. `$tm` is also the output whose brightness the bar controls. |
| `$launcher_path` | `$HOME/.local/bin:/snap/bin:...` | `PATH` used by rofi so it finds user and snap apps. |
| `$python` | `/usr/bin/python3` | Python used by the helper scripts. |

On a single-monitor machine, set `$fm`, `$sm` and `$tm` to the same output name.

## Dependencies

Debian package names:

```sh
sudo apt install i3 i3blocks i3lock xautolock dex rofi maim xclip xdotool x11-utils \
  x11-xserver-utils pavucontrol wireplumber libnotify-bin xfce4-notifyd network-manager-gnome \
  python3 python3-gi python3-gi-cairo gir1.2-gtk-3.0 build-essential
```

| What | Needs |
|---|---|
| Bar | `i3blocks` |
| App launcher | `rofi` |
| Lock / auto-lock / suspend | `i3lock`, `xautolock`, `systemd` |
| Screenshots | `maim`, `xclip` |
| Audio keys and bar | `wpctl` (WirePlumber / PipeWire), `pavucontrol` |
| Keyboard switcher | `python3`, `libX11`, `setxkbmap` |
| Battery tray icon, notification popup | `python3-gi`, GTK 3, `xwininfo` |
| Monitors and brightness | `xrandr` |
| LocalSend button | Flatpak `org.localsend.localsend_app`, `xdotool`, `xprop` |
| Audio tray (`pasystray`) | An extracted pasystray in `~/.local/opt/pasystray` and a C compiler (`cc`). The script builds a small helper library into `~/.cache/i3` on first run. |

## Key bindings

`$mod` is the Super/Windows key and `$alt` is Alt.

| Keys | Action |
|---|---|
| `$mod+Return` | Terminal |
| `$mod+d` / `$mod+Shift+d` | rofi apps / rofi run |
| `$mod+Shift+q`, middle click | Close window |
| `$mod+$alt+h/j/k/l`, `$mod+Arrows` | Focus |
| `$mod+Shift+h/j/k/l`, `$mod+Shift+Arrows` | Move window |
| `$mod+h` / `$mod+v` | Split horizontal / vertical |
| `$mod+f` | Fullscreen |
| `$mod+s` / `$mod+w` / `$mod+e` | Stacking / tabbed / toggle split |
| `$mod+Shift+space` / `$mod+space` | Toggle floating / focus floating ↔ tiling |
| `$mod+Shift+minus` / `$mod+minus` | Send to / show scratchpad |
| `$mod+1..0` / `$mod+Shift+1..0` | Go to / move to workspace |
| `Ctrl+Left` / `Ctrl+Right` | Previous / next workspace |
| `$mod+r` | Resize mode |
| `$mod+Shift+a` | Audio settings (pavucontrol) |
| `Ctrl+space` | Switch keyboard layout (DE ↔ AR) |
| `Print` / `Shift+Print` | Screenshot full screen / area (saved and copied) |
| `$mod+F10` / `$mod+Shift+F10` | Area screenshot / full screenshot after 5 s |
| `$alt+Shift+4` | Area screenshot |
| `$alt+Shift+5` | Open or focus OBS |
| `$mod+Shift+x` | Lock screen |
| `$mod+Shift+z` | Turn the screens off |
| `$mod+Pause`, `$mod+$alt+p` | System menu: lock, logout, suspend, hibernate, reboot, shutdown |
| `$mod+Shift+c` / `$mod+Shift+r` / `$mod+Shift+e` | Reload / restart / exit i3 |

## Bar blocks

Defined in `i3blocks.conf`. The scripts are in `scripts/`, which i3blocks receives as `$SCRIPT_DIR`.

| Block | Clicks |
|---|---|
| Microphone | Left: mute. Right: input settings. Wheel: volume. |
| LocalSend | Left: show or hide the window (it lives in the scratchpad). |
| Memory, CPU | Display only |
| Time | Display only |
| Keyboard layout | Left: layout menu |
| Notifications 🔔 | Left/right: notification history |
| Brightness | Left/wheel up: brighter. Right/wheel down: dimmer. Only works on outputs with a hardware `Backlight` property (laptop panels). |
| Volume | Same as the microphone, for output |

## Automatic behavior

- **Auto-lock:** locks after 20 minutes idle and suspends 5 minutes later if still locked (`scripts/lock-and-suspend`).
- **Low battery:** warns at 15% and suspends at 10% (`scripts/low-battary.sh`, reads `BAT0`). On desktops without a battery the script just fails quietly.
- **Keyboard:** starts with layouts `de,ar`.

## Credits

`scripts/` is based on the community [i3blocks-contrib](https://github.com/vivien/i3blocks-contrib)
blocklets, each with its own license. The rest is under the MIT license in `LICENSE.txt`.
