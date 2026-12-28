# Homebrew Tap — Timur Oral (`timurabi3/tap`)

Install any of Timur Oral's free macOS apps with a single Homebrew command:

```bash
brew tap timurabi3/tap
```

## Available Casks

| App | One-line install | Description |
|---|---|---|
| **Ayra Pet** | `brew install --cask timurabi3/tap/ayra-pet` | AI desktop pet for macOS backed by a local assistant |
| **Model Bar** | `brew install --cask timurabi3/tap/model-bar` | Floating macOS prompt optimizer & model picker |
| **SpeedBar** | `brew install --cask timurabi3/tap/speedbar` | Live download/upload speed monitor in the macOS menu bar |
| **SignMyIPA** | `brew install --cask timurabi3/tap/signmyipa` | Native macOS iOS `.ipa` signer (Apple Silicon) |
| **Sideloadly-Cert** | `brew install --cask timurabi3/tap/sideloadly-cert` | Intel app for macOS. Apple silicon needs [Rosetta](https://support.apple.com/en-us/102527). The cask installs the ZIP without zsign. |
| **WhatsApp Watusi 3** | `brew install --cask timurabi3/tap/whatsapp-watusi` | Standalone macOS WhatsApp with Watusi 3 (Apple Silicon) |

## Agent Skills (skills.sh)

```bash
npx skills add timurabi3/baton-mcp-agent-handoff
npx skills add timurabi3/cinema-scroll-web-agent-skill
```

## Upgrade / Uninstall

```bash
brew upgrade --cask timurabi3/tap/<app>
brew uninstall --cask timurabi3/tap/<app>
```

## License

MIT © [Timur Oral](https://github.com/timurabi3)
