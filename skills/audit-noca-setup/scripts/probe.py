"""Read-only local prerequisite probe. No install, network, VM, gateway or WSL startup.

Run in the intended NOCA host; on native Windows, only list WSL registered
distributions. No raw command output, credential/config values or paths printed.
"""
from __future__ import annotations
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable

Result = tuple[int | None, str]
Runner = Callable[[list[str]], Result]


def run(args: list[str]) -> Result:
    try:
        p = subprocess.run(args, capture_output=True, timeout=8, check=False)
        data = p.stdout
        # wsl.exe sometimes writes UTF-16LE, other commands typically UTF-8.
        output = data.decode("utf-16-le" if b"\x00" in data[:100] else "utf-8", errors="replace")
        return p.returncode, output
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def probe(*, osname: str | None = None, machine: str | None = None,
          release: str | None = None, find=shutil.which, runner: Runner = run,
          env=None, home: Path | None = None, exists=None) -> dict:
    osname = osname or platform.system()
    machine = machine or platform.machine()
    release = release or platform.release()
    env = os.environ if env is None else env
    home = home or Path.home()
    exists = exists or (lambda path: path.exists())
    wsl = osname == "Linux" and ("microsoft" in release.lower() or bool(env.get("WSL_DISTRO_NAME")))
    host = "Windows" if osname == "Windows" else "WSL2/Linux" if wsl else osname
    checks = {}

    def item(key, state, detail=None):
        checks[key] = {"status": state}
        if detail:
            checks[key]["detail"] = detail

    def present(name):
        return bool(find(name))

    if osname == "Windows":
        if present("wsl.exe"):
            rc, output = runner(["wsl.exe", "--list", "--verbose"])
            # WSL V2 is the last column. Do not disclose distro names.
            versions = [m.group(1) for line in output.splitlines()
                        if (m := re.search(r"\s+([12])\s*$", line))]
            item("wsl2", "PASS" if rc == 0 and "2" in versions else "FAIL" if rc == 0 else "未驗",
                 "至少一個 WSL2 發行版" if rc == 0 and "2" in versions else "需確認 WSL2 發行版")
        else:
            item("wsl2", "FAIL", "未找到 wsl.exe")
        item("noca_runtime", "未驗", "在已授權且正在運行的目標 WSL2 發行版內重新執行；此檢查不啟動 WSL")
        windows_skill = Path(env.get("CODEX_HOME", str(home / ".codex"))) / "skills/noca-cli/SKILL.md"
        item("native_codex_skill", "未驗" if exists(windows_skill) else "SKIP",
             "找到檔案仍須實際確認 Codex 載入及 WSL 接頭" if exists(windows_skill) else "未找到於預設/設定的 Codex 搜尋位置")
        return {"host": host, "architecture": machine, "checks": checks, "noca_ready": False, "scope": "read-only prerequisites"}

    native_supported = ((osname == "Linux" and machine.lower() in {"x86_64","amd64","aarch64","arm64"}) or
                        (osname == "Darwin" and machine.lower() in {"aarch64","arm64"}))
    item("platform", "PASS" if native_supported else "FAIL", "managed CLI host platform")
    if not native_supported:
        return {"host": host, "architecture": machine, "checks": checks, "noca_ready": False, "scope": "read-only prerequisites"}
    if present("noca"):
        rc, output = runner(["noca", "version"])
        match = re.search(r"\b(?:v)?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\b", output)
        item("cli", "PASS" if rc == 0 and match else "FAIL", match.group(1) if rc == 0 and match else "版本回應未核實")
    else:
        item("cli", "FAIL", "PATH 未找到 noca；尚須核對官方安裝位置")
    deps = ["docker","cosign","curl","tar","lsof"]
    if osname == "Linux":
        deps.append("sha256sum")
    else:
        deps.append("shasum")
    for dep in deps:
        item("dependency_" + dep, "PASS" if present(dep) else "FAIL")
    # Explicit local socket only; never contact arbitrary Docker context/server.
    configured = env.get("DOCKER_HOST", "")
    socket = configured[7:] if configured.startswith("unix://") else (
        "/var/run/docker.sock" if not configured else "")
    if socket.startswith("/") and exists(Path(socket)) and present("docker"):
        rc, output = runner(["docker", "--host", "unix://" + socket, "info", "--format", "{{.OSType}}"])
        item("docker_engine", "PASS" if rc == 0 and output.strip() == "linux" else "FAIL")
    else:
        item("docker_engine", "未驗", "未確認本機 Unix socket；未連線其他 context")
    if osname == "Linux":
        rc, output = runner(["ps", "-p", "1", "-o", "comm="]) if present("ps") else (None, "")
        item("systemd", "PASS" if rc == 0 and output.strip() == "systemd" else "FAIL")
        rc, _ = runner(["systemctl", "--user", "show", "--property=Version", "--value"]) if present("systemctl") else (None, "")
        item("systemd_user", "PASS" if rc == 0 else "FAIL")
    else:
        item("launchd_user", "未驗", "需在已登入的 macOS 使用者 session 實測")
    skill = Path(env.get("CODEX_HOME", str(home / ".codex"))) / "skills/noca-cli/SKILL.md"
    item("official_skill_file", "未驗" if exists(skill) else "SKIP",
         "檔案存在；來源、版本及宿主載入仍需驗證" if exists(skill) else "未找到於預設/設定的 Codex 搜尋位置")
    for key in ("credentials", "gateway", "target", "lite_smoke", "browser_safety"):
        item(key, "未驗", "需獲准後依 acceptance.md 另行實測")
    # Intentionally never imply end-to-end readiness from prerequisite checks.
    return {"host": host, "architecture": machine, "checks": checks, "noca_ready": False, "scope": "read-only prerequisites"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(probe(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
