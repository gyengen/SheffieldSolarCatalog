"""Run an offline tutorial in a fresh IPython process, without a kernel server."""

import sys

import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from matplotlib_inline.backend_inline import configure_inline_support

shell = InteractiveShell.instance()
configure_inline_support(shell, "inline")
book = nbformat.read(sys.argv[1], as_version=4)
for count, cell in enumerate((c for c in book.cells if c.cell_type == "code"), 1):
    cell.execution_count = count
    cell.outputs = []
    with capture_output() as captured:
        result = shell.run_cell(cell.source, store_history=False)
    result.raise_error()
    if captured.stderr:
        print(captured.stderr, file=sys.stderr)
    if captured.stdout:
        cell.outputs.append(nbformat.v4.new_output("stream", name="stdout", text=captured.stdout))
    for display in captured.outputs:
        cell.outputs.append(
            nbformat.v4.new_output("display_data", data=display.data, metadata=display.metadata)
        )
if not any("image/png" in o.get("data", {}) for c in book.cells for o in c.get("outputs", [])):
    raise RuntimeError("Tutorial did not produce a figure")
nbformat.write(book, "result.ipynb")
