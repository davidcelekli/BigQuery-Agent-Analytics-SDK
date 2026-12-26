"""One fault at a time; each must make the handoff tests fail."""
import pathlib
import re
import subprocess
import sys

J = pathlib.Path("deploy/skill_evolution_job/skill_evolution_job")
FOUND = 'if glob.glob(os.path.join(glob.escape(run_dir), "initial_*_skill.md")):'
FAULTS = [
    ("always says snapshots exist", "main.py", FOUND, "if True:"),
    ("never says snapshots exist", "main.py", FOUND, "if False:"),
    ("folder name read as a pattern", "main.py", "glob.escape(run_dir)", "run_dir"),
    ("any snapshot counts as initial", "main.py", "initial_*_skill.md", "*_skill.md"),
    ("sentence left out", "main.py", '          f"{snapshots_note}"\n', ""),
    ("agent not told to take them", "main.py",
     "\" evolving, call snapshot_skills('initial', run_dir).\\n\"", '" evolving.\\n"'),
    ("upload record kept", "main.py",
     "      tools._uploaded_handoffs.pop(os.path.realpath(run_dir), None)\n", ""),
    ("tools: missing content written", "tools.py",
     "if cached is not None and handoff_content is not None:", "if cached is not None:"),
    ("tools: cache never used", "tools.py",
     "if cached is not None and handoff_content is not None:", "if False:"),
    ("coevolve: missing content written", "coevolve.py",
     "elif _precomputed and handoff_content:", "elif _precomputed:"),
    ("coevolve: cache never used", "coevolve.py",
     "elif _precomputed and handoff_content:", "elif False:"),
    ("separator not checked", "handoff.py",
     "if not separator or not _SHA256", "if not _SHA256"),
]


def run():
  r = subprocess.run(
      [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider",
       "tests/test_skill_evo_job_handoff.py"],
      capture_output=True, text=True)
  return r.returncode, r.stdout


code, out = run()
print("clean:", out.strip().splitlines()[-1])
assert code == 0
missed = 0
for name, file, old, new in FAULTS:
  path = J / file
  text = path.read_text()
  assert text.count(old) == 1, (name, text.count(old))
  path.write_text(text.replace(old, new))
  compile(path.read_text(), str(path), "exec")
  code, out = run()
  path.write_text(text)
  # 1 = tests ran and some failed; anything else is a broken fault.
  caught = code == 1 and " passed" in out
  missed += not caught
  print("CAUGHT" if caught else f"MISSED({code})", name)
  for line in re.findall(r"^FAILED \S+", out, re.M):
    print("   ", line)
print(len(FAULTS), "faults,", missed, "missed")
sys.exit(bool(missed))
