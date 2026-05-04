"""
runner.py — All installation steps.

State (disk, timezone, etc.) is kept in the _state dict and never passed
as arguments — main.py calls each function with no parameters.

Only dependency: ui.py for input/output.
"""

import os
import re
import subprocess

import ui


# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
PACKAGES = "vim networkmanager"


# ─────────────────────────────────────────────
#  INTERNAL STATE
# ─────────────────────────────────────────────
_state = {
    "disk"    : None,
    "timezone": None,
    "keymap"  : None,
    "hostname": None,
}


# ─────────────────────────────────────────────
#  SHELL HELPERS (private)
# ─────────────────────────────────────────────
def _run(command: str, description: str = "", fatal_on_error: bool = True) -> int:
    if description:
        ui.info(description)
    ui.cmd(command)
    code = os.system(command)
    if code != 0:
        msg = f"Command failed (exit {code}): {command}"
        if fatal_on_error:
            ui.fatal(msg)
        else:
            ui.warn(msg)
    return code

def _getoutput(command: str, description: str = "") -> str:
    if description:
        ui.info(description)
    ui.cmd(command)
    return subprocess.getoutput(command)

def _extract_uuid(s: str) -> str | None:
    match = re.search(r'UUID="([^"]+)"', s)
    return match.group(1) if match else None


# ─────────────────────────────────────────────
#  STEPS
# ─────────────────────────────────────────────
def print_summary():
    """Print the final installation summary using collected state."""
    ui.summary({
        "Disk"    : f"/dev/{_state['disk']}",
        "Hostname": _state["hostname"],
        "Timezone": _state["timezone"],
        "Keymap"  : _state["keymap"],
        "Packages": PACKAGES,
    })


def check_network():
    """Ping 8.8.8.8 to confirm internet access before anything else."""
    ui.step("Network Check", "Verify internet connectivity before proceeding")

    ui.info("Pinging 8.8.8.8 (Google DNS)...")
    code = _run("ping -c 1 8.8.8.8 > /dev/null 2>&1", fatal_on_error=False)
    if code != 0:
        ui.fatal("No network connection. Connect to the internet and re-run.")
    ui.ok("Network is reachable")


def configure_timezone():
    """Prompt for timezone, apply it, and ask the user to confirm the clock."""
    ui.step("Timezone", "Set the system clock timezone (e.g. Europe/Paris, America/New_York)")

    ui.info("Full list: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones")

    while True:
        timezone = ui.prompt("Timezone (Region/City): ")
        _run(f"timedatectl set-timezone {timezone}", f"Applying timezone: {timezone}")
        output = _getoutput("timedatectl", "Reading current time")
        print()
        print(output)
        print()
        if ui.confirm("Is the displayed time correct? [Y/n]: "):
            _state["timezone"] = timezone
            ui.ok(f"Timezone confirmed: {timezone}")
            return
        ui.warn("Let's try a different timezone")


def select_disk():
    """Show available disks and prompt the user to pick one."""
    ui.step("Disk Selection",
            "Choose the target disk — ALL data on it will be erased")

    _run("lsblk", fatal_on_error=False)
    print()
    ui.warn("The selected disk will be COMPLETELY WIPED. Double-check before continuing.")
    disk = ui.prompt("Disk ID (e.g. sda, nvme0n1): ")
    _state["disk"] = disk
    ui.warn(f"All partitions on /dev/{disk} will be destroyed — this is irreversible")


def partition_disk():
    """Wipe the partition table and create EFI + Swap + Root partitions."""
    disk = _state["disk"]
    ui.step("Partitioning",
            "Create 3 GPT partitions: EFI (1G) + Swap (4G) + Root (remaining)")

    ui.info("Planned layout:")
    print(f"  {ui.C.DIM}  /dev/{disk}1  →  1G    EFI  (FAT32){ui.C.RESET}")
    print(f"  {ui.C.DIM}  /dev/{disk}2  →  4G    Swap{ui.C.RESET}")
    print(f"  {ui.C.DIM}  /dev/{disk}3  →  rest  Root (ext4){ui.C.RESET}")
    print()

    _run(f"sgdisk -Z /dev/{disk}",               "Wiping existing partition table")
    _run(f"sgdisk -n 1:0:+1G -t 1:ef00 /dev/{disk}", "Creating EFI partition (1G)")
    _run(f"sgdisk -n 2:0:+4G -t 2:8200 /dev/{disk}", "Creating swap partition (4G)")
    _run(f"sgdisk -n 3:0:0   -t 3:8300 /dev/{disk}", "Creating root partition (remaining)")
    ui.ok("Partitions created")


def format_partitions():
    """Format EFI as FAT32, initialise swap, format root as ext4."""
    disk = _state["disk"]
    ui.step("Formatting", "Format each partition with its appropriate filesystem")

    _run(f"mkfs.fat -F32 /dev/{disk}1", "Formatting EFI → FAT32")
    _run(f"mkswap /dev/{disk}2",        "Initialising swap")
    _run(f"mkfs.ext4 /dev/{disk}3",     "Formatting root → ext4")
    ui.ok("All partitions formatted")


def mount_partitions():
    """Mount root → /mnt, EFI → /mnt/boot, and activate swap."""
    disk = _state["disk"]
    ui.step("Mounting", "Mount partitions under /mnt to prepare the installation target")

    _run(f"mount /dev/{disk}3 /mnt",          "Mounting root → /mnt")
    _run(f"mount --mkdir /dev/{disk}1 /mnt/boot", "Mounting EFI → /mnt/boot")
    _run(f"swapon /dev/{disk}2",              "Activating swap")
    ui.ok("All partitions mounted")


