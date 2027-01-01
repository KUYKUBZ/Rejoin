# ZTRNGZ VIP MULTI-TAB REJOINER + AUTO ALIGN + COOKIE LOGIN + ANY PACKAGE SETUP (Termux / Cloud Phone - Root)
# Author: @sourcetutmmo
# (fixed: layout staircase/wrap + colors)

import os
import re
import shlex
import shutil
import subprocess
import sys
import time

DEFAULT_PKG = "com.roblox.com"
DEFAULT_TABS = [
    {"name": "TAB-1", "pkg": DEFAULT_PKG, "place_id": "", "job_id": "", "cookie": ""},
]

COOKIE_FILE = "cookies.txt"
CHECK_INTERVAL_SEC = 8.0
REJOIN_COOLDOWN_SEC = 12.0


class C:
    # 16 mau ANSI co ban -> chay duoc tren moi terminal (Termux, cloud phone, web terminal)
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CYAN = "\033[96m"      # tieu de / prompt
    GREEN = "\033[92m"     # OK / ON
    YELLOW = "\033[93m"    # phim chon / so luong tab
    RED = "\033[91m"       # loi / OFF / thoat
    MAGENTA = "\033[95m"   # vien khung
    BLUE = "\033[94m"      # thong tin phu
    WHITE = "\033[97m"     # chu noi dung
    ORANGE = "\033[33m"    # nhan manh (rejoin / cookie)


def supports_color() -> bool:
    # Khong con phu thuoc isatty(): nhieu terminal cloud phone khong bao la tty
    # nen truoc day bi tat mau. Muon tat mau: export NO_COLOR=1
    if os.environ.get("NO_COLOR"):
        return False
    return os.environ.get("TERM") != "dumb"


USE_COLOR = supports_color()


def paint(text: str, color: str, bold: bool = False) -> str:
    if not USE_COLOR:
        return text
    prefix = (C.BOLD if bold else "") + color
    return f"{prefix}{text}{C.RESET}"


def out(text: str = "") -> None:
    # Luon xuong dong bang \r\n. Terminal khong tu doi \n -> \r\n se bi loi "bac thang"
    # (dong sau bat dau tu cot cuoi cua dong truoc) -> day la nguyen nhan vo form chu.
    sys.stdout.write(text + "\r\n")
    sys.stdout.flush()


def term_cols() -> int:
    cols = shutil.get_terminal_size(fallback=(0, 0)).columns
    if cols <= 0:
        for fd in (0, 2):
            try:
                cols = os.get_terminal_size(fd).columns
                break
            except OSError:
                cols = 0
    if cols <= 0:
        cols = 40  # khong do duoc -> lay muc an toan cho man hinh dien thoai
    return max(30, min(cols, 100))


def menu_width() -> int:
    # tru 1 cot de dong day khong bi tu dong xuong hang
    return max(30, min(term_cols() - 1, 56))


def clip_text(text: str, max_len: int) -> str:
    s = " ".join(str(text).split()).strip()
    if max_len <= 3:
        return s[:max_len]
    if len(s) > max_len:
        return s[: max_len - 3] + "..."
    return s


def log_line(tag: str, color: str, msg: str) -> None:
    ts = time.strftime("%H:%M:%S")
    tag_col = f"{tag:<6.6}"
    prefix = f"[{ts}] [{tag_col}] "
    avail = max(12, menu_width() - len(prefix))
    body = clip_text(msg, avail)
    out(
        paint(f"[{ts}]", C.BLUE)
        + " "
        + paint(f"[{tag_col}]", color, bold=True)
        + " "
        + paint(body, C.WHITE)
    )


def clear_screen() -> None:
    if os.environ.get("TERM") != "dumb":
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


