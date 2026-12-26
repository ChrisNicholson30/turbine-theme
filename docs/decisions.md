# Turbine: design decisions

What changed in 2.0, what was tried, and why the winner won. The palette lives in [`build/tokens.py`](../build/tokens.py); the measurements are in [`contrast.md`](contrast.md).

```mermaid
%%{init: {"theme":"base","themeVariables":{"git0":"#FF803D","gitBranchLabel0":"#140A04","cScale0":"#A0DCF5","cScaleLabel0":"#16171A","cScaleInv0":"#46474E","cScale1":"#81BEFF","cScaleLabel1":"#16171A","cScaleInv1":"#46474E","cScale2":"#C9B0F7","cScaleLabel2":"#16171A","cScaleInv2":"#46474E","cScale3":"#EED681","cScaleLabel3":"#16171A","cScaleInv3":"#46474E","cScale4":"#F2A670","cScaleLabel4":"#16171A","cScaleInv4":"#46474E","cScale5":"#F0A3B7","cScaleLabel5":"#16171A","cScaleInv5":"#46474E","cScale6":"#A0DCF5","cScaleLabel6":"#16171A","cScaleInv6":"#46474E","cScale7":"#81BEFF","cScaleLabel7":"#16171A","cScaleInv7":"#46474E","cScale8":"#C9B0F7","cScaleLabel8":"#16171A","cScaleInv8":"#46474E","cScale9":"#EED681","cScaleLabel9":"#16171A","cScaleInv9":"#46474E","cScale10":"#F2A670","cScaleLabel10":"#16171A","cScaleInv10":"#46474E","cScale11":"#F0A3B7","cScaleLabel11":"#16171A","cScaleInv11":"#46474E"}}}%%
mindmap
  root((Turbine))
    Idea
      Heat-tinted titanium
      Structure runs cool
      Data runs hot
      One flame marks where you are
    Source
      tokens.py in OKLCH
      color.py gamut and contrast
      Gates
        WCAG AA text
        Colour-vision separation
        Zed schema keys
        Files match the generator
    Editors
      Zed
        190 keys and 58 captures
        Vim pills
        Git and diffs
      Xcode
    Command line
      Claude Code
        3 themes
        Orange robot
        244 aviation spinner verbs
        Plugin
      Terminals
        Terminal.app
        iTerm2
        Ghostty
        Warp
    Identity
      Rendered icon
      Small-size mark
      Wallpapers
        Mac 6K
        iPhone 17 Pro
        iPad 11-inch
        Apple Watch
      Site
    Delivery
      Turbine.command
        Menu
        Commands
      Checksums
      Daily updates
```

## 1. The idea

Heat titanium and it grows a clear oxide film. Light reflected from the top and bottom of that film interferes, and the thickness alone decides which colour you see. [`art/oxide.py`](../art/oxide.py) computes the sequence, and each syntax colour takes its hue from one point on it.

| Token | Film | Used for |
|---|---|---|
| `blue` | 50 nm | Functions, information, modified files |
| `ice` | 74 nm | Types |
| `straw` | 119 nm | Strings |
| `copper` | 130 nm | Numbers, constants |
| `rose` | 137 nm | Escapes, macros, attributes |
| `violet` | 157 nm | Keywords |
| `flame` | burning, not oxide | Caret, focus, active line, current match |

Green, amber and red are never syntax. In an editor they always mean git or diagnostics, so a red word is always a problem.

## 2. Colour, round one: five directions

![Five colour directions in the same editor mock-up](img/colour-round-1.jpg)

| Direction | Verdict |
|---|---|
| A, straw accent | Gold caret, gold types and an amber warning were three yellows with three meanings |
| B, anodised blue accent | Calm and competent, and looks like every other dark theme |
| C, Afterburner | The orange was the best thing on the sheet, but spread over keywords it became noise |
| D, Monocrystal | Beautiful in a still, too quiet to scan |
| E, violet flash | Straw keywords pull the eye to `let` and `pub`, the least interesting words on the page |

What carried forward: the full oxide sequence from A, and C's orange held back for one job.

## 3. Colour, round two: one rule, four treatments

![Four treatments of the cool-structure, hot-data rule](img/colour-round-2.jpg)

Splitting the hues by temperature fixed the scanning problem: cool words are the skeleton, warm words are the values. F1's neutral graphite and F4's deeper chroma were combined for the final palette. F2 and F3 showed that the caret has to be the flame; in blue or straw it disappears into the code.

## 4. Measured, then corrected

Three choices changed because a measurement failed:

- **Violet and blue merged for red-green colour blindness.** The distance between them was 2.8 in the dark variants and 1.5 in the light one (OKLab ΔE × 100). They are now separated by lightness as well as hue. The floors are 4.5 under simulated protanopia, deuteranopia and tritanopia, and 7 for typical vision.
- **Straw and copper had the same problem** and the same fix, so strings are clearly lighter than numbers in every variant.
- **Subsonic's flame missed 4.5:1 on the active line** at 4.34:1, and its blue missed on panels at 4.42:1. Both were darkened.

## 5. The three variants

