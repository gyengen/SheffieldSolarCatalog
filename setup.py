"""Ship a copy of the canonical verification inputs only in the build tree."""

from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithChecks(build_py):
    def run(self):
        super().run()
        target = Path(self.build_lib) / "ssc/verification/resources"
        for pattern in (
            "tests/*/test_*.py",
            "tests/build_hmi_fixture.py",
            "tests/data/*.json",
            "tests/data/*.npz",
            "benchmarks/hmi-20230701.json",
        ):
            for path in Path().glob(pattern):
                dst = target / path
                dst.parent.mkdir(parents=True, exist_ok=True)
                self.copy_file(str(path), str(dst))


setup(cmdclass={"build_py": BuildWithChecks})
