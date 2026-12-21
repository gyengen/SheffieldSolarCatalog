"""Stage the SSC website, keeping the distribution, notebooks and tests unchanged."""

import ast
import base64
import inspect
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from importlib.metadata import version
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import nbformat
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "website"
DOCS = OUT / "docs"
REPO = "https://github.com/gyengen/SheffieldSolarCatalog"
TUTORIALS = ("01_catalogue", "02_validation")
API = {
    "setup": (
        "Setup and verification",
        "configure download_model check_environment self_test enable_logging cite",
    ),
    "data": (
        "Observations and processing",
        "download load plan run contour example load_config clear_model_cache",
    ),
    "catalogues": (
        "Catalogues and measurements",
        "open_catalog describe output_columns Catalog CatalogIndex SunspotGroup",
    ),
    "types": ("Data classes and options", "Observation HarpPatch PlotStyle PotentialField"),
}


def notebooks():
    """Execute only the two trusted offline examples in private, disposable directories."""
    for name in TUTORIALS:
        path = ROOT / "examples" / (name + ".ipynb")
        with tempfile.TemporaryDirectory() as work:
            env = {k: v for k, v in os.environ.items() if not k.startswith(("SSC_", "JSOC_"))}
            env.update(
                SSC_CONFIG_FILE=str(Path(work) / "config.json"),
                SSC_MODEL_CACHE_DIR=str(Path(work) / "models"),
                MPLBACKEND="module://matplotlib_inline.backend_inline",
                OMP_NUM_THREADS="2",
                OPENBLAS_NUM_THREADS="2",
            )
            subprocess.run(
                [sys.executable, str(ROOT / "website/render.py"), str(path)],
                cwd=work,
                env=env,
                check=True,
                timeout=180,
            )
            book = nbformat.read(Path(work) / "result.ipynb", as_version=4)
            figure = next(
                o.data["image/png"]
                for c in book.cells
                for o in c.get("outputs", [])
                if "image/png" in o.get("data", {})
            )
            (DOCS / "assets" / (name + ".png")).write_bytes(base64.b64decode(figure))
            data = nbformat.writes(book).replace(work, "tutorial").replace(str(Path.home()), "~")
            (DOCS / "gallery" / path.name).write_text(data, encoding="utf-8")
            print("Executed", name, flush=True)


def _format_param(param):
    """Format a parameter cleanly without string-quoting postponed annotations."""
    text = str(param)
    if isinstance(param.annotation, str):
        text = text.replace(f": '{param.annotation}'", f": {param.annotation}", 1)
    return text


def signature(name, obj):
    """Show the installed public callable, even when a module shares its name."""
    sig = inspect.signature(obj).replace(return_annotation=inspect.Signature.empty)
    prefix = f"ssc.{name}"
    params = list(sig.parameters.values())
    parts = []
    keyword_only = False
    for i, param in enumerate(params):
        if param.kind == inspect.Parameter.VAR_POSITIONAL:
            keyword_only = True
        if param.kind == inspect.Parameter.KEYWORD_ONLY and not keyword_only:
            parts.append("*")
            keyword_only = True
        parts.append(_format_param(param))
        if param.kind == inspect.Parameter.POSITIONAL_ONLY and (
            i + 1 == len(params) or params[i + 1].kind != param.kind
        ):
            parts.append("/")
    inline = f"{prefix}({', '.join(parts)})"
    if len(inline) <= 72:
        return inline
    lines = [prefix + "(", *(f"    {part}," for part in parts), ")"]
    return "\n".join(lines)


