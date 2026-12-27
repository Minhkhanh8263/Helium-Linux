# Helium Linux Beta

A minimal Linux desktop experience featuring customizable desktop widgets, a circular ripple light/dark theme transition, a Start menu, Control Center, command palette, and its own installer.

> **Note:** The system interface is in English. All preview screenshots were captured directly from Helium's code on a virtual display without a GPU (so blur appears as a blurred wallpaper).

## Features

### Boot & Login

* **Boot animation:** Helium atom and `He` element tile shrink down, followed by a spinning arc.

* **Login screen (`arh`):** Serif clock and pro tip card matching the desktop light or dark mode.

* **Password prompt:** Background blurs gradually as the password box slides up, shaking on an incorrect password.

### Desktop & Widgets

* **Light & dark themes:** Same layout with a night version of the wallpaper.

* **Theme transition:** Circular ripple animation expanding outward when switching from light to dark.

* **Widgets:** Clock (with rolling digit animation), calendar, weather, music, and pro tip. Drag to move, hover and click `×` to remove, or right-click to edit and add. *(The weather card shows an error in the preview because the capture machine had no connection to the weather service.)*

### Taskbar, Start & Control Center

* **Start menu:** Search and launch apps, pin to the taskbar, lock, log out, or shut down.

* **Control Center (`Win + A`):** Sidebar with quick toggles, brightness, volume, light/dark switch, and music controls.

* **Desktop context menu:** Open terminal, take a screenshot, change wallpaper, or add widgets.

* **Command palette (`Ctrl + Space`):** Type an app name or command to run it quickly.

### Window Management & Lock Screen

* **Window controls:** Minimize, maximize (leaves the taskbar visible, not full screen), and close.

* **Animations:** Smooth fade-in and slide-up on open, with animations on close and minimize.

* **Window snapping:** `Win + ←` or `Win + →` to split the screen.

* **Lock screen (`Win + L`):** Apps and music keep running behind it, with music controls and a pro tip. Unlocking blurs the background during password entry and lifts content back in.

### Settings

* **Appearance:** Light/dark mode, custom accent color, built-in wallpapers, solid color, or your own image.

* **Widgets:** Add widgets, change city, and enter an API key for AI-generated pro tips.

* **Display:** Monitor detection, resolution and scaling, with automatic revert if unconfirmed.

* **HeliumDriver *(untested install)*:** Detects hardware and suggests NVIDIA, AMD, Intel, and Wi-Fi drivers.

* **Security *(`ufw` untested)*:** Toggle the `ufw` firewall and screen lock.

* **Shortcuts:** View system shortcuts inside Settings.

### Knowing issue
* Control center bug, when choosing and click feature it show capture image, loop
  
* auto hide it not show up taskbar when move the mouse to taskbar

* Clock deviate in lock screen 2.5 px

### First-Run Setup & Installer

* **First-run setup:** Choose light/dark mode, taskbar visibility, and whether to install to disk.

* **Installer:** Select a target drive and create a user. *(Warning: erases the entire selected drive.)*

* **Blue error screen:** Appears when a session crashes. Preview it anytime by running `helium-bsod`.

### Also Included

* Wi-Fi (`nmcli`) and Bluetooth (`bluetoothctl`) in Settings *(not yet tested with real devices)*.

* Built-in apps: Browser, Files, Editor, Photos, `mpv` media player, and Terminal.

* Night light, do not disturb, screenshots, reduced motion, and high contrast.

## Keyboard Shortcuts

| Shortcut | Action | 
| ----- | ----- | 
| `Win + A` | Open Control Center | 
| `Ctrl + Space` | Open command palette | 
| `Win + ←` / `Win + →` | Snap window to left or right half | 
| `Win + L` | Lock screen | 
| `helium-bsod` | Preview the blue error screen in Terminal | 

## Known Issues & Untested Items

* **Beta ISO bug:** `Win + ↑` snaps the window to the right half instead of maximizing it. The maximize button on the title bar works properly. This is already fixed in the source code, but the current Beta ISO release does not include the fix yet.

* **Untested:** Real hardware, UEFI boot, multiple monitors, audio, weather, AI-written pro tips, driver installation with automatic reboot, `ufw` firewall, Wi-Fi (`nmcli`), Bluetooth (`bluetoothctl`), and real GPU-backed blur.

## Download

Download the ISO from [GitHub Releases](https://github.com/Minhkhanh8263/Helium-Linux/releases/tag/Beta).

## Web Preview

Visit the [live web preview](https://minhkhanh8263.github.io/Helium-Linux/) (or open `index.html` in any browser) to browse the minimal landing page, filter all 25 screenshots by category, view them in a lightbox, check shortcuts, and read the Q&A.

## Tip

**Monero (XMR) only** — more update! more bug fix! More faster

```
47DLjozkFaCFLvUEN6AB1qWFSnmFJ5WrTGM9hHC7QNmK1diuDoQqb8b3vQZApJH4siHyS9W9cfbxaT9NF5Xe9DZF7VgenZe
```

*This Linux is wild, just a little old-school.*
