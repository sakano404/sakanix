import os
import sys
import tty
import termios
import re
import subprocess

BASED_PACKAGES = "vim"

def raw_input(prompt=""):
    sys.stdout.write(prompt)
    sys.stdout.flush()

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)

    try:
        tty.setraw(fd)
        buf = []

        while True:
            ch = sys.stdin.read(1)

            # Enter key (\r or \n depending on terminal)
            if ch in ("\r", "\n"):
                sys.stdout.write("\n")
                break

            # Backspace
            if ch in ("\x7f", "\b"):
                if buf:
                    buf.pop()
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                continue

            buf.append(ch)
            sys.stdout.write(ch)
            sys.stdout.flush()

        return "".join(buf)

    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def extract_timezone(s):
    if not isinstance(s, str):
        s = str(s)

    match = re.search(r"\b([A-Za-z]+/[A-Za-z_+-]+|Etc/[A-Za-z0-9+-]+|[A-Z]{2,})\b", s)
    return match.group(1) if match else None

def extract_uuid(s: str) -> str | None:
    match = re.search(r'UUID="([^"]+)"', s)
    return match.group(1) if match else None

print("Welcome to Sakanix setup")

if os.system("ping -c 1 8.8.8.8") != 0:
    print("No network connexion")
    quit()

while True : 
    timezone = raw_input("Select timezone : ")
    os.system(f"timedatectl set-timezone {timezone}")
    print(os.system("timedatectl"))
    if raw_input("Is time correct ? (Y/n): ") == "Y":
        break

        
os.system("lsblk")

disk = raw_input("Select disk (disk id only)): ")

print("Creating partitions")
os.system(f"sgdisk -Z /dev/{disk}")
os.system(f"sgdisk -n 1:0:+1G -t 1:ef00 /dev/{disk}")
os.system(f"sgdisk -n 2:0:+4G -t 2:8200 /dev/{disk}")
os.system(f"sgdisk -n 3:0:0   -t 3:8300 /dev/{disk}")

print("Formating partitions")
os.system(f"mkfs.fat -F32 /dev/{disk}1")
os.system(f"mkswap /dev/{disk}2")
os.system(f"mkfs.ext4 /dev/{disk}3")

print("Mouting partitions")
os.system(f"mount /dev/{disk}3 /mnt")
os.system(f"mount --mkdir /dev/{disk}1 /mnt/boot")
os.system(f"swapon /dev/{disk}2")

print("Installing base system")
os.system("pacstrap -K /mnt base linux linux-firmware")

print("Configuring fstab")
os.system("genfstab -U /mnt >> /mnt/etc/fstab")

print("Configuring timezone")
os.system(f"arch-chroot /mnt ln -sf /usr/share/zoneinfo/{timezone} /etc/localtime")
os.system(f"arch-chroot /mnt hwclock --systohc")

print("Setting up localization")
os.system(f"arch-chroot /mnt locale-gen")
os.system('echo "LANG=en_US.UTF-8" > /mnt/etc/locale.conf')

print("Setting up console keyboard layout")
os.system(f"echo KEYMAP={raw_input("Enter keymap : ")} > /mnt/etc/vconsole.conf")

print("Setting up hostname")
os.system(f"echo {raw_input("Enter hostname : ")} > /mnt/etc/hostname")

print("Enter password for root")
while True :
    code = os.system("arch-chroot /mnt passwd")
    if code == 0:
        break

print("Installing bootloader")
os.system("arch-chroot /mnt bootctl install")
output = subprocess.getoutput("arch-chroot /mnt blkid | grep ext4")
uuid = extract_uuid(output)
# os.system(f"cp sources/loader.conf /mnt/boot/loader/")
# os.system(f"cp sources/sakanix.conf /mnt/boot/loader/entries/ ")
os.system(f"echo 'options root=UUID={uuid} rw' >> /mnt/boot/loader/entries/sakanix.conf")


print("Updating packages")
os.system("arch-chroot /mnt pacman -Syu")

print("Installing based package")
os.system(f"arch-chroot /mnt pacman -S --noconfirm {BASED_PACKAGES}")