def api():
    import ssc

    (DOCS / "api").mkdir()
    text = (ROOT / "website/api.md").read_text(encoding="utf-8")
    entries = {}
    for section in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        heading, body = section.strip().split("\n", 1)
        name, task = heading.split(" | ", 1)
        if name in entries:
            raise ValueError(f"Duplicate API entry for {name}")
        entries[name] = (task, body.strip())

    names = [name for _, group in API.values() for name in group.split()]
    if sorted(names) != sorted(entries) or set(names) != set(ssc.__all__) - {"__version__"}:
        raise ValueError("Keep website/api.md and API groups in sync with ssc.__all__")

    symbol_slug = {name: slug for slug, (_, group) in API.items() for name in group.split()}

    for idx, (slug, (title, group)) in enumerate(API.items(), 1):
        body_lines = []
        has_factory = False
        for name in group.split():
            task, body = entries[name]
            obj = getattr(ssc, name)
            body_lines.extend([f"## ssc.{name} {{#ssc.{name}}}", "", f"**{task}**", ""])
            call = signature(name, obj)
            if "<factory>" in call:
                has_factory = True
            if "\n" in call or inspect.isclass(obj):
                body_lines.extend(
                    [
                        '<details class="ssc-signature"><summary>Full signature</summary>',
                        f"<pre><code>{escape(call)}</code></pre>",
                        "</details>",
                        "",
                    ]
                )
            else:
                body_lines.extend([f"`{call}`", ""])
            examples = re.findall(r"^```python\n(.*?)^```", body, re.MULTILINE | re.DOTALL)
            if not examples:
                raise ValueError(f"Missing example for {name}")
            for example in examples:
                # Bind argument names and arity without executing downloads or inference.
                for node in ast.walk(ast.parse(example)):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                        owner = node.func.value
                        if isinstance(owner, ast.Name) and owner.id == "ssc":
                            target = getattr(ssc, node.func.attr)
                            if target is ssc.plan:
                                target = ssc.run  # plan forwards options to run
                            inspect.signature(target).bind(
                                *node.args, **{k.arg: k.value for k in node.keywords}
                            )
            rewritten = re.sub(
                r"\(#ssc\.([A-Za-z0-9_]+)\)",
                lambda m: (
                    f"(#ssc.{m[1]})"
                    if symbol_slug[m[1]] == slug
                    else f"({symbol_slug[m[1]]}.md#ssc.{m[1]})"
                ),
                body,
            )
            body_lines.extend([rewritten, ""])
            if inspect.isclass(obj):
                body_lines.extend(
                    [
                        f"::: ssc.{name}",
                        "    options:",
                        "      show_root_heading: false",
                        "      show_root_toc_entry: false",
                        "      inherited_members: true",
                        "      heading_level: 3",
                        "",
                    ]
                )
        page = [f"# {idx}. {title}", ""]
        if has_factory:
            page.extend(
                [
                    "In a constructor signature, `<factory>` creates a fresh default container for each instance.",
                    "",
                ]
            )
        page.extend(body_lines)
        (DOCS / "api" / f"{slug}.md").write_text("\n".join(page), encoding="utf-8")

    overview = [
        "# Python API",
        "",
        "Public functions and classes exported by `ssc`. Select a group below to inspect signatures, arguments, and worked examples.",
        "",
        "## API groups",
        "",
        "| Group | Symbols | What it covers |",
        "| --- | --- | --- |",
        "| [**1. Setup and verification**](setup.md) | `configure`, `download_model`, `check_environment`, `self_test`, `enable_logging`, `cite` | Configure preferences, download and verify U-Net weights, check devices, and run self-tests. |",
        "| [**2. Observations and processing**](data.md) | `download`, `load`, `plan`, `run`, `contour`, `example`, `load_config`, `clear_model_cache` | Request or load HMI data, preview and run time-series catalogues, segment in memory, and replay saved runs. |",
        "| [**3. Catalogues and measurements**](catalogues.md) | `open_catalog`, `describe`, `output_columns`, `Catalog`, `CatalogIndex`, `SunspotGroup` | Reopen saved runs, inspect coverage and schemas, and filter spot, umbra, or active-region tables. |",
        "| [**4. Data classes and options**](types.md) | `Observation`, `HarpPatch`, `PlotStyle`, `PotentialField` | Structured observation inputs, plotting options, and potential-field options. |",
        "",
        "## Related reference",
        "",
        "- [1. Configuration reference](../CONFIGURATION.md) — persistent preferences, environment variables, and local FITS layout.",
        "- [2. Parameters reference](../PARAMETERS.md) — per-run keyword arguments for `plan` and `run`.",
        "- [3. Data dictionary](../DATA_DICTIONARY.md) — measurement columns, presets, and output schemas.",
        "",
    ]
    (DOCS / "api" / "index.md").write_text("\n".join(overview), encoding="utf-8")


