"""Replace the running single-file launcher and roll back if startup fails."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path


WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 258
SYNCHRONIZE = 0x00100000
PROCESS_TERMINATE = 0x0001
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


def wait_for_process_exit(pid: int, timeout: float = 120.0) -> None:
    """Wait for the parent process to release the executable file."""
    if os.name != "nt":
        raise OSError("快捷卡片更新助手仅支持 Windows。")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel32.WaitForSingleObject.restype = ctypes.c_ulong
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        error = ctypes.get_last_error()
        # The app may have exited between spawning this helper and opening its handle.
        if error == 87:
            return
        raise ctypes.WinError(error)
    try:
        result = kernel32.WaitForSingleObject(handle, int(timeout * 1000))
        if result == WAIT_TIMEOUT:
            raise TimeoutError("主程序未能在 120 秒内退出，更新已取消。")
        if result != WAIT_OBJECT_0:
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel32.CloseHandle(handle)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def terminate_process(pid: int) -> None:
    if os.name != "nt":
        return
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel32.TerminateProcess.restype = ctypes.c_int
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.OpenProcess(PROCESS_TERMINATE | SYNCHRONIZE, False, pid)
    if handle:
        try:
            kernel32.TerminateProcess(handle, 1)
            kernel32.WaitForSingleObject(handle, 5000)
        finally:
            kernel32.CloseHandle(handle)


def install_update(parent_pid: int, target: Path, package: Path, marker: Path) -> None:
    target = target.resolve()
    package = package.resolve()
    marker = marker.resolve()
    if not target.is_file() or not package.is_file():
        raise FileNotFoundError("程序文件或已验证的更新包不存在。")
    if target == package:
        raise ValueError("更新包不能是当前运行的程序文件。")

    wait_for_process_exit(parent_pid)
    target_dir = target.parent
    backup = target.with_name(f"{target.name}.backup-{uuid.uuid4().hex[:8]}")
    staged = None
    new_process = None
    marker.unlink(missing_ok=True)

    try:
        # Stage next to the installed executable so the final rename stays on one volume.
        fd, staged_name = tempfile.mkstemp(prefix=f".{target.stem}-update-", suffix=target.suffix, dir=target_dir)
        os.close(fd)
        staged = Path(staged_name)
        shutil.copyfile(package, staged)
        if sha256_file(staged) != sha256_file(package):
            raise IOError("复制到程序目录后的更新包校验失败。")

        os.replace(target, backup)
        os.replace(staged, target)
        staged = None

        flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        new_process = subprocess.Popen(
            [str(target), "--quickcard-update-started", str(marker)],
            cwd=str(target_dir),
            creationflags=flags,
            close_fds=True,
        )

        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if marker.is_file():
                try:
                    backup.unlink(missing_ok=True)
                    package.unlink(missing_ok=True)
                except OSError:
                    # A stale backup or verified download is harmless; startup succeeded.
                    pass
                return
            if new_process.poll() is not None:
                raise RuntimeError("新版本启动后立即退出，已准备恢复旧版本。")
            time.sleep(0.25)
        raise TimeoutError("新版本未能在 60 秒内完成启动，已准备恢复旧版本。")

    except Exception:
        if new_process is not None and new_process.poll() is None:
            terminate_process(new_process.pid)
        restored = False
        if backup.exists():
            try:
                target.unlink(missing_ok=True)
                os.replace(backup, target)
                restored = True
            except OSError as rollback_error:
                raise RuntimeError(f"更新失败且自动回滚失败；旧版备份仍在：{backup}\n{rollback_error}")
        elif target.exists():
            # Installation failed before the old file was moved; restart it as-is.
            restored = True
        if restored:
            subprocess.Popen(
                [str(target)],
                cwd=str(target_dir),
                creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
            )
        raise
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
        marker.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="快捷卡片启动器更新助手")
    parser.add_argument("--wait-pid", required=True, type=int)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--startup-marker", required=True, type=Path)
    args = parser.parse_args()
    try:
        install_update(args.wait_pid, args.target, args.package, args.startup_marker)
        return 0
    except Exception as error:
        # Keep the helper silent; the GUI already showed progress and the old app can be restarted.
        log_path = Path(tempfile.gettempdir()) / "quickcard-update-helper.log"
        try:
            with log_path.open("a", encoding="utf-8") as log:
                log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {error}\n")
        except OSError:
            pass
        try:
            ctypes.windll.user32.MessageBoxW(
                None,
                f"更新未能完成，已尝试恢复旧版本。\n\n{error}",
                "快捷卡片启动器在线升级",
                0x10 | 0x0,
            )
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
