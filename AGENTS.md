# Turbine

One heat-tinted titanium theme for Zed, Claude Code, Xcode and terminals, with an installer, wallpapers and a showcase site. The README lists the folders; `docs/decisions.md` explains the design.

## Rules

- **PatchKiln is the only CI.** GitHub Actions is switched off for this repository. Never add a workflow or switch it back on. The `no-hosted-ci` check fails if a workflow file returns.
- Colours live in `build/tokens.py`. `themes/`, `ports/`, `docs/contrast.md` and `site/assets/Turbine.zip` are generated, and so are the palette in `Turbine.command` and the theme data in `site/index.html`. Edit the source, then rebuild.
- `Turbine.command` must run in Apple's bash 3.2. Rebuild after editing it, because the zip holds a copy.

## Commands

```
patchkiln                              every check; needs a Mac
python3 build/build_theme.py           rebuild generated files
python3 build/build_theme.py --report  rebuild docs/contrast.md
python3 build/test_command.py          drive the installer menu
python3 build/test_install.py          install and remove every app, sandboxed
python3 -m http.server -d site 4321    preview the site
```

The art scripts need `bpy`, `numpy`, `pillow` and `scipy`. See the notes at the top of `art/wallpapers.py` and `art/export.py`.

## Release

The installer downloads from `main`, so a merge reaches users at their next daily update. The site on GitHub Pages was published by a workflow that no longer exists, so a merge does not update it.
