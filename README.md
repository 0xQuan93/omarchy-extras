# Omarchy Extras

A pick-and-choose collection of desktop tools, shell plugins, and a theme by Quan.
Built on **Omarchy 4.0.2-1 with the Quickshell bar and Lua-based Hyprland configuration**.
This is an independent community project. Older Waybar-based installations are not supported by the installer.

| Component | What you get | Additional requirements |
| --- | --- | --- |
| `dashboard` | Machine stats, weather, news, focus timer, agent launchers, local chat | Python 3, systemd user session; Foot, btop, Codex and Ollama for their respective features |
| `wanderer` | Theme-aware reading room and daily desktop reading card | Dashboard (included automatically), Chromium, Hyprland Lua API |
| `weather` | Compact bar pill using your chosen Quan Home city | Dashboard (included automatically) |
| `radio` | SomaFM presets and MPRIS media controls | MPV, mpv-mpris (common `/usr/lib*` and `/etc/mpv/scripts` paths); stock Omarchy media service |
| `toonami` | Toonami Aftermath guide, channel switching, window/tile/mini/fullscreen modes | MPV, Hyprland Lua API, network access |
| `wavewarz` | Public battle feed, coin prices, optional local AI recaps | curl; Ollama for recaps |
| `notifications` | Custom notification service with persistent popup/history handling | Replaces the stock notification service |
| `theme` | Regalia ’89 palette and Signal Field wallpaper | Omarchy theme support |

## Marketplace plugin

The marketplace installs the **Extras bar menu**. It links to setup instructions, the
repository, and your optional local dashboard. It does not install or enable the
collection's components, start services, change your theme, or replace notifications.
Requires Omarchy Quattro/Quickshell and a default browser; no extra packages for the menu.

```bash
omarchy plugin add https://github.com/0xQuan93/omarchy-extras.git --enable
```

Click **Extras** to open the menu. Use Up/Down or Tab to select a link, Enter to
open it, and Escape or an outside click to close. The dashboard link expects you
to install the optional dashboard first. Opening external links uses your default browser.

```bash
omarchy bar move io.github.0xquan93.omarchy-extras --section left
omarchy plugin remove io.github.0xquan93.omarchy-extras
```

Removing this menu leaves separately installed components intact; remove those using
the component instructions below. Component manifests are installer inputs, not
additional plugins automatically enabled by marketplace installation.

## Optional components


Clone this repository, review the source, and preview your chosen components:

```bash
git clone https://github.com/0xQuan93/omarchy-extras.git
cd omarchy-extras
python3 install.py radio toonami theme
```

The default is a **read-only preview**. Install with:

```bash
python3 install.py radio toonami theme --apply
```

Use `all` to select every component, including the replacement notification daemon.
Install only what you want; weather and Wanderer automatically include the dashboard.
The installer checks dependencies but does not install system packages or download models.

Helpers are copied to `$XDG_DATA_HOME/omarchy-extras` (default `~/.local/share/omarchy-extras`).
Plugins go into `$XDG_CONFIG_HOME/omarchy/plugins`. Existing widget entries and unrelated
settings are preserved. Added widgets can coexist with stock widgets; remove the old bar
entry yourself if you prefer just one. Notifications explicitly disables `omarchy.notifications`.
No Hyprland config, gestures, keybindings, or autostart scripts are changed.

Changed files are backed up under `$XDG_STATE_HOME/omarchy-extras/backups/<timestamp>`
(default `~/.local/state/omarchy-extras/backups`). Each backup has a JSON manifest mapping
original paths to saved files; a null backup marks a newly created file. Settings are written
atomically. A service-start failure can leave the files installed: fix the reported problem
and rerun. `--no-start` installs service definitions without starting them.

## Use and customize

