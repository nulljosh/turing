"""app/ram_guard.py with every reading faked: its own self-test, vm_stat parsing, --gate's exit codes, and that a
headless run can never start the local model server. No model, no server, nothing real is read."""
import os
import sys
import tempfile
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
assert g.running_in([("1", "/usr/bin/python3 -m llama_cpp.server --model x"), ("2", "vim notes"), (str(os.getpid()), "ollama runner")]) == ["llama_cpp.server"]
assert g.headroom(32 * g.GB) == g.HEADROOM and g.headroom(g.GB) == g.GB / 10

with tempfile.TemporaryDirectory() as d:  # a 500 MB box inside a bigger one: the smaller limit counts, and pages of read files are free
    os.makedirs(os.path.join(d, "a", "b"))
    for folder, limit in (("a", "2000000000"), ("a/b", "500000000")):
        for name, text in (("memory.max", limit), ("memory.current", "200000000"), ("memory.stat", "anon 5\ninactive_file 50000000\n")):
            with open(os.path.join(d, folder, name), "w") as f:
                f.write(text)
    own = os.path.join(d, "own")
    with open(own, "w") as f:
        f.write("0::/a/b\n")
    assert min(g.cgroup_limits(d, own)) == (500000000, 350000000), g.cgroup_limits(d, own)
    assert g.cgroup_limits(d, os.path.join(d, "missing")) == []
    os.makedirs(os.path.join(d, ".samantha"))
    with mock.patch.dict(os.environ, {"HOME": d, "USERPROFILE": d}):
        with open(os.path.join(d, ".samantha", "no-models"), "w"):
            pass
        assert g.switched_off(), "a no-models file must switch models off"
room = dict(running=lambda: [], env={}, off=lambda: False, memsize=lambda: 512 * 2**20)  # her smallest picker on a 500 MB computer
assert g.room_for(281e6, available=lambda: 400e6, **room)[0], "281 MB runs at full speed in 367 MB"
assert not g.room_for(281e6, available=lambda: 330e6, **room)[0], "in 315 MB it reads its file over and over"
assert not g.room_for(531e6, available=lambda: 400e6, **room)[0], "the full picker does not fit there"
if sys.platform != "darwin":  # the real readers, on GitHub's Linux and Windows
    assert g.read_memsize() > g.GB and 0 < g.read_available() <= g.read_memsize() and isinstance(g.read_running(), list)
assert g.file_bytes("/no/such/model.gguf", 123) == 123

import tools_llm  # noqa: E402
with mock.patch.object(tools_llm, "_get", return_value=None), mock.patch.object(tools_llm.os.path, "exists", return_value=True), \
        mock.patch("subprocess.Popen") as popen:
    assert tools_llm.start_local(wait=0) is False
    assert not popen.called, "a headless run started a model server"
print("PASS: ram_guard refuses without room, reads vm_stat and Linux limits, gates shell scripts, and tests never start a model")
