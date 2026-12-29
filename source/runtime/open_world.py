#!/usr/bin/env python3
"""Start a local district session. Runs from the delivered directory or the source checkout."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler


def locate():
    here = Path(__file__).resolve().parent
    base=here
    options=[*base.parents,Path.home()/'road-world-model']
    fallback=next((root for root in options if (root/".deps/adapters-env/bin/python").is_file() and (root/"roadworld").is_dir()),options[-1])
    platform=Path(os.environ.get("HK_MAIN",fallback))
    return base, platform


def port_number():
    with socket.socket() as session:
        session.bind(("127.0.0.1", 0))
        return session.getsockname()[1]


def main():
    base, platform = locate()
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--server-only", action="store_true")
    ap.add_argument("--base-road", action="store_true", help="Use the platform's stock simulator without R5 fixed collision geometry")
    ap.add_argument(
        "--check", action="store_true", help="Verify the local page, physics and both sensor backends, then stop."
    )
    ap.add_argument("--station", type=float, default=120.322)
    ap.add_argument("--recordings", type=Path)
    args = ap.parse_args()
    spec = json.loads((base / "D/world/manifest.json").read_bytes())
    runtime = platform / ".deps/adapters-env/bin/python"
    if (
        not runtime.is_file()
        or not (platform / "roadworld/api.py").is_file()
        and not (platform / "roadworld/api").is_dir()
    ):
        sys.exit(
            "请设置 HK_MAIN 指向安装了 Roadworld 运行环境的目录。"
        )
    if not 0 <= args.station <= spec["route_length_m"]:
        ap.error("invalid station")
    port = args.port or port_number()
    addr = f"http://127.0.0.1:{port}/district.html?world={spec['id']}&lens=driver&m={args.station:.3f}"
    env = dict(
        os.environ,
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=os.pathsep.join([str(platform), str(base / "D")]) if not args.base_road else str(platform),
        ROADWORLD_PHYSX_LIB=str(
            platform / ".deps/roadworld-physx-build/libroadworld_physx.so"
        ),
    )
    opener = build_opener(ProxyHandler({}))
    with tempfile.TemporaryDirectory(prefix="wan-chai-viewer-") as work:
        records = args.recordings or (
            (Path(work) / "check") if args.check else base / "local-runs"
        )
        records.mkdir(exist_ok=True, parents=True)
        app = subprocess.Popen(
            [
                str(runtime),
                "-m",
                "roadworld.api",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                *([] if args.base_road else ["--components", str(base / "D/drive-components.json")]),
                "--worlds-dir",
                str(base / "D"),
                "--recordings-dir",
                str(records),
            ],
            env=env,
            cwd=platform,
        )
        try:
            for _ in range(300):
                if app.poll() is not None:
                    raise RuntimeError("Roadworld did not start")
                try:
                    with opener.open(addr, timeout=2) as response:
                        if (
                            response.status == 200
                            and b"<html" in response.read().lower()
                        ):
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Timed out waiting for the local viewer")
            print(addr, flush=True)
            print(
                ("标准路面配置，未加载 R5 街边碰撞扩展。" if args.base_road else
                 "预览沿固定轨迹回放。进入驾驶后启用 R5 街边静态碰撞与 Roadworld PhysX 单盒配置。"),
                flush=True,
            )
            if args.check:
                with opener.open(f"http://127.0.0.1:{port}/api/status?world={spec['id']}",timeout=185) as reply:
                    status=json.load(reply)
                if not status["ready"]:
                    raise RuntimeError(status.get("error","Roadworld is not ready"))
                expected="physx" if args.base_road else "wan_chai_r5:MountedScene"
                if status["physics"]["provider"]!=expected:
                    raise RuntimeError("Unexpected physics component")
                print("驾驶后端已就绪",expected,status["camera"]["provider"],status["lidar"]["ready"],flush=True)
                return
            chrome = shutil.which("google-chrome") or shutil.which("chromium")
            if args.server_only or not chrome:
                print("在浏览器打开上方地址。按 Ctrl+C 停止本机服务。", flush=True)
                app.wait()
            else:
                with contextlib.suppress(KeyboardInterrupt):
                    subprocess.run(
                        [
                            chrome,
                            "--no-first-run",
                            "--no-default-browser-check",
                            "--enable-gpu",
                            "--enable-features=Vulkan",
                            "--use-angle=vulkan",
                            "--user-data-dir=" + str(Path(work) / "chrome"),
                            "--app=" + addr,
                        ],
                        check=True,
                    )
        except KeyboardInterrupt:
            pass
        finally:
            if app.poll() is None:
                app.terminate()
                try:
                    app.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait()


if __name__ == "__main__":
    main()
