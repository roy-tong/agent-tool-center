# UI automation helpers

Use maintained macOS automation tools instead of compiling the legacy Swift scripts.

```bash
brew install cliclick
./click_at 640 420
```

Scrolling uses [Hammerspoon](https://www.hammerspoon.org/) and its optional `hs` CLI:

```bash
./scroll_at 640 420 -3
```

Both helpers require the user's macOS Accessibility permission and act on the current desktop. They are deliberately not exposed as autonomous agent tools. `click_at.swift` and `scroll_at.swift` remain as legacy source references; the shell entry points above are the maintained path.
