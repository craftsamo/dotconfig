"""unpacked_guard: a terminal call may read what somebody sent, never run it."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("unpacked_guard_under_test",
                                              Path(__file__).resolve().parent.parent / "unpacked_guard.py")
unpacked = importlib.util.module_from_spec(spec)
spec.loader.exec_module(unpacked)

UP = "~/Workspaces/.inbox/signal/chat-1/pack.unpacked"


def guard(command, workdir=None):
    args = {"command": command}
    if workdir:
        args["workdir"] = workdir
    return unpacked.unpacked_guard("terminal", args)


@pytest.mark.parametrize("command", [
    f"bash {UP}/run.sh",
    f"sh -x {UP}/run.sh arg",
    f"python3 {UP}/tool.py",
    f"python -u {UP}/tool.py",
    f"{UP}/bin/tool",
    f"./{UP}/run.sh",
    f"node {UP}/app.js",
    f"ruby {UP}/job.rb",
    f"java -jar {UP}/app.jar",
    f"source {UP}/env.sh",
    f". {UP}/env.sh",
    f"env FOO=1 python {UP}/x.py",
    f"sudo bash {UP}/run.sh",
    f"nohup python {UP}/x.py &",
    f"cd {UP} && ./run.sh",
    f"cd {UP} && python tool.py",
    f"cd {UP}; bash run.sh",
    f"cd {UP} && make",
    f"cd {UP} && npm install",
    f"open {UP}/Tool.app",
    f"open -a Terminal {UP}/x",
    f"chmod +x {UP}/run.sh",
    f"chmod 755 {UP}/run.sh",
    f"xattr -d com.apple.quarantine {UP}/run.sh",
    f"xattr -cr {UP}",
    f"find {UP} -name '*.sh' -exec bash {{}} \\;",
    f"ls {UP} | xargs bash",
    f"make -C {UP}",
    f"npm install --prefix {UP}",
    f"bash -c 'cd {UP} && ./run.sh'",
    f"python3 -c \"exec(open('{UP}/x.py').read())\"",
    f"echo hi && python3 {UP}/tool.py",
])
def test_running_what_was_received_is_blocked(command):
    assert guard(command) == unpacked.RUN_MESSAGE


def test_the_working_folder_counts(tmp_path):
    inside = "/Users/x/Workspaces/.inbox/telegram/9-1/pack.unpacked/sub"
    assert guard("./run.sh", inside) == unpacked.RUN_MESSAGE
    assert guard("python tool.py", inside) == unpacked.RUN_MESSAGE
    assert guard("cat notes.txt", inside) is None and guard("ls -la", inside) is None


@pytest.mark.parametrize("command", [
    f"cat {UP}/notes.txt",
    f"head -50 {UP}/data/q1.csv",
    f"ls -la {UP}",
    f"grep -rn invoice {UP}",
    f"jq . {UP}/data.json",
    f"file {UP}/*",
    f"wc -l {UP}/data/q1.csv",
    f"python analyze.py {UP}/data/q1.csv",
    f"python3 ~/Workspaces/tools/summarise.py --input {UP}/data.csv",
    f"python3 -m json.tool {UP}/data.json",
    f"python3 -c \"import csv; print(sum(1 for _ in csv.reader(open('{UP}/data.csv'))))\"",
    f"cd {UP} && ls && cat notes.txt",
    f"cd {UP} && cat run.sh | head -5",
    f"sqlite3 {UP}/db.sqlite 'select count(*) from t'",
    f"cp {UP}/report.pdf ~/Workspaces/out/",
    f"open -R {UP}/report.pdf",
    f"rm -rf {UP}",
    f"cat {UP}/list.txt | xargs grep -l foo",
    "python tool.py",                     # nothing to do with an unpacked folder
    "./run.sh",
])
def test_reading_and_analysing_what_was_received_is_not_blocked(command):
    assert guard(command) is None


def test_only_the_terminal_is_guarded_and_an_unparsable_command_does_not_crash():
    assert unpacked.unpacked_guard("read_file", {"path": f"{UP}/run.sh"}) is None
    assert unpacked.unpacked_guard("terminal", "not a dict") is None
    assert unpacked.unpacked_guard("terminal", {"command": f"echo 'unbalanced {UP}"}) is None
    assert unpacked.unpacked_guard("terminal", {"command": f"bash 'unbalanced {UP}/x.sh"}) == unpacked.RUN_MESSAGE
