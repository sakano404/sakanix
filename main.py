"""
main.py — Sakanix installer entry point.

Run as root on an Arch live ISO:
    python main.py

This file contains no logic — it is purely an ordered list of steps.
All install logic lives in runner.py.
All terminal I/O lives in ui.py.
"""

import ui
import runner

TOTAL_STEPS = 21

def main():
    ui.set_total(TOTAL_STEPS)
    ui.banner()

    runner.check_network()
    runner.configure_timezone()
    runner.select_disk()
    runner.partition_disk()
    runner.format_partitions()
    runner.mount_partitions()
    runner.install_base()
    runner.generate_fstab()
    runner.configure_system_clock()
    runner.configure_locale()
    runner.configure_keymap()
    runner.configure_hostname()
    runner.set_root_password()
    runner.install_bootloader()
    runner.install_de()
    runner.install_packages()
    runner.config_ux()

    runner.print_summary()

if __name__ == "__main__":
    main()
