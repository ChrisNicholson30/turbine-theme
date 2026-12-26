<p align="center"><img src="site/assets/logo-320.png" width="160" alt="Turbine icon: a heat-tinted titanium rotor around an orange core"></p>

# Turbine

One theme for [Zed](https://zed.dev), Claude Code, Xcode and your terminal, coloured the way titanium colours itself when it gets hot. Three variants, one token file, every tool the same.

**Site:** https://chrisnicholson30.github.io/turbine-theme/

| Variant | Canvas | Use it for |
|---|---|---|
| **Turbine Hypersonic** | `#000000` | OLED screens, low light |
| **Turbine Supersonic** | `#16171A` graphite | The desk, long sessions |
| **Turbine Subsonic** | `#F7F8F9` ceramic white | Daylight, glare |

The rule behind every colour: **structure runs cool, data runs hot, and one flame marks where you are.** Keywords, functions and types are violet, blue and ice. Strings, numbers and constants are straw and copper. The orange is the caret, the focused pane, the active line and the current match. Green, amber and red only ever mean git or diagnostics.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/chrisnicholson30/turbine-theme/main/Turbine.command | bash
```

<p align="center"><img src="site/assets/installer.webp" width="800" alt="The installer menu in a terminal: a turning titanium rotor beside a list of apps to install Turbine for"></p>

This opens the menu. It ticks the apps it finds; untick some, or tick **All apps**. Moving through the variants recolours the window, so you see each one before you choose.

| In the menu | Does |
|---|---|
| **Install** | Puts the right file in each app you ticked. Can also switch Claude Code and Terminal to Turbine, and check for updates once a day |
| **Update** | Fetches the latest files for the apps that have Turbine |
| **Change variant** | Previews the three variants and switches Claude Code and Terminal |
| **Uninstall** | From some apps or all of them. Claude Code and Terminal get back the settings they had before |

To double-click instead, download [`Turbine.zip`](https://github.com/chrisnicholson30/turbine-theme/raw/main/site/assets/Turbine.zip) and open `Turbine.command` inside it. macOS blocks the first try, because the file comes from the internet and is not notarised by Apple. Allow it in System Settings → Privacy & Security → Open Anyway, or use the command above, which is not affected.

After installing, two apps need nothing more and the others need one step:

| App | Last step |
|---|---|
| **Claude Code**, **Terminal** | None if you left "Switch it on now" ticked. Restart Claude Code if it is open |
| **Zed** | Open `theme selector` and pick a variant. To follow the system, paste the snippet the installer prints |
| **Xcode** | Restart it, then Settings → Themes → Turbine |
| **iTerm2** | Settings → Profiles → Colors → Color Presets → Import, from the path the installer prints |
| **Ghostty** | Set `theme = light:Turbine Subsonic,dark:Turbine Supersonic` |
| **Warp** | Settings → Appearance → Themes |

Every download is checked against a list of checksums, and nothing is replaced until all of them match. Claude Code's settings are backed up before each change. Zed's settings are never edited, because they allow comments that a rewrite would destroy.

<details>
<summary>Without the menu</summary>

The daily update keeps a copy at `~/.local/share/turbine-theme/Turbine.command`. Run it to open the menu again, or add a command:

| Command | Does |
|---|---|
| `Turbine.command install` | Install for every app it finds |
| `Turbine.command install --only zed,claude --apply` | Install for two apps and switch Claude Code over |
| `Turbine.command variant subsonic` | Switch Claude Code and Terminal to another variant |
| `Turbine.command update` | Fetch the latest files |
| `Turbine.command status` | Show what is installed |
| `Turbine.command uninstall --only ghostty` | Remove it from one app; leave out `--only` to remove everything |

Other options: `--only all`, `--variant NAME`, `--no-auto`, `--ref BRANCH`. To pass them to the one-line install: `curl … | bash -s -- install --apply`.

</details>

### Claude Code

The theme colours the whole interface, including the robot, which is orange. Claude Code does not paint its own background, so the match is exact when the terminal around it, or Zed's terminal panel, also runs Turbine.

To install only the themes, as a plugin:

```
/plugin install turbine --marketplace ChrisNicholson30/turbine-theme
```

A plugin cannot change the spinner. For that, use the installer, or copy `spinnerVerbs` from [`ports/claude-code/spinner-verbs.json`](ports/claude-code/spinner-verbs.json) into `~/.claude/settings.json`. There are 244 of them, from *Spooling up* to *Vacating the runway*.

### Zed, for development

Clone this repository, run `zed: install dev extension` and pick the folder. The extension is not in the Zed store yet; `extension.toml` is ready for it.

## Wallpapers and icon

| Screen | Files in [`wallpapers/`](wallpapers) | Size |
|---|---|---|
| Mac, 6K | `turbine-mac-6k-burner`, `turbine-mac-6k-throat` | 6016 × 3384 |
| iPhone 17 Pro | `turbine-iphone-17-pro-4k` | 1766 × 3840 |
| iPad 11-inch | `turbine-ipad-11-4k-landscape`, `turbine-ipad-11-4k-portrait` | 3840 × 2647, 2647 × 3840 |
| Apple Watch | `turbine-watch-ultra-49mm`, `-46mm`, `-42mm` | Native |

The icon is in [`icon/`](icon): a 1024 px PNG, a macOS `.icns` and the small-size vector mark.

Everything is path-traced in Blender from the scripts in [`art/`](art). The metal is not painted: it is titanium under a TiO₂ film whose thickness varies along each blade, and the renderer produces the colours.

## Palette

| Token | Hypersonic | Supersonic | Subsonic | Job |
|---|---|---|---|---|
| `bg` | `#000000` | `#16171A` | `#F7F8F9` | Editor canvas, terminal |
| `surface` | `#0F0F12` | `#1E1E22` | `#EEEEF1` | Panels, tab bar, status bar |
| `elevated` | `#18181B` | `#26272B` | `#FFFFFF` | Menus, popovers |
| `text` | `#DDDAD5` | `#E4E1DB` | `#24252C` | Code and prose |
| `muted` | `#92939B` | `#999BA3` | `#5C5D67` | Punctuation, secondary text |
| `ghost` | `#7E8087` | `#888992` | `#676872` | Comments, line numbers, placeholders |
| `sel` | `#29294B` | `#343559` | `#D6D8F7` | Selection |
| `flame` | `#FF803D` | `#FF803D` | `#BE4400` | Caret, focus, active line, current match |
| `violet` | `#AE88F2` | `#AE88F2` | `#5620A6` | Keywords |
| `blue` | `#7BBFFF` | `#7BBFFF` | `#006CC3` | Functions, links, modified files |
| `ice` | `#99E1F8` | `#99E1F8` | `#005D6A` | Types |
| `straw` | `#ECD583` | `#ECD583` | `#8C6A00` | Strings |
| `copper` | `#F4A671` | `#F4A671` | `#773200` | Numbers, constants |
| `rose` | `#E7809E` | `#E7809E` | `#AA0F4D` | Escapes, macros, attributes |
| `green` | `#6FD395` | `#6FD395` | `#037441` | Added, success |
| `amber` | `#FCBA43` | `#FCBA43` | `#935D00` | Warning, conflict |
| `red` | `#F95B57` | `#F95B57` | `#C4111A` | Error, deleted |

Everything you read clears WCAG AA (4.5:1) in every variant, and most of the dark variants clear AAA. Syntax hues also keep a minimum distance under simulated protanopia, deuteranopia and tritanopia. The numbers are in [`docs/contrast.md`](docs/contrast.md). What was tried and why this won is in [`docs/decisions.md`](docs/decisions.md).

## Build

Python 3.10 or later, no dependencies.

```sh
python3 build/build_theme.py            # regenerate every theme and the site data
python3 build/build_theme.py --check    # fail if a committed file is stale
python3 build/build_theme.py --report   # contrast and colour-vision gates
python3 build/validate_turbine.py themes/turbine.json build/schema_keys.txt
python3 build/test_command.py           # drive the installer menu in a throwaway home
```

```mermaid
flowchart LR
  T[build/tokens.py] --> G[build_theme.py]
  G --> Z[themes/turbine.json]
  G --> P[ports/]
  G --> S[site/index.html]
  G --> R[docs/contrast.md]
  P --> C[Claude Code]
  P --> X[Xcode]
  P --> E[Terminal, iTerm2, Ghostty, Warp]
  Z --> I[Turbine.command]
  P --> I
```

```
Turbine.command   the installer: menu, commands and daily update

themes/      Zed theme family (generated)
ports/       Claude Code, Xcode and terminal themes (generated), spinner verbs, checksums
build/       tokens, generator, port writers, validator, Zed schema key lists
art/         Blender scenes for the icon and wallpapers, oxide colour model, vector mark
icon/        app icon
wallpapers/  finished wallpapers
site/        showcase site, published by the pages workflow
docs/        decisions, contrast report, the 1.x brief
```

The Zed file targets the current theme schema (190 keys). Older builds ignore keys they do not know. For a file with only the published v0.2.0 keys, run `python3 build/build_theme.py --strict --out FILE`.

## Licence

MIT. See [`LICENSE`](LICENSE). The site's fonts, Archivo and JetBrains Mono, are under the SIL Open Font Licence; copies are in `site/assets/fonts/`.