def install_base():
    """Install base, linux kernel, and firmware via pacstrap."""
    ui.step("Base System", "Download and install base, linux, linux-firmware via pacstrap")

    ui.info("This may take several minutes depending on connection speed...")
    _run("pacstrap -K /mnt base linux linux-firmware", "Running pacstrap")
    ui.ok("Base system installed")


def generate_fstab():
    """Generate /etc/fstab with UUID-based entries."""
    ui.step("Fstab", "Generate /etc/fstab so partitions mount automatically at boot")

    _run("genfstab -U /mnt >> /mnt/etc/fstab", "Writing UUID entries → /mnt/etc/fstab")
    ui.ok("fstab generated")


def configure_system_clock():
    """Symlink the timezone inside the chroot and sync the hardware clock."""
    timezone = _state["timezone"]
    ui.step("System Clock",
            "Apply timezone inside the new system and sync the hardware RTC")

    _run(f"arch-chroot /mnt ln -sf /usr/share/zoneinfo/{timezone} /etc/localtime", f"Symlinking {timezone} → /etc/localtime")
    _run("arch-chroot /mnt hwclock --systohc", "Syncing hardware clock (RTC)")
    ui.ok("System clock configured")


def configure_locale():
    """Generate locale data and set LANG=en_US.UTF-8."""
    ui.step("Localization", "Compile locale data and set system language to en_US.UTF-8")

    _run("arch-chroot /mnt locale-gen", "Running locale-gen")
    _run('echo "LANG=en_US.UTF-8" > /mnt/etc/locale.conf', "Writing LANG=en_US.UTF-8 → /mnt/etc/locale.conf")
    ui.ok("Locale configured: en_US.UTF-8")


def configure_keymap():
    """Prompt for a console keymap and write it to vconsole.conf."""
    ui.step("Keyboard Layout", "Set the TTY keymap in /etc/vconsole.conf")

    keymap = ui.prompt("Console keymap (e.g. us, fr, de): ")
    _run(f"echo KEYMAP={keymap} > /mnt/etc/vconsole.conf", f"Writing KEYMAP={keymap} → /mnt/etc/vconsole.conf")
    _state["keymap"] = keymap
    ui.ok(f"Keymap set: {keymap}")


def configure_hostname():
    """Prompt for a hostname and write it to /etc/hostname."""
    ui.step("Hostname", "Set the machine name in /etc/hostname")

    hostname = ui.prompt("Hostname for this machine: ")
    _run(f"echo {hostname} > /mnt/etc/hostname", f"Writing '{hostname}' → /mnt/etc/hostname")
    _state["hostname"] = hostname
    ui.ok(f"Hostname set: {hostname}")


def set_root_password():
    """Run passwd inside the chroot, retrying on failure."""
    ui.step("Root Password", "Set the root account password inside the new system")

    ui.info("You will be prompted to enter and confirm the root password")
    while True:
        code = _run("arch-chroot /mnt passwd", "Running passwd (chroot)", fatal_on_error=False)
        if code == 0:
            ui.ok("Root password set")
            break
        ui.warn("Password change failed — please try again")


def install_bootloader():
    """Install systemd-boot, detect root UUID, and write the boot entry."""
    disk = _state["disk"]
    ui.step("Bootloader", "Install systemd-boot and configure a boot entry with the root UUID")

    _run("arch-chroot /mnt bootctl install", "Installing systemd-boot → /mnt/boot/EFI")

    blkid = _getoutput("arch-chroot /mnt blkid | grep ext4", "Detecting root partition UUID")
    uuid  = _extract_uuid(blkid)
    if not uuid:
        ui.fatal("Could not extract root UUID from blkid. " f"Check that /dev/{disk}3 was formatted as ext4.")

    ui.info(f"Root UUID: {uuid}")
    _run("cp sources/loader.conf /mnt/boot/loader/", "Copying loader.conf")
    _run("cp sources/sakanix.conf /mnt/boot/loader/entries/", "Copying sakanix.conf")
    _run(f"echo -e '\\noptions root=UUID={uuid} rw' >> /mnt/boot/loader/entries/sakanix.conf","Appending root UUID to boot entry")
    ui.ok("Bootloader installed and configured")

def install_de():
    """Install XFCE and lightdm"""
    ui.step("DE", 
            "Installing XFCE lightdm")
    _run("arch-chroot /mnt pacman -S --noconfirm xfce4 lightdm lightdm-gtk-greeter", "Installing: xfce4 lightdm")
    _run("arch-chroot /mnt systemctl enable lightdm")
    ui.ok("Installed : xfce4 lightdm")


def install_packages():
    """Upgrade the system and install the packages listed in PACKAGES."""
    ui.step("Packages",
            f"Upgrade installed packages then install: {PACKAGES}")

    _run("arch-chroot /mnt pacman -Syu","Full system upgrade (pacman -Syu)")
    _run(f"arch-chroot /mnt pacman -S --noconfirm {PACKAGES}",f"Installing: {PACKAGES}")
    _run(f"arch-chroot /mnt systemctl enable NetworkManager")
    ui.ok(f"Installed: {PACKAGES}")


def config_ux():
    """Config UX with dots files in /sources/config"""
    ui.step("UX", "Configure user experience")

    _run(f"mkdir /mnt/usr/share/backgrounds/sakanix", "Create backgrounds folder")
    _run(f"cp sources/img/wallpapers/* /mnt/usr/share/backgrounds/sakanix", "Copy defaults wallpapers")
    _run(f"cp sources/config/etc/xfce4-desktop.xml /mnt/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/", "Copy xfce4-destkop.xml in /etc")
    ui.ok("UX configured")
