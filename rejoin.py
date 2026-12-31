
#!/usr/bin/env python3

import os
import re
import time
import shutil
import subprocess

CONFIG = os.path.expanduser("~/.rejoin_link")

CYAN = "\033[1;36m"
WHITE = "\033[1;37m"
YELLOW = "\033[1;33m"
GREEN = "\033[1;32m"
RED = "\033[1;31m"
RESET = "\033[0m"


def run(command):
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True
        )
    except Exception:
        return None


def get_packages():
    result = run(["pm", "list", "packages"])

    if not result:
        return []

    packages = []

    for line in result.stdout.splitlines():
        package = line.replace("package:", "").strip()

        if re.search(r"roblox|delt", package, re.I):
            packages.append(package)

    return packages


def has_task(package):
    result = run(["pidof", package])

    if result and result.stdout.strip():
        return True

    result = run(["ps", "-A"])

    if result:
        for line in result.stdout.splitlines()[1:]:
            name = line.split()[-1].split(":")[0]

            if name == package:
                return True

    return False


def load_link():
    if os.path.isfile(CONFIG):
        with open(CONFIG, "r") as file:
            return file.read().strip()

    return ""


def save_link(url):
    with open(CONFIG, "w") as file:
        file.write(url)


def open_app(package, url=""):
    print(f"{CYAN}[OPEN] {package}{RESET}")

    if url:
        run([
            "am", "start",
            "-a", "android.intent.action.VIEW",
            "-d", url,
            "-p", package
        ])
    else:
        run(["monkey", "-p", package, "1"])


def open_roblox():
    packages = get_packages()

    if not packages:
        print(f"{RED}No Roblox apps found.{RESET}")
        input("Press Enter...")
        return

    url = load_link()

    for package in packages:
        open_app(package, url)
        time.sleep(20)

    last_open = {}

    print(f"\n{GREEN}[MONITOR] Started{RESET}")

    while True:
        for package in packages:

            if not has_task(package):
                print(f"{YELLOW}[CHECK] {package} not detected{RESET}")

                time.sleep(8)

                if not has_task(package):
                    now = time.time()
                    last = last_open.get(package, 0)

                    if now - last >= 30:
                        print(f"{RED}[REOPEN] {package}{RESET}")

                        open_app(package, url)
                        last_open[package] = now

                else:
                    print(f"{GREEN}[OK] {package} is running{RESET}")

        time.sleep(5)


def set_game_link():
    game = input("Enter Game ID or Link: ").strip()

    if game.isdigit():
        url = f"roblox://experiences/start?placeId={game}"

    elif game.startswith(("http://", "https://")):
        url = game

    else:
        print(f"{RED}Invalid Game ID or Link.{RESET}")
        input("Press Enter...")
        return

    save_link(url)

    print(f"{GREEN}Link saved successfully!{RESET}")
    input("Press Enter to return to menu...")


def border(width):
    print(f"{CYAN}+{'-' * (width - 2)}+{RESET}")


def line(text, width):
    text = text[:width - 2]
    print(f"{CYAN}|{RESET}{text:<{width - 2}}{CYAN}|{RESET}")


def menu():
    while True:
        os.system("clear")

        width = shutil.get_terminal_size((30, 20)).columns
        width = max(10, min(width, 50))

        border(width)
        line("", width)
        line("       A r a i w a", width)
        line("", width)
        border(width)

        line("", width)
        line(" [1] Open Roblox", width)
        line(" [2] Set Game Link", width)
        line(" [3] Exit", width)
        line("", width)

        border(width)

        choice = input(f"\n{YELLOW}Select: {WHITE}")

        if choice == "1":
            try:
                open_roblox()
            except KeyboardInterrupt:
                print(f"\n{YELLOW}Monitor stopped.{RESET}")
                input("Press Enter...")

        elif choice == "2":
            set_game_link()

        elif choice == "3":
            print("Goodbye!")
            break

        else:
            print(f"{RED}Invalid option.{RESET}")
            time.sleep(1)


if __name__ == "__main__":
    menu()