def fix_tty() -> None:
    """Dua terminal ve che do binh thuong (hien phim go, Enter xuong dong)."""
    try:
        import termios

        fd = sys.stdin.fileno()
        a = termios.tcgetattr(fd)
        a[0] |= termios.ICRNL                                              # Enter (\r) -> \n
        a[1] |= termios.OPOST | termios.ONLCR                              # \n -> \r\n khi in
        a[3] |= termios.ECHO | termios.ICANON | termios.ISIG | termios.IEXTEN  # hien phim go
        termios.tcsetattr(fd, termios.TCSANOW, a)
    except Exception:
        pass  # stdin khong phai tty -> bo qua


def read_line_raw() -> str:
    """Doc 1 dong khi stdin KHONG phai tty (khong ai echo ho, Enter co the la \r)."""
    buf = bytearray()
    while True:
        ch = os.read(0, 1)
        if not ch:
            raise EOFError
        if ch in (b"\r", b"\n"):
            break
        if ch == b"\x03":
            raise KeyboardInterrupt
        if ch in (b"\x7f", b"\x08"):
            if buf:
                buf.pop()
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue
        buf += ch
        sys.stdout.write(ch.decode("utf-8", "ignore"))
        sys.stdout.flush()
    sys.stdout.write("\r\n")
    sys.stdout.flush()
    return buf.decode("utf-8", "ignore")


def ask(label: str, color: str = C.CYAN) -> str:
    """Thay cho input: sua terminal truoc khi hoi, in prompt co mau, hien phim go."""
    fix_tty()
    sys.stdout.write(paint(label, color, True))
    sys.stdout.flush()
    if sys.stdin.isatty():
        return input()
    return read_line_raw()


