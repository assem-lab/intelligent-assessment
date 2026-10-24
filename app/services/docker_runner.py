
"""Run submitted Python code in an isolated Docker container."""

import subprocess
import uuid


DOCKER_IMAGE = "assessment-python-runner"
EXECUTION_TIMEOUT = 5
MEMORY_LIMIT = "128m"
CPU_LIMIT = "0.5"


def run_python_code(code: str) -> dict:
    """Execute submitted Python code in a resource-limited Docker container."""

    container_name = f"assessment-runner-{uuid.uuid4().hex[:12]}"

    command = [
        "docker",
        "run",
        "--name",
        container_name,
        "--rm",
        "--network=none",
        "--memory",
        MEMORY_LIMIT,
        "--cpus",
        CPU_LIMIT,
        "--pids-limit",
        "32",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--user",
        "10001:10001",
        "--interactive",
        DOCKER_IMAGE,
        "python",
        "-I",
        "-c",
        code,
    ]

    try:
        result = subprocess.run(
            command,
            input="",
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT,
            check=False,
        )

        return {
            "exit_code": result.returncode,
            "stdout": result.stdout[:10000],
            "stderr": result.stderr[:10000],
            "timed_out": False,
        }

    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        return {
            "exit_code": None,
            "stdout": "",
            "stderr": "Execution timed out.",
            "timed_out": True,
        }

    except subprocess.TimeoutExpired:
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": "Execution timed out.",
            "timed_out": True,
        }

    except OSError as error:
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": f"Could not start Docker: {error}",
            "timed_out": False,
        }
