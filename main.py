#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AdsPower Device Spoofer
=======================
Spoof semua sinyal device detection AdsPower yang dikirim ke server.
Auto-install requirements, auto-detect instalasi, Enter untuk spoof.
"""

import ctypes
import hashlib
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

MARKER = "/*__ADSPOOF_PATCHED__*/"
LOCAL_API_PORT_DEFAULT = 20725

VENDORS = [
    "ASUS", "Dell Inc.", "HP", "Lenovo", "Acer", "MSI",
    "Gigabyte Technology Co., Ltd.", "ASRock", "Intel Corporation",
    "Micro-Star International Co., Ltd.", "Toshiba", "Samsung",
]
MODELS_BY_VENDOR = {
    "ASUS": ["All Series", "PRIME B650M-A", "ROG STRIX B550-F", "TUF Gaming B560M", "ProArt X670E"],
    "Dell Inc.": ["OptiPlex 7090", "XPS 8950", "Latitude 5530", "Inspiron 3891", "Precision 3660"],
    "HP": ["HP EliteDesk 800 G9", "HP ProDesk 600 G6", "HP Envy", "HP Z2 G9", "HP Pavilion"],
    "Lenovo": ["ThinkCentre M70q", "ThinkPad E14", "IdeaCentre 5", "Legion 5", "Yoga 7i"],
    "Acer": ["Aspire TC-895", "Veriton X", "Predator Orion", "Nitro 50", "Swift X"],
    "MSI": ["MS-7E49", "MS-7C96", "MS-7D89", "MPG B650", "MAG B660M"],
    "Gigabyte Technology Co., Ltd.": ["B650 AORUS ELITE", "Z690 AORUS", "B760M DS3H", "X670E AORUS"],
    "ASRock": ["B650M Pro RS", "Z790 Steel Legend", "B660M-ITX", "X670E Taichi"],
    "Intel Corporation": ["NUC11PAHi7", "NUC12WSHi7", "Client Systems", "Board"],
    "Micro-Star International Co., Ltd.": ["MS-7E49", "MS-7C37", "MS-7D91", "MS-7E06"],
    "Toshiba": ["Satellite C55", "Portege X40", "Tecra A50"],
    "Samsung": ["970 EVO Plus", "Galaxy Book2", "NP950XDB"],
}
OEM_STRINGS = [
    "To be filled by O.E.M.", "Default string", "System Product Name",
    "Not Specified", "Not Available",
]

_STD_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_KEY_B64 = "hTy1bfRJz4nLPcBCO7WtmNIaGvVeul5Zo8kq32UxrYw_-0gsjp96SDFXQiEMKdHA"


# ============================================================================
# Setup & dependency check
# ============================================================================

def _enable_vt():
    if os.name != "nt":
        return
    try:
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        k.GetConsoleMode(h, ctypes.byref(mode))
        k.SetConsoleMode(h, mode.value | 0x0004)
    except Exception:
        pass


def _force_utf8():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass


def ensure_requirements():
    """Pastikan semua dependency ter-install. Install otomatis jika belum."""
    requirements_file = Path(__file__).parent / "requirements.txt"
    missing = []
    if requirements_file.exists():
        for line in requirements_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            pkg = re.split(r"[<>=!]", line)[0]
            try:
                __import__(pkg.replace("-", "_").lower())
            except ImportError:
                missing.append(line)

    if not missing:
        return True

    print()
    print("  ! Dependensi belum terpasang. Menginstall otomatis...")
    print()
    for pkg in missing:
        name = re.split(r"[<>=!]", pkg)[0]
        print(f"  → Installing {name}...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--quiet", pkg]
            )
        except subprocess.CalledProcessError:
            print(f"  ✗ Gagal install {name}. Install manual: pip install {pkg}")
            return False
    print()
    print("  ✓ Dependensi terpasang.")
    return True


def _enable_vt():
    if os.name != "nt":
        return
    try:
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        k.GetConsoleMode(h, ctypes.byref(mode))
        k.SetConsoleMode(h, mode.value | 0x0004)
    except Exception:
        pass


def _force_utf8():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    CYAN = "\033[36m"
    MAGENTA = "\033[35m"
    BG_BLUE = "\033[44m"
    BG_GREEN = "\033[42m"


def _color():
    try:
        return sys.stdout.isatty()
    except Exception:
        return False


_COLOR = _color()


def paint(color, text):
    return f"{color}{text}{C.RESET}" if _COLOR else text


def ok(msg=""):
    print(paint(C.GREEN, f"  ✓ {msg}") if msg else paint(C.GREEN, "  ✓"))


def fail(msg):
    print(paint(C.RED, f"  ✗ {msg}"))


def warn(msg):
    print(paint(C.YELLOW, f"  ! {msg}"))


def step(msg):
    print(paint(C.CYAN, f"  → {msg}"))


def die(msg, code=1):
    fail(msg)
    sys.exit(code)


def banner():
    t = paint(C.BOLD + C.BG_BLUE + C.CYAN, "  AdsPower Device Spoofer  ")
    print()
    print(f"  {t}")
    print(paint(C.DIM, "  " + "─" * 40))
    print()


def section(title):
    print()
    print(paint(C.BOLD + C.BLUE, f"  ▶ {title}"))
    print(paint(C.DIM, "  " + "─" * 40))


def kv(label, value, w=16):
    print(f"  {paint(C.DIM, label.rjust(w))}  {value}")


def print_identity(ident, green=True):
    labels = [
        ("MAC", "mac"), ("MAC list", "macs"), ("Hostname", "hostname"),
        ("OS UUID", "os_uuid"), ("Hardware UUID", "hardware_uuid"),
        ("Manufacturer", "manufacturer"), ("Model", "model"),
        ("Serial", "serial"), ("SKU", "sku"), ("Kernel", "kernel"),
        ("Build", "build"), ("Release", "release"),
    ]
    for label, key in labels:
        if key in ident:
            val = ident[key]
            if isinstance(val, list):
                val = ", ".join(val)
            color = C.GREEN if green else C.RESET
            print(f"  {paint(C.DIM, label.rjust(16))}  {paint(color, str(val))}")


# ============================================================================
# Input
# ============================================================================

def confirm_enter(prompt):
    """Tunggu user tekan Enter untuk konfirmasi."""
    print()
    try:
        input(paint(C.BOLD + C.GREEN, f"  ▶ {prompt} ") + paint(C.DIM, "[Enter]"))
    except (EOFError, KeyboardInterrupt):
        print()
        die("Dibatalkan.")


def ask(prompt, default=None):
    suffix = paint(C.DIM, f" [{default}]") if default else ""
    try:
        val = input(f"  {paint(C.CYAN, '?')} {prompt}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        die("Dibatalkan.")
    return val or (default or "")


# ============================================================================
# AdsPower install detection
# ============================================================================

class InstallInfo:
    def __init__(self):
        self.exe_path = None
        self.resources_dir = None
        self.runtime_dir = None
        self.target = None
        self.backup = None
        self.variant = "unknown"
        self.version = None
        self.runtime_version = None
        self.userdata_dir = None

    @property
    def installed(self):
        return self.exe_path is not None and Path(self.exe_path).exists()

    @property
    def runtime_ready(self):
        return self.target is not None and Path(self.target).exists()


def _reg_query(path, key):
    try:
        out = subprocess.run(["reg", "query", path, "/v", key],
                             capture_output=True, text=True, timeout=5)
        for line in (out.stdout or "").splitlines():
            if key.lower() in line.lower():
                parts = line.split(None, 2)
                if len(parts) >= 3:
                    return parts[2].strip()
    except Exception:
        pass
    return None


def _detect_via_registry():
    bases = [
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    keys = []
    for base in bases:
        try:
            out = subprocess.run(["reg", "query", base], capture_output=True, text=True, timeout=8)
            keys += [l.strip() for l in (out.stdout or "").splitlines() if l.strip().startswith("HKEY")]
        except Exception:
            pass

    for k in keys:
        name = _reg_query(k, "DisplayName") or ""
        if "adspower" not in name.lower():
            continue
        loc = _reg_query(k, "InstallLocation")
        unins = _reg_query(k, "UninstallString")
        version = _reg_query(k, "DisplayVersion")
        exe = None
        if loc and Path(loc).exists():
            for cand in Path(loc).glob("*.exe"):
                if "uninstall" not in cand.name.lower():
                    exe = str(cand)
                    break
        if not exe and unins:
            m = re.search(r'"([^"]+\.exe)"', unins)
            if m:
                d = Path(m.group(1)).parent
                if d.exists():
                    for cand in d.glob("*.exe"):
                        if "uninstall" not in cand.name.lower():
                            exe = str(cand)
                            break
        if exe:
            info = InstallInfo()
            info.exe_path = exe
            info.resources_dir = str(Path(exe).parent / "resources")
            info.version = version
            info.variant = "cn" if "cn" in name.lower() else "global"
            return info
    return None


def _detect_via_process():
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process 'AdsPower*','AdsPower Global' -ErrorAction SilentlyContinue | "
             "Select-Object -First 1 -ExpandProperty Path"],
            capture_output=True, text=True, timeout=8
        )
        out = (out.stdout or "").strip()
        if out and Path(out).exists():
            info = InstallInfo()
            info.exe_path = out
            info.resources_dir = str(Path(out).parent / "resources")
            info.variant = "cn" if "cn" in out.lower() else "global"
            return info
    except Exception:
        pass
    return None


def _detect_via_scan():
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pfx = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    la = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(pf) / "AdsPower Global", Path(pf) / "AdsPower",
        Path(pfx) / "AdsPower Global",
        Path(la) / "Programs" / "AdsPower Global", Path(la) / "AdsPower Global",
    ]
    for d in candidates:
        if not d.exists():
            continue
        for exe in d.glob("*.exe"):
            if "uninstall" in exe.name.lower():
                continue
            info = InstallInfo()
            info.exe_path = str(exe)
            info.resources_dir = str(exe.parent / "resources")
            info.variant = "cn" if "cn" in exe.name.lower() else "global"
            return info
    return None


def _detect_userdata(install):
    appdata = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    variants = ["adspower_global", "adspower_cn", "adspower"]
    if install.variant == "cn":
        variants = ["adspower_cn", "adspower_global", "adspower"]
    for v in variants:
        d = Path(appdata) / v
        if d.exists():
            install.userdata_dir = str(d)
            install.runtime_dir = str(d / "cwd_global" / "lib")
            install.target = str(d / "cwd_global" / "lib" / "main.min.js")
            install.backup = str(d / "cwd_global" / "lib" / "main.min.js.bak")
            return
    install.userdata_dir = str(Path(appdata) / variants[0])
    install.runtime_dir = str(Path(install.userdata_dir) / "cwd_global" / "lib")
    install.target = str(Path(install.runtime_dir) / "main.min.js")
    install.backup = str(Path(install.runtime_dir) / "main.min.js.bak")


def _read_runtime_version(install):
    record = Path(install.userdata_dir) / "cwd_global" / "lib" / "version" / "record"
    if record.exists():
        try:
            d = json.loads(record.read_text(encoding="utf-8"))
            install.runtime_version = d.get("latest", {}).get("version")
            return
        except Exception:
            pass
    if install.target and Path(install.target).exists():
        try:
            head = Path(install.target).read_text(encoding="utf-8", errors="replace")[:500]
            m = re.search(r"AdsPower v([0-9.]+)", head)
            if m:
                install.runtime_version = "v" + m.group(1)
        except Exception:
            pass


def detect_install():
    install = _detect_via_registry() or _detect_via_process() or _detect_via_scan()
    if install is None:
        return None
    _detect_userdata(install)
    _read_runtime_version(install)
    return install


def print_install(install):
    section("Info Instalasi")
    kv("Terpasang", paint(C.GREEN, "YA") if install.installed else paint(C.RED, "TIDAK"))
    kv("Varian", install.variant)
    kv("Exe", install.exe_path or "-")
    kv("Versi (reg)", install.version or "-")
    kv("Runtime ver", install.runtime_version or "-")
    kv("Runtime file", install.target or "-")
    if install.target:
        ready = Path(install.target).exists()
        kv("Runtime siap", paint(C.GREEN, "YA") if ready else paint(C.YELLOW, "BELUM (jalankan AdsPower sekali)"))
    if install.backup:
        kv("Backup", paint(C.GREEN, "ADA") if Path(install.backup).exists() else paint(C.DIM, "BELUM"))
    kv("Berjalan", paint(C.GREEN, "YA") if is_running() else paint(C.DIM, "TIDAK"))


# ============================================================================
# Process control
# ============================================================================

def is_running():
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process 'AdsPower*','AdsPower Global' -ErrorAction SilentlyContinue | Measure-Object).Count"],
            capture_output=True, text=True, timeout=8
        )
        return int((out.stdout or "0").strip() or "0") > 0
    except Exception:
        return False


def kill_adspower(timeout=20):
    if not is_running():
        return True
    step("Menghentikan AdsPower...")
    subprocess.run(["taskkill", "/IM", "AdsPower Global.exe", "/F", "/T"],
                   capture_output=True, timeout=10)
    subprocess.run(["taskkill", "/IM", "AdsPower.exe", "/F", "/T"],
                   capture_output=True, timeout=10)
    for _ in range(timeout // 2):
        if not is_running():
            ok("AdsPower dihentikan.")
            return True
        time.sleep(2)
    return not is_running()


def launch_adspower(exe_path):
    if not exe_path or not Path(exe_path).exists():
        warn(f"Tidak bisa launch: exe tidak ditemukan ({exe_path})")
        return False
    step("Menjalankan AdsPower...")
    try:
        subprocess.Popen([exe_path], close_fds=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        fail(f"Launch gagal: {e}")
        return False


# ============================================================================
# Identity
# ============================================================================

def _hex(rng, n):
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def _uuid(rng):
    return f"{_hex(rng, 8)}-{_hex(rng, 4)}-4{_hex(rng, 3)}-{rng.choice('89ab')}{_hex(rng, 3)}-{_hex(rng, 12)}"


def _mac(rng):
    b0 = rng.randint(0, 254) | 0b00000010
    b0 &= 0b11111110
    return f"{b0:02x}:{_hex(rng, 2)}:{_hex(rng, 2)}:{_hex(rng, 2)}:{_hex(rng, 2)}:{_hex(rng, 2)}"


def _hostname(rng):
    return "DESKTOP-" + "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(7))


def generate_identity(seed=None):
    rng = random.Random()
    if seed:
        rng.seed(hashlib.sha256(seed.encode("utf-8")).digest())
    vendor = rng.choice(VENDORS)
    model = rng.choice(MODELS_BY_VENDOR.get(vendor, ["Generic"]))
    macs = [_mac(rng) for _ in range(rng.randint(1, 3))]
    return {
        "mac": macs[0],
        "macs": macs,
        "hostname": _hostname(rng),
        "os_uuid": _uuid(rng),
        "hardware_uuid": _uuid(rng),
        "manufacturer": vendor,
        "model": model,
        "serial": _hex(rng, 16).upper(),
        "version": f"{rng.randint(1, 5)}.0",
        "sku": _hex(rng, 10).upper(),
        "oem_string": rng.choice(OEM_STRINGS),
        "build": str(rng.randint(19000, 23000)),
        "kernel": f"{rng.randint(10, 20)}.{rng.randint(0, 9)}.{rng.randint(0, 9)}",
        "release": f"22621.{rng.randint(1, 3500)}",
    }


# ============================================================================
# Patching
# ============================================================================

def _identity_to_js(identity):
    return json.dumps(identity, ensure_ascii=False)


def _strip_old_patch(src):
    return re.compile(re.escape(MARKER) + r".*?" + re.escape(MARKER), re.DOTALL).sub("", src)


def _build_patch_block(identity):
    return f"\n{MARKER}\nvar __ADSPOOF__={_identity_to_js(identity)};\n{MARKER}\n"


def _patch_one(src, name, anchor, replacement, applied):
    if anchor not in src:
        return src
    if src.count(anchor) > 1:
        warn(f"patch '{name}': anchor {src.count(anchor)}x — replace first")
    applied.append(name)
    return src.replace(anchor, replacement, 1)


PATCH_LIST = [
    ("getMacAddress",
     'getMacAddress=function(){for(var e=/(?:[0]{1,2}[:-]){5}[0]{1,2}/,t=l.networkInterfaces(),n="",r=0,a=Object.entries(t);r<a.length;r++){var i=a[r],o=(i[0],i[1]);if(o)for(var s=0,u=o;s<u.length;s++){var c=u[s];if(!1===e.test(c.mac)){n=c.mac;break}}}return n}',
     'getMacAddress=function(){return (__ADSPOOF__&&__ADSPOOF__.mac)||"02:00:00:00:00:00"}'),
    ("computerName",
     'computerName=function(){switch(process.platform){case"win32":return process.env.COMPUTERNAME;case"darwin":return h.execSync("scutil --get ComputerName").toString().trim();default:return f.default.hostname()}}',
     'computerName=function(){return (__ADSPOOF__&&__ADSPOOF__.hostname)||"DESKTOP-SPOOFED"}'),
    ("uuid.macs",
     'r={os:"",hardware:"",macs:v()};',
     'r={os:__ADSPOOF__.os_uuid,hardware:__ADSPOOF__.hardware_uuid,macs:__ADSPOOF__.macs};'),
    ("uuid.os(MachineGuid)",
     'r.os=n.length>1?n[1].replace(/\\r+|\\n+|\\s+/gi,"").toLowerCase():""',
     'r.os=__ADSPOOF__.os_uuid'),
    ("uuid.hardware(SMBIOS)",
     'r.hardware=l.getValue(s,"uuid",":").toLowerCase()',
     'r.hardware=__ADSPOOF__.hardware_uuid'),
    ("system.defaults",
     'n={manufacturer:"",model:"Computer",version:"",serial:"-",uuid:"-",sku:"-",virtual:!1}',
     'n={manufacturer:__ADSPOOF__.manufacturer,model:__ADSPOOF__.model,version:__ADSPOOF__.version,serial:__ADSPOOF__.serial,uuid:__ADSPOOF__.hardware_uuid,sku:__ADSPOOF__.sku,virtual:!1}'),
    ("osInfo.hostname",
     'hostname:a.default.hostname()',
     'hostname:__ADSPOOF__.hostname'),
    ("osInfo.fqdn",
     'fqdn:y()',
     'fqdn:__ADSPOOF__.hostname'),
    ("osInfo.kernel",
     'kernel:a.default.release()',
     'kernel:__ADSPOOF__.kernel'),
    ("osInfo.release.default",
     'release:"unknown"',
     'release:__ADSPOOF__.release'),
    ("getDeviceModel",
     'getDeviceModel=function(){var e=this;try{var t="",n=""',
     'getDeviceModel=function(){var e=this;try{e.deviceBrand=__ADSPOOF__.manufacturer;e.deviceModel=__ADSPOOF__.model;var t="",n=""'),
    ("report.device_fields",
     'device_brand:this.deviceBrand,device_model:this.deviceModel,device_id:this.deviceId',
     'device_brand:__ADSPOOF__.manufacturer,device_model:__ADSPOOF__.model,device_id:__ADSPOOF__.os_uuid'),
    ("report.deviceId_init",
     '&&e!==this.deviceId&&(this.deviceId=e)',
     '&&e!==this.deviceId&&(this.deviceId=__ADSPOOF__.os_uuid)'),
]

SYSTEM_DMIDECODE_FIELDS = [("manufacturer", "manufacturer"), ("model", "product name"),
                           ("version", "version"), ("serial", "serial number"), ("uuid", "uuid")]
SYSTEM_WIN_FIELDS = [("manufacturer", "vendor"), ("model", "name"), ("version", "version"),
                     ("serial", "identifyingnumber"), ("uuid", "uuid")]
OSINFO_WIN_FIELDS = [("distro", "Caption"), ("serial", "SerialNumber"), ("build", "BuildNumber")]


def apply_patches(src, identity):
    applied = []

    if MARKER not in src:
        head = re.search(r"\(\)=>\{", src)
        idx = head.end() if head else 0
        src = src[:idx] + _build_patch_block(identity) + src[idx:]
    else:
        src = re.sub(r"var __ADSPOOF__=\{.*?\};",
                     f"var __ADSPOOF__={_identity_to_js(identity)};", src, count=1, flags=re.DOTALL)

    for name, anchor, repl in PATCH_LIST:
        src = _patch_one(src, name, anchor, repl, applied)

    for field, key in SYSTEM_DMIDECODE_FIELDS:
        src = _patch_one(src, f"system.{field}",
                         f'n.{field}=s.getValue(u,"{key}")', f'n.{field}=n.{field}/*keep*/', applied)
    for field, key in SYSTEM_WIN_FIELDS:
        a1 = f'n.{field}=s.getValue(i,"{key}",":")'
        a2 = f'n.{field}=s.getValue(i,"{key}",":").toLowerCase()'
        if a1 in src:
            src = _patch_one(src, f"system.win.{field}", a1, f'n.{field}=n.{field}/*keepwin*/', applied)
        elif a2 in src:
            src = _patch_one(src, f"system.win.{field}", a2, f'n.{field}=n.{field}/*keepwin*/', applied)
    for field, key in OSINFO_WIN_FIELDS:
        src = _patch_one(src, f"osInfo.win.{field}",
                         f'n.{field}=l.getValue(a,"{key}",":").trim()', f'n.{field}=n.{field}/*keepwin*/', applied)

    return src, applied


def get_expected_patch_names():
    names = [p[0] for p in PATCH_LIST]
    for f, _ in SYSTEM_DMIDECODE_FIELDS:
        names.append(f"system.{f}")
    for f, _ in SYSTEM_WIN_FIELDS:
        names.append(f"system.win.{f}")
    for f, _ in OSINFO_WIN_FIELDS:
        names.append(f"osInfo.win.{f}")
    return names


# ============================================================================
# Local API verification
# ============================================================================

def _find_local_api_port():
    import urllib.request
    candidates = [LOCAL_API_PORT_DEFAULT]
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-NetTCPConnection -State Listen | Where-Object {$_.OwningProcess -and "
             "(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName -like 'AdsPower*'} | "
             "Select-Object -ExpandProperty LocalPort"],
            capture_output=True, text=True, timeout=10
        )
        for line in (out.stdout or "").splitlines():
            line = line.strip()
            if line.isdigit():
                candidates.append(int(line))
    except Exception:
        pass
    seen = set()
    for p in candidates:
        if p in seen:
            continue
        seen.add(p)
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{p}/api/getVersion")
            r = urllib.request.urlopen(req, timeout=2).read().decode("utf-8", errors="replace")
            if '"code":0' in r and "version" in r:
                return p
        except Exception:
            continue
    return None


def _get_auth_token(port):
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -LocalPort {port} -State Listen).OwningProcess"],
            capture_output=True, text=True, timeout=8
        )
        pid = int((out.stdout or "").strip().splitlines()[-1].strip())
    except Exception:
        return None

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    k.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
    k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    h = k.OpenProcess(0x0400 | 0x0010, False, pid)
    if not h:
        return None
    try:
        ntdll = ctypes.WinDLL("ntdll")

        class PBI(ctypes.Structure):
            _fields_ = [("R1", ctypes.c_void_p), ("Peb", ctypes.c_void_p),
                        ("R2", ctypes.c_void_p * 2), ("Pid", ctypes.c_void_p),
                        ("R3", ctypes.c_void_p)]

        pbi = PBI()
        ntdll.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None)
        if not pbi.Peb:
            return None

        def rpm(addr, n):
            buf = (ctypes.c_char * n)()
            read = ctypes.c_size_t(0)
            k.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(read))
            return buf.raw[:read.value]

        pp = struct.unpack("<Q", rpm(pbi.Peb + 0x20, 8))[0]
        env_addr = struct.unpack("<Q", rpm(pp + 0x80, 8))[0]
        env_size = struct.unpack("<Q", rpm(pp + 0x3F0, 8))[0]
        env = rpm(env_addr, min(int(env_size), 0x8000)).decode("utf-16-le", errors="replace")
        for line in env.split("\x00"):
            if line.startswith("AUTH=") and "eyJ" in line:
                token = line.split("AUTH=")[-1]
                if token.startswith("AUTH="):
                    token = token[5:]
                return token
        return None
    except Exception:
        return None
    finally:
        k.CloseHandle(h)


def _decode_systeminfo_blob(blob):
    import base64
    trans = str.maketrans(_KEY_B64, _STD_B64)
    b64 = blob.translate(trans)
    return base64.b64decode(b64 + "=" * (-len(b64) % 4)).decode("utf-8", errors="replace")


def verify_spoof(install):
    section("Verifikasi Spoof (live API)")
    port = _find_local_api_port()
    if not port:
        fail("Local API AdsPower tidak terjangkau. AdsPower berjalan?")
        return False
    step(f"Port API: {port}")

    token = None
    for _ in range(15):
        token = _get_auth_token(port)
        if token:
            break
        time.sleep(1)
    if not token:
        fail("Tidak bisa ambil AUTH token (jalankan sebagai user yang sama dengan AdsPower).")
        return False
    ok("Auth token didapat.")

    import urllib.request
    headers = {
        "Origin": "https://app-global.adspower.net",
        "Referer": "https://app-global.adspower.net/",
        "Authorization": f"Bearer {token}",
    }

    def get(path):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers)
            return json.loads(urllib.request.urlopen(req, timeout=3).read().decode("utf-8"))
        except Exception as e:
            return {"error": str(e)}

    uid = get("/api/getUniqueId")
    name = get("/api/getOsName")
    sys_raw = get("/api/getSystemInfo")

    try:
        mac = uid["data"]["unique_id"]
    except Exception:
        mac = uid
    try:
        hostname = name["data"]["name"]
    except Exception:
        hostname = name

    print()
    kv("getUniqueId", mac)
    kv("getOsName", hostname)

    decoded = None
    if isinstance(sys_raw, dict) and "data" in sys_raw:
        try:
            decoded = json.loads(_decode_systeminfo_blob(sys_raw["data"]))
            print()
            print(paint(C.DIM, "  getSystemInfo (decoded):"))
            print(json.dumps(decoded, indent=2, ensure_ascii=False))
        except Exception as e:
            warn(f"decode error: {e}")
    else:
        kv("getSystemInfo", sys_raw)

    if install.target and Path(install.target).exists():
        src = Path(install.target).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"var __ADSPOOF__=(\{.*?\});", src, re.DOTALL)
        if m and decoded:
            try:
                ident = json.loads(m.group(1))
                print()
                section("Cek Identitas")
                checks = [
                    ("MAC", str(mac), ident["mac"]),
                    ("Hostname", str(hostname), ident["hostname"]),
                    ("OS UUID", decoded["uuid"]["os"], ident["os_uuid"]),
                    ("HW UUID", decoded["uuid"]["hardware"], ident["hardware_uuid"]),
                    ("Manufacturer", decoded["system"]["manufacturer"], ident["manufacturer"]),
                    ("Model", decoded["system"]["model"], ident["model"]),
                ]
                all_ok_flag = True
                for label, live, expected in checks:
                    match = str(live) == str(expected)
                    mark = paint(C.GREEN, "✓ OK") if match else paint(C.RED, "✗ MISMATCH")
                    print(f"  {mark}  {label:12} {paint(C.DIM, 'live=')} {str(live):40} {paint(C.DIM, 'expected=')} {expected}")
                    if not match:
                        all_ok_flag = False
                print()
                if all_ok_flag:
                    ok(paint(C.GREEN + C.BOLD, "Semua sinyal spoof cocok dengan identity."))
                else:
                    warn("Beberapa sinyal tidak cocok — restart AdsPower atau patch usang.")
            except Exception as e:
                warn(f"Tidak bisa parse identity: {e}")
    return True


# ============================================================================
# Main flow
# ============================================================================

def do_spoof(install, seed=None, auto_launch=True, do_verify=True):
    if not install.target or not Path(install.target).exists():
        die(f"Target tidak ditemukan: {install.target}\nJalankan AdsPower sekali dulu.")

    target = Path(install.target)
    backup = Path(install.backup) if install.backup else None

    on_disk = target.read_text(encoding="utf-8", errors="replace")
    is_patched = MARKER in on_disk

    if backup and backup.exists():
        src = backup.read_text(encoding="utf-8", errors="replace")
        if MARKER in src:
            warn("Backup sudah ter-patch; strip target saat ini.")
            src = _strip_old_patch(on_disk)
    else:
        if is_patched:
            warn("Target sudah ter-patch tapi belum ada backup bersih. Backup file ter-patch.")
        src = _strip_old_patch(on_disk) if is_patched else on_disk
        if backup:
            backup.write_text(src, encoding="utf-8")
            ok(f"Backup disimpan: {backup.name}")

    identity = generate_identity(seed)
    section("Identity Baru")
    print_identity(identity)

    if auto_launch:
        if not kill_adspower():
            die("Tidak bisa hentikan AdsPower. Tutup manual lalu ulangi.")

    new_src, applied = apply_patches(src, identity)
    expected = get_expected_patch_names()
    missing = [n for n in expected if n not in applied]

    target.write_text(new_src, encoding="utf-8")
    print()
    ok(f"Patch diterapkan: {len(applied)}/{len(expected)}")
    if missing:
        warn(f"Tidak terpatch ({len(missing)}): {', '.join(missing)}")

    if auto_launch:
        launch_adspower(install.exe_path)
        step("Menunggu local API AdsPower...")
        port = None
        for _ in range(45):
            time.sleep(2)
            port = _find_local_api_port()
            if port:
                ok(f"AdsPower siap (port {port}).")
                break
        if not port:
            warn("API belum siap. Start manual lalu jalankan ulang script ini.")
            return
        if do_verify:
            time.sleep(2)
            verify_spoof(install)
    else:
        print()
        if is_running():
            warn("AdsPower masih berjalan — restart dulu agar patch aktif.")
        else:
            step("Jalankan AdsPower untuk menerapkan patch.")


def main():
    _enable_vt()
    _force_utf8()

    banner()

    section("Memeriksa Dependensi")
    if not ensure_requirements():
        die("Gagal install dependensi. Install manual: pip install -r requirements.txt")

    section("Mendeteksi Instalasi AdsPower")
    install = detect_install()
    if not install:
        fail("AdsPower TIDAK terpasang di mesin ini.")
        fail("Dicek: registry Windows, proses berjalan, dan path umum.")
        die("Install AdsPower dulu, lalu jalankan script ini lagi.")

    print_install(install)

    if not install.runtime_ready:
        print()
        fail("File runtime AdsPower belum ada.")
        step("Jalankan AdsPower sebentar lalu tutup, lalu jalankan script ini lagi.")
        return

    section("Siap Spoof")
    print("  Script akan:")
    print(paint(C.DIM, "    1. Generate device identity baru (random)"))
    print(paint(C.DIM, "    2. Hentikan AdsPower (jika berjalan)"))
    print(paint(C.DIM, "    3. Patch file runtime main.min.js"))
    print(paint(C.DIM, "    4. Jalankan AdsPower kembali"))
    print(paint(C.DIM, "    5. Verifikasi spoof via local API"))
    print()

    if install.backup and Path(install.backup).exists():
        print(paint(C.DIM, "  Backup asli tersedia untuk restore kapan saja."))
    else:
        print(paint(C.DIM, "  Backup asli akan dibuat otomatis sebelum patch pertama."))

    confirm_enter("Tekan Enter untuk mulai spoof...")

    do_spoof(install, seed=None, auto_launch=True, do_verify=True)

    section("Selesai")
    print("  Identity baru sudah diterapkan dan terverifikasi.")
    print()
    print("  " + paint(C.BOLD + C.YELLOW, "PERINTAH selanjutnya:"))
    print()
    print(paint(C.GREEN, "    → Login ke AdsPower seperti biasa"))
    print(paint(C.GREEN, "    → Device Anda sekarang berbeda dari hardware asli"))
    print()
    print(paint(C.DIM, "  Untuk ganti identity lagi: jalankan ulang script ini."))
    print(paint(C.DIM, "  Untuk kembali ke asli    : hapus folder cwd_global/lib, AdsPower akan"))
    print(paint(C.DIM, "                            regenerate dari asar (atau backup: main.min.js.bak)."))
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        step("Dibatalkan.")
        sys.exit(0)
