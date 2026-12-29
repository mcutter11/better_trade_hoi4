# Better Trade for Hearts of Iron IV

Set a different export policy for each resource. You can put steel on Free Trade while keeping rubber at home. The in-game panel and ZIP are named **Resource Trade**.

## Requirements

- Hearts of Iron IV for Windows x64, **1.20.2.1 (cd8b)**. The native plugin and focus overrides target this build.
- [BlitzLink beta](https://github.com/mcutter11/blitzlink/tree/beta) with native ZIP support.

## Install and play

1. Build the ZIP below or get a trusted copy from your multiplayer host.
2. Place **ResourceTrade.zip** in `%LOCALAPPDATA%\BlitzLink\mods`. Leave it zipped. BlitzLink loads native code automatically.
3. Launch through BlitzLink and open **Politics > Trade Law**. Click a percentage to apply it immediately.

Each change costs **20 political power**. Opening the panel is free. Oil, aluminium, rubber, tungsten, steel, chromium and coal each contribute one seventh of the national trade bonuses and penalties.

| Policy | Base share available for export |
| --- | ---: |
| Closed Economy | 0% |
| Limited Exports | 25% |
| Export Focus | 50% |
| Free Trade | 80% |

The percentages control availability. Actual sales depend on demand. The original national trade law is replaced with a neutral slot so its bonuses do not stack.

## AI and national focuses

AI countries review domestic production and consumption every month. They can lower exports several tiers to relieve shortages. They raise exports one tier at a time when the next tier leaves at least one spare unit. They pay the same 20 PP as players.

Focus rewards that would change trade law give **140 PP** to the affected country, enough to set all seven policies. Other independent rewards remain. This covers both German Autarky focuses. Japan's National Defense State changes an economy law and keeps its original effect.

## Build from source

Use Python 3 and x64 w64devkit. From the repository root, adjust both paths to your local installation.

```powershell
python -B build_mod.py --toolchain "C:\w64devkit" --game-dir "D:\Games\Hearts of Iron IV"
```

The build compiles the DLL, checks the game version, generates the interface and focus overrides from local game files, and runs the native and script tests. The output is `build\ResourceTrade.zip`. The [BlitzLink SDK header](sdk/blitzlink.hpp) and [its license](sdk/LICENSE) are included. You can build the mod independently of the launcher.

## Compatibility

- Keep a separate save and leave the mod enabled when continuing a converted campaign.
- Mods that reorder resources, replace the same focus trees or move the government slots can conflict.
- For multiplayer, use the same BlitzLink build and share one identical ZIP with all players. Separate builds can produce different fingerprints. Live multiplayer synchronization still needs in-game testing.
