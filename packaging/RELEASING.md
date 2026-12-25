# Releasing and Publishing SSC

GitHub (`gyengen/SheffieldSolarCatalog`) is the single ground truth for the Sheffield Solar Catalog (SSC). All downstream distribution channels update automatically from tagged GitHub releases rather than manual local uploads.

## Release architecture

```text
GitHub tag push (v<version>)
  └─ .github/workflows/release.yml
       ├─ build-and-verify
       │    ├─ ruff check & format, uv lock --check, cffconvert --validate
       │    ├─ version consistency (pyproject.toml, ssc/__init__.py,
       │    │   CITATION.cff, CITATION.bib key & version, CHANGELOG.md, .zenodo.json, tag)
       │    ├─ build wheel + sdist, twine check --strict, sdist/wheel content audit
       │    └─ clean-venv wheel (full offline ssc self-test + example/replay) & sdist smoke tests
       ├─ github-release
       │    └─ creates GitHub Release (dist/*.whl, dist/*.tar.gz, SHA256SUMS.txt)
       │         └─ [stable releases] Zenodo webhook mints versioned + concept DOI via .zenodo.json
       ├─ publish-testpypi  (pre-releases: dev / a / b / rc)
       │    └─ OIDC Trusted Publishing -> https://test.pypi.org/p/sheffield-solar-catalog
       └─ publish-pypi      (stable releases: e.g. 0.4.0)
            └─ OIDC Trusted Publishing -> https://pypi.org/p/sheffield-solar-catalog
                 └─ conda-forge regro-cf-autotick-bot opens feedstock PR automatically
```

---

## One-time external setup (maintainer checklist)

Complete these one-time registrations in the external web UIs before pushing the first release tag:

### 1. GitHub Environments (`testpypi` and `pypi`)

In GitHub repository **Settings → Environments**, create:

- **`testpypi`**: used by `publish-testpypi` for pre-release tags (`v0.4.0rc1`, etc.).
- **`pypi`**: used by `publish-pypi` for formal releases (`v0.4.0`, etc.). Recommended: enable **Required reviewers** on the `pypi` environment and restrict deployment branches/tags to `v*`.

### 2. TestPyPI and PyPI Trusted Publishing (OIDC)

No long-lived PyPI API tokens are stored in GitHub Secrets. Register a **Pending Publisher** on both indexes (under **Account Settings → Publishing → Add a new pending publisher**):

| Field | TestPyPI (`test.pypi.org`) | PyPI (`pypi.org`) |
| --- | --- | --- |
| PyPI Project Name | `sheffield-solar-catalog` | `sheffield-solar-catalog` |
| Owner | `gyengen` | `gyengen` |
| Repository name | `SheffieldSolarCatalog` | `SheffieldSolarCatalog` |
| Workflow name | `release.yml` | `release.yml` |
| Environment name | `testpypi` | `pypi` |

### 3. Zenodo archival (automatic DOI on formal releases)

