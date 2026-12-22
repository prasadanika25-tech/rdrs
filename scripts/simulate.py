"""Safe trigger from guide section 15. Touches only files it creates itself."""
import os
import pathlib
import tempfile
import time

root = pathlib.Path("data/sandbox")
root.mkdir(parents=True, exist_ok=True)
sandbox = pathlib.Path(tempfile.mkdtemp(prefix="run_", dir=root))
time.sleep(1)  # let the monitor start watching the new folder
files = [sandbox / f"file_{i}.txt" for i in range(50)]
for f in files:
    f.write_text("normal document content")
for f in files:
    f.write_bytes(os.urandom(20000))
    f.rename(f.with_suffix(".locked"))
print(f"Simulated burst in {sandbox}")
