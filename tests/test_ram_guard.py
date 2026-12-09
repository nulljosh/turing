"""app/ram_guard.py with every reading faked: its own self-test, vm_stat parsing, --gate's exit codes, and that a
headless run can never start the local model server. No model, no server, nothing real is read."""
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
os.environ["SAMANTHA_HEADLESS"] = "1"
import ram_guard as g  # noqa: E402

g._check()
VM = """Mach Virtual Memory Statistics: (page size of 4096 bytes)
Pages free:                                1000.
Pages active:                            800541.
Pages inactive:                            2000.
Pages speculative:                          500.
"""
assert g.parse_vm_stat(VM) == 3500 * 4096, g.parse_vm_stat(VM)
assert g.parse_vm_stat("Pages free: 5.") is None, "no page size must read as unknown"
assert g.main(["--check"]) == 0
assert g.main(["--gate", "3b", "her coder"]) == 1, "a headless gate must say no"
assert g.main(["--bogus"]) == 2
assert g.file_bytes("/no/such/model.gguf", 123) == 123

import tools_llm  # noqa: E402
with mock.patch.object(tools_llm, "_get", return_value=None), mock.patch.object(tools_llm.os.path, "exists", return_value=True), \
        mock.patch("subprocess.Popen") as popen:
    assert tools_llm.start_local(wait=0) is False
    assert not popen.called, "a headless run started a model server"
print("PASS: ram_guard refuses without room, reads vm_stat, gates shell scripts, and tests never start a model")
