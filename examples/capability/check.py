import subprocess
import tempfile
from itertools import product
from pathlib import Path


def cases():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "projection"
        subprocess.run(
            ["rustc", Path(__file__).with_name("original.rs"), "-o", exe], check=True
        )
        values = subprocess.check_output([exe], text=True).splitlines()
    args = product(range(2), range(2), range(2), range(3), range(2))
    for inputs, result in zip(args, values, strict=True):
        yield list(inputs), int(result)