| Variant | Canvas | Notes |
|---|---|---|
| Hypersonic | `#000000` | Unlit pixels on OLED. Text is held a little below full brightness, because maximum contrast on true black smears for many readers |
| Supersonic | `#16171A` | Neutral graphite, so the hues are the only colour in the room |
| Subsonic | Cool near-white | The old cream canvas tinted every colour on it. Ceramic does not |

## 6. The icon

![Eight steps from the first rotor to the finished icon](img/icon-rounds.jpg)

Read left to right, top to bottom. The first rotors were dark and thin, and the three-blade version read as a ship's propeller. The core was blown out to white, then the housing looked like camouflage. A ringed hub looked like an eyeball, and a polished one hid the fire. The final version looks down the throat: a second compressor stage silhouetted against the flame, set in forged carbon composite.

The metal is not painted. It is a physical titanium conductor under a TiO₂ film whose thickness changes along each blade, so the renderer produces the colours. Below 48 px the housing and the second stage turn to mud, so small sizes use a separate seven-blade vector mark ([`art/mark.py`](../art/mark.py)).

## 7. The wallpapers

![Wallpaper composition trials](img/wallpaper-rounds.jpg)

The low camera angles were the most dramatic, but the hub ring floated in mid-air with nothing holding it up. A solid turned drum with the fire down inside it fixed that and became **Burner**. The front-on nested rotor became **Throat**. Burner won, so the iPhone, iPad and Watch now use it too. Each is its own render of the same rotor from the same camera position, reframed for the screen, not a crop of the Mac file.

Composition follows each screen: the iPhone and Watch rotors sit low so the time has dark space above, and Throat leaves the right side of the Mac clear for desktop icons. On the iPhone and Watch the floor behind the blades is hidden from the camera, so those OLED pixels switch off while the metal keeps its reflections.

## 8. Zed decisions

These carry over from 1.x and still hold.

- **Current schema, not v0.2.0.** The shipped file sets all 190 keys of Zed's current theme schema. Unset `version_control.*` keys fall back to Zed's stock green and red, which would be off-palette in the gutter. Older builds ignore keys they do not know, and `--strict` still emits a v0.2.0-only file.
- **`ghost` is a legible floor.** Comments, line numbers, placeholders, predictive text and the terminal's bright black are all read, so they all clear 4.5:1. `disabled` is for inert controls and invisibles only.
- **One interaction ramp.** Hover is `border`, pressed is `border_hi`, on every surface. A hover that matches its panel is invisible.
- **Status backgrounds carry their hue** at 12 %, so an error popover does not look like a warning.
- **Passive matches are cool, the current one is hot.** Search results are blue washes; the match you are on is flame.
- **Vim pills.** Normal is blue, visual is violet, replace is red, and insert is flame: the burner is lit when keystrokes land in the file.

## 9. Claude Code decisions

- **The robot is a theme token.** `clawd_body` and `clawd_background` are not in the published documentation. They were found in the CLI and confirmed by running it. If a future release renames them, the robot returns to its default colour and nothing else changes.
- **Claude Code does not paint its own canvas.** It uses the terminal's background and default text. The theme matches exactly only when the terminal, or Zed's terminal panel, also runs Turbine. That is why the terminal ports exist.
- **The spinner replaces, not appends.** `mode: replace` means every verb is aviation. The list is [`ports/claude-code/spinner-verbs.json`](../ports/claude-code/spinner-verbs.json).

## 10. Installer decisions

- **One file, two ways in.** `Turbine.command` opens a menu when it is double-clicked or run on its own, and takes commands for scripts and the daily update. It replaced `install.sh`.
- **The artwork is computed.** The rotor is a small awk shader that draws two pixels per character cell with `▀`, using the oxide ramp. The wordmark, the progress line and every menu colour come from the tokens. Terminals limited to 256 colours get a mapping that holds the hues, because the nearest match turns the flame salmon.
- **It is tested on a real Mac.** [`build/test_command.py`](../build/test_command.py) drives the whole menu, and [`build/test_install.py`](../build/test_install.py) installs and removes every app with stand-ins for the macOS tools. PatchKiln runs both on a Mac; there is no hosted CI. Three bugs showed only on macOS: Apple's bash reads the bytes of `▌` as part of a variable name; a helper process that ends mid-redraw interrupts the write; and controlling Terminal from another app stops at a permission prompt.
- **Terminal is checked, not trusted.** As it starts, Terminal can save its own settings over the new default. The installer writes the default again until it has stayed for three seconds, and says so if it never does.
- **The menu forgives, the work does not.** A failed redraw is drawn again. Installing runs as a separate job that stops at the first error and always says why.
- **It never edits Zed's settings.** Those files allow comments, which a rewrite would destroy. It prints the snippet instead.
- **It edits Claude Code's settings only when asked**, after a timestamped backup, and refuses if the file is not valid JSON. Uninstalling puts the previous theme and spinner back, unless you have changed them since.
- **Every download is checked** against `ports/manifest.txt` before anything is replaced.
- **The zip exists for one reason.** A browser drops the executable bit from a plain download, and a double-click then fails. A zip keeps it.

The original 1.x brief is kept in [`design-brief-v2.md`](design-brief-v2.md) for history. Its palette is retired.
