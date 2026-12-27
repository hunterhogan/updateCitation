<!-- path-sync copy -n hunterhogan -->
# updateCitation

Automatically update `CITATION.cff` from your Python project's `pyproject.toml`, GitHub release data when enabled, and PyPI release data when enabled.

<!-- === DO_NOT_EDIT: path-sync badges === -->
[![PyPI version](https://img.shields.io/pypi/v/updateCitation)](https://pypi.org/project/updateCitation/)
[![Python requirement](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fhunterhogan%2FupdateCitation%2Fmain%2Fpyproject.toml&logo=python)](https://github.com/hunterhogan/updateCitation/blob/main/pyproject.toml)
[![PyPI development status](https://img.shields.io/pypi/status/updateCitation)](https://pypi.org/project/updateCitation/)
[![PyPI typing classification](https://img.shields.io/pypi/types/updateCitation)](https://pypi.org/project/updateCitation/)
<!-- === OK_EDIT: path-sync badges === -->

This README gives `updateCitation` specific commands and settings. For the surrounding tools, follow the tool maintainers' documentation: GitHub explains how [`CITATION.cff` files appear on GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files), Git explains [Git hooks](https://git-scm.com/docs/githooks), uv explains [`uv tool`](https://docs.astral.sh/uv/guides/tools/), `pre-commit` explains [`pre-commit`](https://pre-commit.com/), and PyPA explains [`pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/).

## Quick Start

Choose one of these:

| Goal                                                                  | Good fit          | File you create                        |
| --------------------------------------------------------------------- | ----------------- | -------------------------------------- |
| GitHub updates `CITATION.cff` after pushes to a GitHub repository.    | GitHub Action     | `.github/workflows/updateCitation.yml` |
| One computer updates `CITATION.cff` before local commits, using uv.   | `Git` hook        | `.git/hooks/pre-commit`                |
| A shared local hook is configured in the repository for contributors. | `pre-commit` hook | `.pre-commit-config.yaml`              |

## Option: GitHub Action

This is usually the most portable option for a GitHub-hosted repository. The workflow file is committed to the repository, so the update runs on GitHub after pushes and collaborators do not need `updateCitation` installed on their computers. GitHub's [Actions quickstart](https://docs.github.com/en/actions/get-started/quickstart) explains GitHub Actions; the workflow below is the `updateCitation`-specific part.

The workflow needs the URL of the GitHub repository, as `Repository` in `[project.urls]` in `pyproject.toml`. The URL must start with `https://github.com/`. Without the URL, `updateCitation` does not commit the updated file.

You do not need to create `CITATION.cff` first. If a citation file is not in the repository yet, `updateCitation` creates the file and commits it.

1. In the top level of your repository, create a folder named `.github`.
2. Inside `.github`, create a folder named `workflows`.
3. Inside `.github/workflows`, create a file named `updateCitation.yml`.
4. Paste this into `.github/workflows/updateCitation.yml`:

```yaml
name: Update CITATION.cff

on:
  push:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  updateCitation:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.13'
      - name: Run updateCitation
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: pipx run updateCitation
```

1. Commit the file and push it to GitHub.

If the default settings work for your project, you are done. You do not need a `[tool.updateCitation]` section in `pyproject.toml`.

This workflow also runs when you push a tag. That run does not commit the citation files, because a tag is not a branch.

## Option: Run Locally Before Pushing

Running locally means `updateCitation` runs on your computer before changes are sent to GitHub, GitLab, Codeberg, or another Git host. You can do this with a plain `Git` hook or with `pre-commit`.

A plain `Git` hook is local to one clone on one computer. The hook file lives inside `.git`, so it is not committed or shared with collaborators. The plain hook below uses [`uv tool`](https://docs.astral.sh/uv/guides/tools/), so you need [uv](https://docs.astral.sh/uv/) installed before using it. uv's own docs cover [uv installation](https://docs.astral.sh/uv/getting-started/installation/) and the details of managing tools with `uv tool`.

For a shared local setup, `pre-commit` is often the practical option. The `.pre-commit-config.yaml` file is committed to the repository, and each collaborator runs `pre-commit install` once after cloning. That makes `pre-commit` the local-hook option in this README that can be shared across users and across Git hosting services.

### Are you using `pre-commit`?

Look in the top directory of your repository.

- If there is a file named `.pre-commit-config.yaml`, your project is using `pre-commit`.
- If there is no `.pre-commit-config.yaml`, your project is probably not using `pre-commit` yet.
- You can also run `pre-commit --version` in a terminal. If it prints a version number, the `pre-commit` program is installed on your computer.

If your project already has `.pre-commit-config.yaml`, use the `pre-commit` instructions below. If not, the plain `Git` hook may be enough for one user on one machine.

### `Git` Hook

A `Git` hook runs when you commit. This file is local to your computer and is not uploaded to GitHub or another Git host.

1. Install `updateCitation` as a uv-managed tool:

```bash
uv tool install updateCitation
```

This installs `updateCitation` outside your project virtual environment. You do not need to add `updateCitation` to the repository's own dependencies for this plain Git hook.

1. In the top directory of your repository, find or create the hidden `.git/hooks` folder, and find or create a file named `pre-commit`.
2. Paste this into `.git/hooks/pre-commit`:

```bash
#!/usr/bin/env bash
set -euo pipefail

updateCitation
```

1. On macOS or Linux, make the file executable:

```bash
chmod +x .git/hooks/pre-commit
```

Now each `git commit` runs `updateCitation`. If `updateCitation` changes `CITATION.cff`, review the change, add the changed citation file or files with `git add`, and commit again.

### `pre-commit` Hook

Use this if your project already uses `pre-commit` or if you want a shared local hook that collaborators can install. The `pre-commit` documentation explains [repository-local hooks](https://pre-commit.com/#repository-local-hooks) and [`pre-commit install`](https://pre-commit.com/#pre-commit-install); the configuration below is the `updateCitation`-specific part.

1. In the top directory of your repository, create a file named `.pre-commit-config.yaml`.
2. Paste this into `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: updatecitation
        name: updateCitation
        entry: updateCitation
        language: python
        additional_dependencies:
          - updateCitation
        files: ^$
        pass_filenames: false
        always_run: true
```

This lets `pre-commit` install `updateCitation` in its own hook environment. It does not require `updateCitation` to be installed in the project's virtual environment.

1. Install the hook:

```bash
pre-commit install
```

Now each commit runs `updateCitation` through `pre-commit` before finalizing the commit.

### Non-GitHub Repositories

The local options are not tied to GitHub. A repository on GitLab, Codeberg, or another Git host does not need additional settings, because `updateCitation` reads GitHub releases only if the URL of the repository starts with `https://github.com/`. A package that is not published on PyPI does not need additional settings either, because `updateCitation` [asks PyPI](#the-link-to-pypi) before it adds a link.

To use only `pyproject.toml` and the existing citation file, turn off both sources:

```toml
[tool.updateCitation]
addGitHubRelease = false
addPyPIrelease = false
```

## What `updateCitation` writes

Each run collects values from these sources. `[project]` and `[project.urls]` are tables in `pyproject.toml`.

| Source                           | Fields in `CITATION.cff`                                    |
| -------------------------------- | ----------------------------------------------------------- |
| `name` in `[project]`            | `title`                                                     |
| `authors` in `[project]`         | `authors`                                                   |
| `maintainers` in `[project]`     | `contact`                                                   |
| `version` in `[project]`         | `version`                                                   |
| `keywords` in `[project]`        | `keywords`                                                  |
| `license` in `[project]`         | `license`                                                   |
| `Homepage` in `[project.urls]`   | `url`                                                       |
| `License` in `[project.urls]`    | `license-url`                                               |
| `Repository` in `[project.urls]` | `repository`                                                |
| Latest GitHub release            | `commit`, `date-released`, `identifiers`, `repository-code` |
| Release on PyPI                  | `repository-artifact`                                       |

If a source has a value, that value replaces the value in the citation file. If a source does not have a value, the value in the citation file stays. The exceptions are [the link to PyPI](#the-link-to-pypi) and the `commit` of [an earlier release](#a-version-that-is-newer-than-the-latest-github-release), which `updateCitation` can remove.

`license` in `[project]` can be a string, such as `"MIT"`, or a table with `text`, such as `{ text = "MIT" }`.

You write the other fields yourself, such as `abstract`, `doi`, `preferred-citation`, and `references`, and `updateCitation` keeps them. It also keeps fields that it does not know, such as a field from a future version of the Citation File Format. It does not keep YAML comments.

### Authors and contacts

`pyproject.toml` decides which people are in the citation file, but it can store only a name and an email address for each person. The [Citation File Format](https://citation-file-format.github.io/) has more fields, such as `orcid` and `affiliation`. To use them, add them to the person in the citation file. `updateCitation` keeps them while the person's name stays the same in both files.

`updateCitation` divides each name at the first space. The first part is `given-names`, and the rest is `family-names`. If the citation file divides the name in a different place, `updateCitation` does not recognize the person and does not keep the additional fields.

### A version that is newer than the latest GitHub release

If the version in `pyproject.toml` is newer than the latest GitHub release, `updateCitation` prepares the citation for the next release. It writes the current date and the URL that the next release will have if its tag is the version, such as `1.2.0`. It does not write `commit`, because the commit of the next release is not known yet. If `commit` in the citation file is the commit of the latest release, `updateCitation` removes it.

If the version in `pyproject.toml` is older than the latest GitHub release, the fields from the GitHub release do not change.

### The link to PyPI

`updateCitation` asks PyPI for the release that has the `name` and the `version` in `[project]`. Another project on PyPI can have the same name, so `updateCitation` adds the link only if the release on PyPI and `pyproject.toml` have at least one of these in common:

- The email address of an author or a maintainer.
- A URL in `[project.urls]`.

If PyPI does not have the release, or if nothing is in common, `updateCitation` removes an old link to PyPI from `repository-artifact`. It keeps a link to a different site, such as Zenodo. If PyPI does not answer, `updateCitation` gives a warning, and `repository-artifact` does not change.

After you publish a new version on PyPI, run `updateCitation` again to add the link.

To choose a different behavior, set [`addPyPIrelease`](#configuration-notes). If `classifiers` in `[project]` has `Private :: Do Not Upload`, `updateCitation` does not ask PyPI and never adds a link, even with `addPyPIrelease = true`.

### Missing or incorrect values

The project's `name` is the only value that `pyproject.toml` must have. If another value is missing from `pyproject.toml` and from the citation file, `updateCitation` writes the citation without it.

In these cases, `updateCitation` gives a warning and continues:

- It cannot use a value in `[project]`, such as `authors` that is not an array, or `license` that is a table with `file`. It ignores the value.
- It cannot use something in `[tool.updateCitation]`: a name that is not a setting, a value of the wrong type, or a URL target that it does not support. It ignores that part and uses the other settings.
- It cannot read the GitHub release, or PyPI does not answer. The fields from that source do not change.
- It cannot commit the citation files to GitHub. The files in the workflow run are updated, but the files in the repository are not.
- A citation file exists, but `updateCitation` cannot read it, for example because of its permissions. The file does not change.
- A citation file is not valid YAML, or does not contain fields. `updateCitation` replaces the whole file.
- An entry in `authors` or `contact` in the citation file is only text, without fields such as `given-names`. If `pyproject.toml` has values for the same field, `updateCitation` does not keep the entry.
- It cannot write a citation file. If there is a second citation file, `updateCitation` still writes that one.

## Validate `CITATION.cff`

`updateCitation` writes `CITATION.cff`, and [cffconvert](https://github.com/citation-file-format/cffconvert) validates it. `updateCitation` collects what each source says and writes it, even if the result is incomplete or does not follow the [Citation File Format](https://citation-file-format.github.io/). To find those problems, run `cffconvert`, the validator from the Citation File Format project, after `updateCitation`.

### Validate in the GitHub Action

This is the workflow from [Option: GitHub Action](#option-github-action) with one more step, which uses the [cffconvert GitHub Action](https://github.com/marketplace/actions/cffconvert):

```yaml
name: Update CITATION.cff

on:
  push:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  updateCitation:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.13'
      - name: Run updateCitation
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: pipx run updateCitation
      - name: Validate CITATION.cff
        uses: citation-file-format/cffconvert-github-action@2.0.0
        with:
          args: --validate
```

Keep both steps in the same job. GitHub does not start another workflow for [a commit that a workflow makes with `GITHUB_TOKEN`](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow), so a separate validation workflow would not check the commit from `updateCitation`.

If the file is not valid, the workflow run fails, and its log shows the problem. `updateCitation` has already committed the file by then. Correct the source of the value, such as `pyproject.toml`, and push again.

### Validate with `pre-commit`

Add the [cffconvert hook](https://github.com/citation-file-format/cffconvert#pre-commit-hook) after the `updateCitation` hook in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: updatecitation
        name: updateCitation
        entry: updateCitation
        language: python
        additional_dependencies:
          - updateCitation
        files: ^$
        pass_filenames: false
        always_run: true
  - repo: https://github.com/citation-file-format/cffconvert
    rev: 054bda51dbe278b3e86f27c890e3f3ac877d616c
    hooks:
      - id: validate-cff
```

The `cffconvert` hook runs when a commit includes `CITATION.cff`. If the file is not valid, the hook stops the commit.

### Validate from the command line

From the top directory of your repository:

```bash
uvx cffconvert --validate
```

## Manually running `updateCitation`

### Install `updateCitation` as a uv-managed tool

```bash
uv tool install updateCitation
```

### Install `updateCitation` with `pip`

From your project's virtual environment:

```bash
pip install updateCitation
```

### Install `updateCitation` with `uv`

Only for people who develop your project:

```bash
uv add --dev updateCitation
```

### When `updateCitation` is installed in your current Python environment

```bash
updateCitation
```

For Python code, the same workflow is available as:

```python
import updateCitation

updateCitation.here()
```

`here` reads `pyproject.toml` from the current working directory. To read a different file, pass its path, such as `updateCitation.here("path/to/pyproject.toml")`. This does not change the location of the citation files. Their paths are relative to `pathRepository`, which is the current working directory by default.

## pyproject.toml Configuration

No `updateCitation` configuration is required when you are happy with the defaults.

`updateCitation` reads standard project metadata from `[project]` in `pyproject.toml`. PyPA's guide explains [writing `pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/), and the PyPA specification explains why tool-specific settings belong under [the `[tool]` table](https://packaging.python.org/en/latest/specifications/pyproject-toml/#arbitrary-tool-configuration-the-tool-table). The most important `[project]` fields for `updateCitation` are:

```toml
[project]
name = "your-package-name"
version = "0.1.0"
authors = [{ name = "Ada Lovelace", email = "ada@invented.programming" }]
keywords = ["research-software", "citation"]
license = "MIT"
urls = { Homepage = "https://example.org", Repository = "https://github.com/example/project" }
```

To change `updateCitation` behavior, add `[tool.updateCitation]` to `pyproject.toml`. This example has the default values of some settings:

```toml
[tool.updateCitation]
filenameCitationDOTcff = "CITATION.cff"
pathFilenameCitationSSOT = "CITATION.cff"
addGitHubRelease = true
projectURLTargets = ["homepage", "license", "repository"]
gitCommitMessage = "Update citations [skip ci]"
gitUserName = "updateCitation"
gitAmendFromGitHubAction = true
```

These are the existing `[tool.updateCitation]` options:

| Setting                                | Type             | Default                                         | Purpose                                                                                                                                           |
| -------------------------------------- | ---------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `filenameCitationDOTcff`               | string           | `"CITATION.cff"`                                | Filename for the repository-root citation file.                                                                                                   |
| `pathFilenameCitationSSOT`             | string           | same path as the repository-root `CITATION.cff` | Authoritative source citation file. Use this if your editable citation file lives somewhere like `citations/CITATION.cff`.                        |
| `addGitHubRelease`                     | boolean          | `true`                                          | Add GitHub release metadata when available.                                                                                                       |
| `addPyPIrelease`                       | boolean          | not set                                         | Choose how to make the link to PyPI. See [Configuration Notes](#configuration-notes).                                                             |
| `projectURLTargets`                    | array of strings | `["homepage", "license", "repository"]`         | Choose which keys from `[project.urls]` are copied into `CITATION.cff`. Supported values are `homepage`, `license`, and `repository`.             |
| `gitCommitMessage`                     | string           | `"Update citations [skip ci]"`                  | Commit message for some commits from GitHub Actions. See [Configuration Notes](#configuration-notes).                                             |
| `gitUserName`                          | string           | `"updateCitation"`                              | Git username used for commits from GitHub Actions.                                                                                                |
| `gitUserEmail`                         | string           | empty string                                    | Git email used for commits. If omitted, `updateCitation` tries GitHub-derived noreply addresses first and then falls back to `action@github.com`. |
| `gitAmendFromGitHubAction`             | boolean          | `true`                                          | If `true`, `updateCitation` commits and pushes the updated citation file when running in GitHub Actions.                                          |
| `pathFilenameCitationDOTcffRepository` | string           | repository root `CITATION.cff` path             | Advanced full-path override for the repository-root citation file.                                                                                |
| `pathRepository`                       | string           | current working directory                       | Top directory of the repository. Relative paths to the citation files start here.                                                                 |
| `pathReferences`                       | string           | `citations/` under the repository root          | Accepted by the settings object, but not currently used by the main workflow.                                                                     |
| `GITHUB_TOKEN`                         | string or `null` | `null`                                          | GitHub API token. Prefer the `GITHUB_TOKEN` or `GH_TOKEN` environment variable instead of putting secrets in `pyproject.toml`.                    |

Do not set these internal fields in `[tool.updateCitation]`. `updateCitation` ignores them and gives a warning:

- `pathFilenamePackageSSOT`
- `tomlPackageData`

### Configuration Notes

- If `addPyPIrelease` is not set, `updateCitation` [asks PyPI](#the-link-to-pypi) before it adds a link. `addPyPIrelease = true` adds the link without asking, even if the release does not exist. `addPyPIrelease = false` does not change `repository-artifact`, so an existing link stays.
- `projectURLTargets` only maps `homepage`, `license`, and `repository`.
- If `pathFilenameCitationSSOT` is not the repository-root citation file, `updateCitation` reads both files and writes the same content to both. If a field is in both files, the value in `pathFilenameCitationSSOT` replaces the value in the repository-root file, so make your edits in `pathFilenameCitationSSOT`. To delete a field, delete it from both files.
- In GitHub Actions, the new commit message is the first line of the previous commit message, followed by `+ Update CITATION.cff [skip ci]`. `updateCitation` uses `gitCommitMessage` only if the previous commit message already contains `Update CITATION.cff`.

For example, a repository that keeps its editable citation file under `citations/` can use:

```toml
[tool.updateCitation]
pathFilenameCitationSSOT = "citations/CITATION.cff"
```

## Contributing

Contributions are welcome. Please feel free to submit pull requests.

To run the tests, install `updateCitation` in editable mode with the `testing` [dependency group](https://packaging.python.org/en/latest/specifications/dependency-groups/) (this needs `pip` 25.1 or newer), then run `pytest` from the repository root:

```bash
pip install -e . --group testing
pytest
```

## Design Goals

1. 100% Python.
2. Dynamic self-configuration whenever possible.
3. 100% of the `updateCitation` settings in `pyproject.toml`.
4. All settings for external services, such as GitHub and PyPI, use the configuration from those services instead of creating new configuration for `updateCitation`.
5. Highly extensible for current and future services.

<!-- === DO_NOT_EDIT: path-sync hunterhogan === -->
## My recovery

[![2011 August: Homeless since](https://img.shields.io/badge/2011_August-Homeless_since-blue?style=flat)](https://HunterThinks.com/support)
![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-blue.svg)

By law, authors retain their copyrights unless they grant exceptions. The Creative Commons Attribution-NonCommercial 4.0 International Deed outlines how you may use this work.

The restriction on commercial use (without a license) limits advantage-taking, unjust enrichment, and exploitation. You would be morally wrong if you were to enrich yourself by using this work while I am denied healthcare, housing, security of property, and the safety of my person.

To obtain and retain the right to use this work, you incur the cost of attributing the work to me. Your nominal cost might accrue as a benefit that mitigates my suffering or saves my life.
<!-- === OK_EDIT: path-sync hunterhogan === -->