1. Sign in to [Zenodo](https://zenodo.org/) with your GitHub account.
2. Under **GitHub** settings, toggle `gyengen/SheffieldSolarCatalog` **ON**.
3. Zenodo reads [`.zenodo.json`](../.zenodo.json) automatically on every **non-prerelease** GitHub Release (`--prerelease` tags such as `v0.4.0rc1` are ignored by Zenodo, so pre-release checks will not mint premature DOIs).
4. Once `v0.4.0` mints the concept and version DOIs, record the concept DOI in `CITATION.cff`, `CITATION.bib`, `ssc/publication.py` (`ssc.cite()`), and `docs/about/index.md` in a follow-up documentation commit (or `0.4.1`).

### 4. conda-forge initial submission (once `0.4.0` is live on PyPI)

Do not submit pre-release versions to `conda-forge/staged-recipes`. Immediately after stable `0.4.0` is published on PyPI:

1. Fork and clone `https://github.com/conda-forge/staged-recipes`.
2. Copy [`packaging/conda-forge/recipe.yaml`](conda-forge/recipe.yaml) to `recipes/sheffield-solar-catalog/recipe.yaml`.
3. Set `context.version` to `"0.4.0"` and `source.sha256` to the SHA-256 of `sheffield_solar_catalog-0.4.0.tar.gz` (from PyPI or `SHA256SUMS.txt` on the GitHub Release).
4. Open a pull request to `conda-forge/staged-recipes` titled `Add recipe for sheffield-solar-catalog` and wait for CI + maintainer review.
5. After merge, conda-forge creates `conda-forge/sheffield-solar-catalog-feedstock`. From that point forward:
   - **`regro-cf-autotick-bot`** monitors PyPI and automatically opens version-bump PRs on the feedstock for every new stable release published from GitHub.
   - Optionally enable automatic merging of green bot PRs by adding `bot: { automerge: true }` (or `trusted_publishers`) to `conda-forge.yml` in the feedstock repository.

---

## Pre-release dry run (`0.4.0rc1`)

1. Confirm all checks on `master` are green (`test-installed-package` and `Documentation`).
2. Optionally trigger **Actions → Release → Run workflow** (`workflow_dispatch`) on `master` to verify the build, metadata, wheel/sdist checks, and full offline self-test without creating a tag or publishing.
3. Confirm the `testpypi` GitHub environment and TestPyPI pending publisher are configured.
4. Create and push the annotated release-candidate tag from `master`:

   ```bash
   git checkout master && git pull
   git tag -a v0.4.0rc1 -m "Release candidate 0.4.0rc1"
   git push origin v0.4.0rc1
   ```

5. Verify the resulting GitHub Pre-release (`v0.4.0rc1`, with `.whl`, `.tar.gz`, and `SHA256SUMS.txt`) and test installing cleanly from TestPyPI in a disposable environment:

   ```bash
   python -m venv /tmp/ssc-rc-test
   /tmp/ssc-rc-test/bin/python -m pip install \
     --index-url https://test.pypi.org/simple/ \
     --extra-index-url https://pypi.org/simple/ \
     --pre "sheffield-solar-catalog==0.4.0rc1"
   /tmp/ssc-rc-test/bin/ssc --version
   /tmp/ssc-rc-test/bin/ssc self-test --offline
   /tmp/ssc-rc-test/bin/ssc example rc-smoke
   /tmp/ssc-rc-test/bin/ssc verify rc-smoke
   ```

   *(Note: `--extra-index-url https://pypi.org/simple/` is required on TestPyPI so runtime dependencies such as `sunpy` and `astropy` resolve from real PyPI.)*

---

## Formal release (`0.4.0`)

1. Bump version from `0.4.0rc1` to `0.4.0` consistently in:
   - `pyproject.toml`
   - `ssc/__init__.py`
   - `CITATION.cff` (including `date-released`)
   - `CITATION.bib` (including `@misc{ssc040,` key)
   - `CHANGELOG.md` (`## 0.4.0 · <Date>`)
   - `uv.lock` (`uv lock`)
   - Status labels: `README.md`, `zensical.toml`, `docs/index.md` (remove `Pre-release` labels per `CONTRIBUTING.md`)
2. Merge via PR after all CI checks (`quality`, `wheel` 3.10–3.13, `portability` macOS/Windows, and `Documentation / build`) pass.
3. Push annotated tag `v0.4.0` from `master`:

   ```bash
   git checkout master && git pull
   git tag -a v0.4.0 -m "Release 0.4.0"
   git push origin v0.4.0
   ```

4. Approve the `pypi` environment deployment if required reviewers are enabled.
5. Confirm:
   - GitHub Release `v0.4.0` is live (non-prerelease) with wheel, sdist, and `SHA256SUMS.txt`.
   - PyPI page `https://pypi.org/project/sheffield-solar-catalog/0.4.0/` is live and `pip install sheffield-solar-catalog` works in a clean venv.
   - Zenodo record and DOI are minted automatically.
   - Submit the initial conda-forge PR to `conda-forge/staged-recipes` (first release only; subsequent releases are handled automatically by conda-forge's autotick bot).
6. Once PyPI (and conda-forge) packages are live, update user-facing installation commands in `README.md` and `docs/start/install.md` to `pip install "sheffield-solar-catalog[nn]"` (and `conda install -c conda-forge sheffield-solar-catalog`, noting that PyTorch is installed separately on conda-forge), and update `docs/performance.md` to `pip install "sheffield-solar-catalog[benchmark]"`.