def run_su(cmd: list[str], timeout: int = 15, quiet_err: bool = False) -> tuple[bool, str]:
    joined = shlex.join(cmd)
    try:
        res = subprocess.run(
            ["su", "-c", joined],
            stdin=subprocess.DEVNULL,  # tranh su gianh/doi che do terminal -> mat echo, Enter loi
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = " ".join((res.stdout + " " + res.stderr).split())
        if res.returncode != 0 and not quiet_err:
            log_line("ERR", C.RED, f"{cmd[0]} rc={res.returncode} {out}")
        return res.returncode == 0, out
    except Exception as e:
        if not quiet_err:
            log_line("EXC", C.RED, f"{cmd[0]} err={e}")
        return False, str(e)


def check_root() -> bool:
    ok, out = run_su(["id", "-u"])
    log_line("INFO", C.CYAN, f"root={ok} uid={out}")
    return ok and out.strip() == "0"


def get_screen_size() -> tuple[int, int]:
    w, h = 1080, 2400
    ok, out = run_su(["wm", "size"], quiet_err=True)
    if ok and out:
        m = re.findall(r"(\d+)x(\d+)", out)
        if m:
            w, h = int(m[-1][0]), int(m[-1][1])
    return w, h


def sanitize_cookie(raw: str) -> str:
    c = raw.strip().strip('"').strip("'")
    if ".ROBLOSECURITY=" in c:
        c = c.split(".ROBLOSECURITY=", 1)[1].split(";", 1)[0].strip()
    return c


def mask_cookie(c: str) -> str:
    if not c:
        return "NONE"
    if len(c) <= 14:
        return c[:4] + "***"
    return f"{c[:8]}...{c[-6:]}"


def load_cookies_from_file(path: str = COOKIE_FILE) -> list[str]:
    if not os.path.exists(path):
        return []
    found: list[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if "|" in s:
                _, part = s.split("|", 1)
                c = sanitize_cookie(part)
            else:
                c = sanitize_cookie(s)
            if c:
                found.append(c)
    return found


def save_cookie_to_file(label: str, cookie: str, path: str = COOKIE_FILE) -> None:
    c = sanitize_cookie(cookie)
    if not c:
        return
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{label}|{c}\n")


def is_pkg_installed(pkg: str) -> bool:
    if not pkg:
        return False
    ok, out = run_su(["pm", "path", pkg], quiet_err=True)
    return ok and "package:" in out


def is_pkg_running(pkg: str) -> bool:
    if not pkg:
        return False
    ok_pid, out_pid = run_su(["pidof", pkg], quiet_err=True)
    if ok_pid and out_pid.strip():
        return True
    ok_ps, out_ps = run_su(
        ["sh", "-c", f"ps -A 2>/dev/null | grep -F {shlex.quote(pkg)} | grep -v grep"],
        quiet_err=True,
    )
    return ok_ps and bool(out_ps.strip())


def has_disconnect_popup() -> bool:
    ok, out = run_su(["dumpsys", "window", "windows"], quiet_err=True)
    if not ok or not out:
        return False
    low = out.lower()
    return any(k in low for k in ("disconnect", "reconnect", "error", "277", "279", "268"))


def apply_cookie_to_device(cookie: str, pkg: str) -> bool:
    c = sanitize_cookie(cookie)
    if not c:
        log_line("WARN", C.YELLOW, "empty cookie")
        return False

    run_su(["cmd", "clipboard", "set", "text", c], quiet_err=True)
    ok, _ = run_su(
        ["am", "start", "-a", "android.intent.action.VIEW", "-d", "https://www.roblox.com/login", pkg],
        quiet_err=True,
    )
    if not ok:
        run_su(["monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"], quiet_err=True)
    log_line("COOK", C.GREEN, f"loaded {mask_cookie(c)} -> {pkg}")
    return True


def launch_tab(tab: dict[str, str], force_restart: bool = True) -> bool:
    name = tab["name"]
    pkg = tab["pkg"]
    place_id = (tab.get("place_id") or "").strip()
    job_id = (tab.get("job_id") or "").strip()

    if force_restart:
        run_su(["am", "force-stop", pkg], quiet_err=True)
        time.sleep(0.7)

    if place_id:
        deeplink = f"roblox://placeID={place_id}"
        if job_id:
            deeplink += f"&gameInstanceId={job_id}"
        ok, _ = run_su(["am", "start", "-a", "android.intent.action.VIEW", "-d", deeplink, pkg], quiet_err=True)
        if ok:
            log_line("OK", C.GREEN, f"{name} joined place={place_id}")
            return True

    ok_m, _ = run_su(["monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"], quiet_err=True)
    if ok_m:
        log_line("OK", C.GREEN, f"{name} launched")
        return True

    ok_a, out_a = run_su(
        ["am", "start", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", pkg],
        quiet_err=True,
    )
    log_line("INFO" if ok_a else "ERR", C.GREEN if ok_a else C.RED, f"{name} start={ok_a} {out_a}")
    return ok_a


def compute_grid_boxes(count: int, width: int, height: int) -> list[tuple[int, int, int, int]]:
    if count <= 1:
        return [(0, 0, width, height)]
    if count == 2:
        cols, rows = 1, 2
    elif count <= 4:
        cols, rows = 2, 2
    else:
        cols = 2
        rows = (count + 1) // 2

    cell_w = width // cols
    cell_h = height // rows
    boxes: list[tuple[int, int, int, int]] = []
    for idx in range(count):
        r = idx // cols
        c = idx % cols
        x1 = c * cell_w
        y1 = r * cell_h
        x2 = width if c == cols - 1 else (c + 1) * cell_w
        y2 = height if r == rows - 1 else (r + 1) * cell_h
        boxes.append((x1, y1, x2, y2))
    return boxes


def align_tabs_grid(tabs: list[dict[str, str]]) -> None:
    if not tabs:
        return
    w, h = get_screen_size()
    boxes = compute_grid_boxes(len(tabs), w, h)
    log_line("ALIGN", C.MAGENTA, f"aligning {len(tabs)} tabs on {w}x{h}")

    run_su(["settings", "put", "global", "enable_freeform_support", "1"], quiet_err=True)
    run_su(["settings", "put", "global", "force_resizable_activities", "1"], quiet_err=True)

    for tab, (x1, y1, x2, y2) in zip(tabs, boxes):
        pkg = tab["pkg"]
        name = tab["name"]
        ok_ff, _ = run_su(
            [
                "am", "start",
                "--windowingMode", "5",
                "-a", "android.intent.action.MAIN",
                "-c", "android.intent.category.LAUNCHER",
                pkg,
            ],
            quiet_err=True,
        )
        _, ps_out = run_su(["am", "stack", "list"], quiet_err=True)
        task_match = re.search(rf"taskId=(\d+)[^\n]*{re.escape(pkg)}", ps_out)
        if task_match:
            tid = task_match.group(1)
            run_su(["am", "task", "resize", tid, str(x1), str(y1), str(x2), str(y2)], quiet_err=True)

        log_line("GRID", C.CYAN, f"{name} ({pkg}) -> [{x1},{y1},{x2},{y2}] ff={ok_ff}")
        time.sleep(0.4)


def fit_parts(parts: list[tuple[str, str, bool]], limit: int) -> list[tuple[str, str, bool]]:
    res: list[tuple[str, str, bool]] = []
    left = limit
    for text, color, bold in parts:
        if left <= 0:
            break
        cut = text[:left]
        res.append((cut, color, bold))
        left -= len(cut)
    return res


def frame_row(parts: list[tuple[str, str, bool]], width: int, border: str, center: bool = False) -> str:
    inner = width - 4  # "| " ... " |"
    parts = fit_parts(parts, inner)
    pad = inner - sum(len(t) for t, _, _ in parts)
    left = pad // 2 if center else 0
    right = pad - left
    body = "".join(paint(t, c, b) for t, c, b in parts)
    bar = paint("|", border, True)
    return f"{bar} {' ' * left}{body}{' ' * right} {bar}"


def frame_rule(width: int, border: str, ch: str = "-") -> str:
    return paint("+" + ch * (width - 2) + "+", border, True)


def draw_vip_menu(
    tabs: list[dict[str, str]],
    rejoins: int,
    cycles: int,
    auto_align: bool,
    su_ok: bool,
) -> None:
    menu_items = [
        ("1", "Start Auto-Rejoin Loop"),
        ("2", "Align All Tabs / Grid"),
        ("3", "Login / Set Cookie"),
        ("4", "Add Roblox Tab"),
        ("5", "Force Rejoin All Tabs"),
        ("6", "Toggle Auto-Align"),
        ("7", "Setup Package"),
        ("0", "Exit Tool"),
    ]

    w = menu_width()
    border = C.MAGENTA

    def row(parts: list[tuple[str, str, bool]], center: bool = False) -> None:
        out(frame_row(parts, w, border, center))

    def rule(ch: str = "-") -> None:
        out(frame_rule(w, border, ch))

    rule("=")
    row([("ZTRNGZ VIP CONTROL PANEL", C.CYAN, True)], center=True)
    rule("=")
    row([
        ("SU: ", C.CYAN, True),
        ("ON" if su_ok else "OFF", C.GREEN if su_ok else C.RED, True),
        ("   TABS: ", C.CYAN, True),
        (str(len(tabs)), C.YELLOW, True),
    ])
    row([
        ("ALIGN: ", C.CYAN, True),
        ("ON" if auto_align else "OFF", C.GREEN if auto_align else C.RED, True),
        ("   REJOIN: ", C.CYAN, True),
        (str(rejoins), C.ORANGE, True),
    ])
    rule()

    for key, label in menu_items:
        key_color = C.RED if key == "0" else C.YELLOW
        row([(f"[{key}] ", key_color, True), (label, C.WHITE, False)])

    rule()

    inner = w - 4
    for idx, t in enumerate(tabs[:4], start=1):
        row([
            (f"#{idx} ", C.YELLOW, True),
            (t["name"], C.GREEN, True),
            (f"  {t['pkg']}", C.WHITE, False),
        ])
        place = f"place={t.get('place_id') or '-'}"
        ck = f"ck={mask_cookie(t.get('cookie', ''))}"
        if 3 + len(place) + 2 + len(ck) <= inner:
            row([("   ", C.WHITE, False), (place, C.BLUE, False), ("  ", C.WHITE, False), (ck, C.ORANGE, False)])
        else:
            row([("   ", C.WHITE, False), (place, C.BLUE, False)])
            row([("   ", C.WHITE, False), (ck, C.ORANGE, False)])

    if len(tabs) > 4:
        row([(f"... +{len(tabs) - 4} more tabs (cycle #{cycles})", C.BLUE, False)])

    rule("=")


def menu_setup_package(tabs: list[dict[str, str]]) -> None:
    out(paint("Setup Package Mode:", C.CYAN, bold=True))
    out(paint("  [A] ", C.YELLOW, bold=True) + paint("Set same package for ALL tabs", C.WHITE))
    out(paint("  [1..N] ", C.YELLOW, bold=True) + paint("Set package for one tab", C.WHITE))
    out(paint("  [L] ", C.YELLOW, bold=True) + paint("List roblox/client packages", C.WHITE))
    target = ask("> ", C.YELLOW).strip()

    if target.lower() == "l":
        ok, out = run_su(["pm", "list", "packages"], quiet_err=True)
        if ok and out:
            matched = [
                line.replace("package:", "").strip()
                for line in out.split()
                if any(k in line.lower() for k in ("roblox", "client", "game"))
            ]
            for p in matched[:20]:
                out(paint(f"  - {p}", C.GREEN))
            if not matched:
                log_line("WARN", C.YELLOW, "no matching packages found")
        return

    raw_pkg = ask(f"Package (Enter = {DEFAULT_PKG}): ", C.CYAN).strip()
    pkg = raw_pkg if raw_pkg else DEFAULT_PKG
    installed = is_pkg_installed(pkg)

    if target.lower() == "a":
        for t in tabs:
            t["pkg"] = pkg
        log_line("PKG", C.GREEN if installed else C.YELLOW, f"all tabs -> {pkg} (installed={installed})")
        return

    if target.isdigit() and 1 <= int(target) <= len(tabs):
        tab = tabs[int(target) - 1]
        tab["pkg"] = pkg
        log_line("PKG", C.GREEN if installed else C.YELLOW, f"{tab['name']} -> {pkg} (installed={installed})")
        return

    log_line("WARN", C.YELLOW, "invalid package setup choice")


def menu_set_cookie(tabs: list[dict[str, str]]) -> None:
    out(paint("Select tab index (1..N)", C.CYAN, bold=True))
    out(paint("or [F] load from cookies.txt:", C.CYAN, bold=True))
    sel = ask("> ", C.YELLOW).strip()
    if sel.lower() == "f":
        loaded = load_cookies_from_file(COOKIE_FILE)
        if not loaded:
            log_line("WARN", C.YELLOW, f"no cookies in {COOKIE_FILE}")
            return
        for idx, ck in enumerate(loaded):
            if idx < len(tabs):
                tabs[idx]["cookie"] = ck
                apply_cookie_to_device(ck, tabs[idx]["pkg"])
            else:
                tabs.append({"name": f"TAB-{idx+1}", "pkg": DEFAULT_PKG, "place_id": "", "job_id": "", "cookie": ck})
        log_line("COOK", C.GREEN, f"loaded {len(loaded)} cookies from {COOKIE_FILE}")
        return

    if not sel.isdigit() or not (1 <= int(sel) <= len(tabs)):
        log_line("WARN", C.YELLOW, "invalid tab selection")
        return

    tab = tabs[int(sel) - 1]
    raw_ck = ask(f"Paste .ROBLOSECURITY for {tab['name']}: ", C.CYAN).strip()
    ck = sanitize_cookie(raw_ck)
    if not ck:
        log_line("ERR", C.RED, "cookie empty")
        return

    tab["cookie"] = ck
    save_cookie_to_file(tab["name"], ck, COOKIE_FILE)
    apply_cookie_to_device(ck, tab["pkg"])


def menu_add_tab(tabs: list[dict[str, str]]) -> None:
    raw_pkg = ask(f"Package (Enter = {DEFAULT_PKG}): ", C.CYAN).strip()
    pkg = raw_pkg if raw_pkg else DEFAULT_PKG
    place_id = ask("Place ID (Enter = skip): ", C.CYAN).strip()
    job_id = ask("Job ID (Enter = skip): ", C.CYAN).strip()
    name = f"TAB-{len(tabs) + 1}"
    installed = is_pkg_installed(pkg)
    tabs.append({
        "name": name,
        "pkg": pkg,
        "place_id": place_id if place_id.isdigit() else "",
        "job_id": job_id,
        "cookie": "",
    })
    log_line("TAB", C.GREEN if installed else C.YELLOW, f"added {name} ({pkg}) inst={installed}")


def run_monitor_loop(
    tabs: list[dict[str, str]],
    auto_align: bool,
    rejoins: int,
    cycles: int,
    su_ok: bool,
) -> tuple[int, int]:
    active = [t for t in tabs if is_pkg_installed(t["pkg"])]
    if not active:
        log_line("ERR", C.RED, "no installed package found in tabs")
        time.sleep(1.5)
        return rejoins, cycles

    last_rejoin: dict[str, float] = {t["pkg"]: 0.0 for t in active}
    if auto_align:
        align_tabs_grid(active)

    log_line("LOOP", C.GREEN, "monitoring started (Ctrl+C to return VIP menu)")
    try:
        while True:
            cycles += 1
            dc_flag = has_disconnect_popup()
            did_rejoin = False

            for tab in active:
                pkg = tab["pkg"]
                name = tab["name"]
                running = is_pkg_running(pkg)
                now = time.time()
                cooled = (now - last_rejoin[pkg]) >= REJOIN_COOLDOWN_SEC

                if not running or (dc_flag and cooled):
                    log_line("MON", C.RED if not running else C.YELLOW, f"{name} ({pkg}) run={running} dc={dc_flag}")
                    if launch_tab(tab, force_restart=True):
                        rejoins += 1
                        last_rejoin[pkg] = time.time()
                        did_rejoin = True
                    time.sleep(1.2)
                else:
                    log_line("MON", C.GREEN, f"{name} ({pkg}) alive")

            if auto_align and did_rejoin:
                align_tabs_grid(active)

            time.sleep(CHECK_INTERVAL_SEC)
    except KeyboardInterrupt:
        log_line("MENU", C.CYAN, "returned to VIP menu")
    return rejoins, cycles


def main() -> None:
    fix_tty()
    su_ok = check_root()
    fix_tty()
    if not su_ok:
        log_line("ERR", C.RED, "root (su) required")
        return

    tabs = [dict(t) for t in DEFAULT_TABS]
    auto_align = True
    rejoins = 0
    cycles = 0

    while True:
        clear_screen()
        draw_vip_menu(tabs, rejoins, cycles, auto_align, su_ok)
        choice = ask("VIP > ", C.CYAN).strip()

        if choice == "1":
            rejoins, cycles = run_monitor_loop(tabs, auto_align, rejoins, cycles, su_ok)
        elif choice == "2":
            align_tabs_grid(tabs)
            ask("Press Enter to continue...", C.WHITE)
        elif choice == "3":
            menu_set_cookie(tabs)
            ask("Press Enter to continue...", C.WHITE)
        elif choice == "4":
            menu_add_tab(tabs)
            ask("Press Enter to continue...", C.WHITE)
        elif choice == "5":
            if auto_align:
                align_tabs_grid(tabs)
            for t in tabs:
                if is_pkg_installed(t["pkg"]) and launch_tab(t, force_restart=True):
                    rejoins += 1
            ask("Press Enter to continue...", C.WHITE)
        elif choice == "6":
            auto_align = not auto_align
            log_line("CFG", C.CYAN, f"auto_align={auto_align}")
            time.sleep(0.8)
        elif choice == "7":
            menu_setup_package(tabs)
            ask("Press Enter to continue...", C.WHITE)
        elif choice == "0":
            log_line("BYE", C.YELLOW, "exited VIP tool")
            break
        else:
            log_line("WARN", C.YELLOW, "invalid option")
            time.sleep(0.7)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        fix_tty()
        out()
        log_line("BYE", C.YELLOW, "exited VIP tool")