- **Dashboard:** open `http://127.0.0.1:8990`. Choose your city in Customize. Weather has no default location. Settings are created in the installed `dashboard/settings.json`; focus notes stay in your browser. Agent buttons use your installed `codex` from PATH and your existing account/config. Local chat needs an existing Ollama service at `127.0.0.1:11434`; the installer does not configure it. The local-agent button expects the `qwen3.5:4b` model. CPU temperature reads common hwmon sensors (`k10temp`, `zenpower`, `coretemp`, `cpu_thermal`, `acpitz`) and ignores GPU/NVMe thermals; machines without those sensors may still show unavailable.
- **Wanderer:** click the desktop card or visit `http://127.0.0.1:8990/wanderer/`. Edit the installed `dashboard/wanderer/readings.json` to choose your own links. Updates preserve that file. The card uses a Hyprland special workspace; no gestures are installed. Its appearance follows your active Omarchy palette.
- **Radio:** click the widget for presets; right-click plays/pauses your active media player. Stop radio affects only its dedicated MPV player. New playback starts at 40% volume, with no login autoplay. The helper loads `mpris.so` from common distro locations (Arch/Debian `/usr/lib/mpv-mpris`, Fedora `/usr/lib64/mpv`, or `/etc/mpv/scripts`) because MPV is started with `--no-config`.
- **Toonami:** click to load the guide, then choose a public station. Window, Tile, Mini and Fullscreen control its dedicated MPV window. Mini has width presets and four corners, with preferences lasting for your login session. Account-only channels open the provider's website. Provider availability and public APIs can change. An included public issuer chain supplements system certificate verification; no private keys are included and TLS verification remains enabled.
- **Wave Desk:** prices refresh every two minutes, battle data every minute. Recaps run on request through local Ollama. Configure optional `WAVE_DESK_HANDLE` and `WAVE_DESK_MODEL` with `systemctl --user edit quan-wavewarz.service`, adding `Environment=WAVE_DESK_HANDLE=yourhandle` under `[Service]`, then restart the service. No wallet connection is used. Desktop cards are positioned for the original layout; adjust margins in the QML for yours.
- **Theme:** run `omarchy theme set regalia-89` after installing `theme`. Installation alone does not change your theme.

The two Python services bind only to loopback (8990 and 8991). They are desktop companions
with local launch actions, not servers to expose to a network. Network feeds and streams
contact their named providers; local AI features contact your local Ollama server.

## Update or remove

Pull changes and rerun the same component command with `--apply`. Your dashboard settings
and reading list are preserved. Helpers are installed copies; moving the clone is fine.

To remove components, preview then apply (same safety model as install):

```bash
python3 install.py radio toonami --remove
python3 install.py radio toonami --remove --apply
python3 install.py all --remove --apply
```

Removal updates `shell.json` (drops the matching `oxquan.*` bar/plugin entries; for
`notifications` it also clears `omarchy.notifications` from `disabledPlugins` so the stock
daemon can load again), stops/disables matching user services unless `--no-start`, deletes
plugin folders, helpers, service units, and the copied `regalia-89` theme folder, and writes
a backup manifest under `$XDG_STATE_HOME/omarchy-extras/backups`. Removing `dashboard` also
removes `weather` and `wanderer` because they require it. Removing only `wanderer` drops the
desktop plugin; the dashboard keeps serving `/wanderer/` from the shared reading-room assets.
Stop radio/Toonami playback before removing those helpers, and switch themes before removing
`theme` if Regalia ’89 is active.

Dashboard `settings.json`, Wanderer `readings.json`, notification history under
`~/.local/state/omarchy/`, and prior backup manifests are left alone so a later reinstall can
reuse them. Restore individual backed-up files if needed; restoring an entire old
`shell.json` can undo later unrelated changes.

## Development and validation

```bash
python3 -m unittest discover -s tests -v
(cd dashboard && python3 -m unittest discover -v)
(cd radio && python3 -m unittest discover -v)
(cd toonami && python3 -m unittest discover -v)
(cd wavewarz && python3 -m unittest discover -v)
node --check dashboard/app.js
node --check dashboard/wanderer/app.js
```

The public package has automated backend and isolated installer checks. Its original
components were used on the author's desktop. The portable package still needs a fresh
Omarchy installation and listening checks; QML uses internal Omarchy APIs that may change.
Please include your Omarchy version, selected components, and relevant errors in bug reports.

## License and credits

MIT for this collection's code and original artwork; see [LICENSE](LICENSE).
Omarchy-derived shell code retains the upstream copyright and MIT license in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Brand names, external publications,
streams, and provider services remain their owners' material. No media content is bundled.
