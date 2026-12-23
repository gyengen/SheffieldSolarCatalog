"""Run offline tutorial notebooks as IPython cells in isolated directories."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from IPython.core.interactiveshell import InteractiveShell


def main():
    directory = Path(__file__).resolve().parent
    for path in sorted(directory.glob("0*.ipynb")):
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        initial = Path.cwd()
        shell = InteractiveShell.instance()
        count = 0
        try:
            with TemporaryDirectory() as work:
                os.chdir(work)
                try:
                    for cell in notebook.cells:
                        if cell.cell_type == "code":
                            result = shell.run_cell(cell.source, store_history=False)
                            result.raise_error()
                            count += 1
                finally:
                    os.chdir(initial)
        finally:
            InteractiveShell.clear_instance()
        if not count:
            raise ValueError(f"No code in {path.name}")
        print(f"Passed {path.name} with {count} code cells")


if __name__ == "__main__":
    main()
