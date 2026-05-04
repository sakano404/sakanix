# Sakanix Arch Linux Installer

An automated, interactive Arch Linux base system installer that runs directly from the live ISO. It guides you through each installation step with a clean terminal UI, handling everything from disk partitioning to bootloader setup.

---

## Requirements

- Booted into an **Arch Linux live ISO**
- **Internet connection** (verified automatically at startup)
- **Python 3.10+** (included in the live ISO)
- UEFI system with a GPT-compatible disk

---

## Usage

Boot into the Arch live environment, then run:

```bash
python main.py
```

> Must be run as **root**.

---

## Installation Steps

The installer walks through 21 sequential steps:

| # | Step | Description |
|---|------|-------------|
| 1 | Network Check | Verifies internet connectivity before proceeding |
| 2 | Timezone | Prompts for timezone (e.g. `Europe/Paris`) and confirms the system clock |
| 3 | Disk Selection | Lists available disks and prompts for the target disk |
| 4 | Partitioning | Creates a GPT layout: EFI (1G) + Swap (4G) + Root (remaining) |
| 5 | Formatting | Formats partitions: FAT32 (EFI), swap, ext4 (root) |
| 6 | Mounting | Mounts partitions under `/mnt` and activates swap |
| 7 | Base System | Installs `base`, `linux`, `linux-firmware` via `pacstrap` |
| 8 | Fstab | Generates `/etc/fstab` with UUID-based entries |
| 9 | System Clock | Symlinks timezone and syncs the hardware RTC |
| 10 | Localization | Generates locale data and sets `LANG=en_US.UTF-8` |
| 11 | Keyboard Layout | Sets the TTY keymap in `/etc/vconsole.conf` |
| 12 | Hostname | Writes the machine name to `/etc/hostname` |
| 13 | Root Password | Sets the root account password inside the chroot |
| 14 | Bootloader | Installs `systemd-boot` and configures a boot entry with the root UUID |
| 15 | Desktop Environment | Installs XFCE4 + LightDM, enables `lightdm` service |
| 16 | Packages | Upgrades the system and installs additional packages |
| 17 | UX Config | Copies wallpapers and XFCE4 config files into the new system |

---

## Disk Layout

The installer creates the following partition scheme on the selected disk:

```
/dev/sdX1  →  1G    EFI   (FAT32)
/dev/sdX2  →  4G    Swap
/dev/sdX3  →  rest  Root  (ext4)
```

> ⚠️ **All existing data on the selected disk will be permanently erased.**

---

## Default Software

| Category | Packages |
|----------|----------|
| Base | `base`, `linux`, `linux-firmware` |
| Desktop | `xfce4`, `lightdm`, `lightdm-gtk-greeter` |
| Extras | `vim`, `networkmanager` |

To change the extra packages, edit the `PACKAGES` variable at the top of `runner.py`:

```python
PACKAGES = "vim networkmanager"
```

---

## Source Files

The following files must be present in a `sources/` directory alongside the scripts:

```
sources/
├── loader.conf                          # systemd-boot loader config
├── sakanix.conf                         # systemd-boot entry (root UUID appended automatically)
├── img/
│   └── wallpapers/                      # Default wallpapers
└── config/
    └── etc/
        └── xfce4-desktop.xml            # XFCE4 desktop configuration
```

---

## Project Structure

```
.
├── main.py      # Entry point — ordered list of install steps
├── runner.py    # All installation logic
├── ui.py        # Terminal I/O: colors, prompts, logging, layout
└── sources/     # Config files and assets copied into the new system
```

**Architecture:**

- `main.py` — purely orchestration, no logic
- `runner.py` — all shell commands and install logic; shared state (disk, timezone, etc.) is kept in an internal `_state` dict
- `ui.py` — all terminal output and user input; no install logic

---

## After Installation

Once the installer finishes, unmount and reboot:

```bash
umount -R /mnt && reboot
```

Remove the installation media when prompted.

---

## ⚠️ Disclaimer

This installer **will permanently erase** the selected disk. Double-check your disk selection before confirming. The authors take no responsibility for data loss.