def check_dictionary():
    """Require each public measurement column in exactly one dictionary row."""
    import ssc

    section = (
        (DOCS / "DATA_DICTIONARY.md")
        .read_text(encoding="utf-8")
        .split("## Measurement rows\n", 1)[1]
        .split("### Active-region properties\n", 1)[0]
    )
    fields = re.findall(r"^\| ([^|]+) \|", section, re.MULTILINE)
    documented = [key for cell in fields for key in re.findall(r"`(\w+)`", cell)]
    if sorted(documented) != sorted(ssc.output_columns("all")):
        raise ValueError("Check feature column coverage in DATA_DICTIONARY.md")


def observation_notebook():
    """Package the gallery code without requiring network or HMI data in CI."""
    text = (DOCS / "gallery/index.md").read_text(encoding="utf-8")
    slugs = re.findall(r"\[\*\*\d+\. [^\]]+\*\*\]\((\w+)\.md\)", text)
    if not slugs:
        slugs = re.findall(r"^\d+\. \[.*?\]\((\w+)\.md\)", text, re.MULTILINE)
    if len(set(slugs)) != 7 or len(slugs) != 7:
        raise ValueError("Expected seven distinct HMI examples")
    cells = []

    def add(kind, source):
        cell = kind(source.strip())
        cell.id = f"ssc-hmi-{len(cells):02d}"
        cells.append(cell)

    add(
        nbformat.v4.new_markdown_cell,
        """# Sheffield Solar Catalog · One HMI observation

Run [4. Online example](https://gyengen.github.io/SheffieldSolarCatalog/start/online/) before starting.
Open this notebook in the directory containing `july/` and keep the original `hmi/` FITS files for Examples 6 and 7.
Each section runs independently. Reference numbers come from the 1 July 2023 observation (NOAA 13354, HARP 9729, CPU U-Net run).
Magnetic products are experimental.
""",
    )
    for number, slug in enumerate(slugs, 1):
        source = (DOCS / "gallery" / (slug + ".md")).read_text(encoding="utf-8")
        intro, example = source.split("## Run the example", 1)
        # Only the single-observation example belongs in the shared notebook.
        example = example.split("## Read the result", 1)[0]
        (code,) = re.findall(r"^```python\n(.*?)^```", example, re.MULTILINE | re.DOTALL)
        ast.parse(code)
        heading_and_intro = re.sub(r"^#\s+(?:\d+\.\s+)?", "", intro.strip(), count=1)
        add(nbformat.v4.new_markdown_cell, f"## {number}. " + heading_and_intro)
        add(nbformat.v4.new_code_cell, code)
        result = source.split("## Read the result", 1)[1]
        result = re.split(r"\n\n(?:---|\*\*See also|\s*\[)", result, maxsplit=1)[0]
        result = re.sub(r"^!\[.*?\]\(.*?\)\n\n(?:\*.*?\*\n\n)?", "", result.strip())
        result = re.sub(r"\[([^]]+)\]\(\w+\.md\)", r"\1", result)
        add(nbformat.v4.new_markdown_cell, "**Reference run**\n\n" + result)
    book = nbformat.v4.new_notebook(cells=cells)
    nbformat.validate(book)
    nbformat.write(book, OUT / "site/gallery/hmi_examples.ipynb")


