"""Stage the SSC website, keeping the distribution, notebooks and tests unchanged."""

import ast
import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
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
        "configure check_environment self_test enable_logging cite",
    ),
    "data": (
        "Observations and processing",
        "download load plan run contour example benchmark load_config clear_model_cache",
    ),
    "catalogues": (
        "Catalogues and measurements",
        "open_catalog describe output_columns Catalog CatalogIndex SunspotGroup",
    ),
    "types": ("Observations and options", "Observation HarpPatch PlotStyle PotentialField"),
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


def api():
    (DOCS / "api").mkdir()
    module = ast.parse((ROOT / "ssc/__init__.py").read_text(encoding="utf-8"))
    exports = next(
        ast.literal_eval(n.value)
        for n in module.body
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "__all__"
    )
    documented = set()
    for slug, (title, names) in API.items():
        page = [f"# {title}", ""]
        for name in names.split():
            documented.add(name)
            page.extend([f"::: ssc.{name}", ""])
        (DOCS / "api" / (slug + ".md")).write_text("\n".join(page), encoding="utf-8")
    if documented != set(exports) - {"__version__"}:
        raise ValueError("Update website/build.py to match ssc.__all__")


def check_links(root):
    """Check page links, anchors, downloads and local assets without network access."""
    pages = {}
    links = []
    for f in root.rglob("index.html"):
        s = BeautifulSoup(f.read_bytes(), "html.parser")
        banner = s.select_one(".md-banner")
        if not banner or "Under development" not in banner.get_text():
            raise ValueError(f"Missing development notice on {f}")
        pages[f] = {t["id"] for t in s.select("[id]")}
        for t in s.select("a[href],img[src],script[src],link[rel=stylesheet]"):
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
        ignore=shutil.ignore_patterns("PUBLICATION.md", "RELEASE.md", "REVIEW.md", "VALIDATION.md"),
    )
    shutil.copytree(ROOT / "website/assets", DOCS / "assets")
    shutil.copytree(ROOT / "website/overrides", OUT / "overrides")
    shutil.copyfile(ROOT / "zensical.toml", OUT / "zensical.toml")
    shutil.copytree(ROOT / "ssc", OUT / "ssc", ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("VERIFICATION", "TESTING", "CHANGELOG"):
        shutil.copyfile(ROOT / (name + ".md"), DOCS / (name + ".md"))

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
        if (
            target.is_relative_to(ROOT / "docs")
            or target.parent == ROOT
            and target.name in ("TESTING.md", "VERIFICATION.md", "CHANGELOG.md")
        ):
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

    check_links(OUT / "site")


if __name__ == "__main__":
    main()
