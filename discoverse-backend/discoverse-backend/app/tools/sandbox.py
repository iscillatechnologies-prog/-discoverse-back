"""Docker-backed Python sandbox for arbitrary code execution."""
from __future__ import annotations
import asyncio
import tempfile
import os
import shutil
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("sandbox")


async def run_python(code: str, *, timeout: int | None = None) -> dict:
    settings = get_settings()
    timeout = timeout or settings.docker_sandbox_timeout
    workdir = tempfile.mkdtemp(prefix="sandbox_")
    try:
        script_path = os.path.join(workdir, "main.py")
        with open(script_path, "w") as f:
            f.write(code)
        cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            "--memory", settings.docker_sandbox_memory,
            "--cpus", str(settings.docker_sandbox_cpus),
            "--read-only",
            "--tmpfs", "/tmp:rw,size=64m",
            "-v", f"{workdir}:/app:ro",
            "-w", "/app",
            settings.docker_sandbox_image,
            "python", "main.py",
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            return {"exit_code": -1, "stdout": "", "stderr": "Execution timed out", "timeout": True}
        return {
            "exit_code": proc.returncode,
            "stdout": stdout.decode(errors="replace")[:10000],
            "stderr": stderr.decode(errors="replace")[:10000],
            "timeout": False,
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