def check_links(root):
    """Check page links, anchors, downloads and local assets without network access."""
    pages = {}
    links = []
    for f in root.rglob("index.html"):
        s = BeautifulSoup(f.read_bytes(), "html.parser")
        if f == root / "index.html":
            # Use the rendered theme navigation so changes in order or URLs are visible.
            tabs = [
                (a.get_text(strip=True), urljoin("https://a/", a["href"]))
                for a in s.select(".md-tabs a[href]")
                if a["href"] not in ("", ".", "./")
            ]
            routes = [
                (a.strong.get_text(strip=True), urljoin("https://a/", a["href"]))
                for a in s.select(".routes a[href]")
            ]
            if not tabs or tabs != routes:
                raise ValueError(f"Homepage sections differ from navigation: {tabs} vs {routes}")
        banner = s.select_one(".md-banner")
        if not banner or "Under development" not in banner.get_text():
            raise ValueError(f"Missing development notice on {f}")
        pages[f] = {t["id"] for t in s.select("[id]")}
        for t in s.select("a[href],img[src],script[src],iframe[src],video[src],link[rel=stylesheet]"):
            u = urlsplit(
                urljoin(
                    "https://a/" + str(f.parent.relative_to(root)) + "/",
                    t.get("href", t.get("src")),
                )
            )
            if u.hostname != "a":
                continue
            p = root / unquote(u.path[1:])
            if p.is_dir():
                p = p / "index.html"
            links.append((f, p, unquote(u.fragment)))
    errors = {
        (str(p), frag)
        for f, p, frag in links
        if not p.exists() or (frag and frag not in pages.get(p, set()))
    }
    if errors:
        raise ValueError(f"Broken site references: {sorted(errors)}")
    print(f"Checked {len(links)} references on {len(pages)} pages")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    # Keep historical reviews and maintainer notes out of public pages and search.
    shutil.copytree(
        ROOT / "docs",
        DOCS,
    )
    shutil.copytree(ROOT / "website/assets", DOCS / "assets")
    shutil.copytree(ROOT / "website/overrides", OUT / "overrides")
    shutil.copyfile(ROOT / "zensical.toml", OUT / "zensical.toml")
    shutil.copytree(ROOT / "ssc", OUT / "ssc", ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("VERIFICATION", "TESTING", "CHANGELOG"):
        shutil.copyfile(ROOT / (name + ".md"), DOCS / (name + ".md"))

    # Render the same licence shipped in the source archive and wheel.
    with (DOCS / "about/licensing.md").open("a", encoding="utf-8") as page:
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
        page.write(f"\n## Full core licence\n\n```text\n{license_text}\n```\n")

    def resolve(match):
        path, sep, fragment = match[1].partition("#")
        if not path or ":" in path or path.startswith("/"):
            return match[0]
        source = (
            ROOT
            if page.name in ("VERIFICATION.md", "CHANGELOG.md", "TESTING.md")
            else ROOT / "docs"
        )
        base = source / page.parent.relative_to(DOCS)
        target = (base / path).resolve()
        if path.startswith("docs/") and source == ROOT:
            return "](" + match[1][5:] + ")"
        if target.parent == ROOT and target.name in ("TESTING.md", "VERIFICATION.md", "CHANGELOG.md"):
            depth = len(page.parent.relative_to(DOCS).parts)
            return "](" + "../" * depth + target.name + sep + fragment + ")"
        if target.is_relative_to(ROOT / "docs"):
            return (
                "](" + path.removeprefix("../") + sep + fragment + ")"
                if page.parent == DOCS
                else match[0]
            )
        if not target.is_relative_to(ROOT) or not target.exists():
            return match[0]
        action = "tree" if target.is_dir() else "blob"
        return f"]({REPO}/{action}/master/{target.relative_to(ROOT).as_posix()}{sep}{fragment})"

    for page in DOCS.rglob("*.md"):
        text = page.read_text(encoding="utf-8").replace(
            "@VERSION@", version("sheffield-solar-catalog")
        )
        page.write_text(re.sub(r"\]\(([^)]+)\)", resolve, text), encoding="utf-8")
    api()
    notebooks()
    subprocess.run(
        [sys.executable, "-m", "zensical", "build", "--clean", "--strict"], cwd=OUT, check=True
    )
    for name in TUTORIALS:
        # Offer the original clean notebook alongside the rendered outputs.
        dest = OUT / "site/gallery" / name / (name + ".ipynb")
        shutil.copyfile(ROOT / "examples" / dest.name, dest)

    check_dictionary()
    observation_notebook()
    check_links(OUT / "site")


if __name__ == "__main__":
    main()
