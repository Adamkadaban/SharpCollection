# SharpCollection

Automatically build C# binaries using GitHub Actions.

`config.yaml` lists public C# security tools, each pinned to an exact upstream commit. This repository contains no tool source: every build fetches it from the upstream repository. Use the resulting binaries only on systems you are authorized to test.

## Tools

| Tool | Pinned commit | Target framework |
| --- | --- | --- |
| [Rubeus](https://github.com/GhostPack/Rubeus) | [`74215f6`](https://github.com/GhostPack/Rubeus/commit/74215f68ea70bd6a66c008da91bf5fe21d20b154) | .NET Framework 4.0 |
| [Seatbelt](https://github.com/GhostPack/Seatbelt) | [`392171d`](https://github.com/GhostPack/Seatbelt/commit/392171df84472591d4eae7ebd5b1cdc96ba91377) | .NET Framework 3.5 |
| [SharpUp](https://github.com/GhostPack/SharpUp) | [`8a75791`](https://github.com/GhostPack/SharpUp/commit/8a7579174ed447181835cb82bf2ec0279e9110d0) | .NET Framework 3.5 |

## How it works

The [workflow](.github/workflows/build.yaml) runs on pull requests, pushes to `main`, and manual dispatch:

1. Validate `config.yaml`, run the tests, and generate a build matrix.
2. For each tool, fetch the pinned commit, download and validate any .NET Framework 3.5 or 4.0 reference assemblies it needs, and build it with MSBuild on a Windows runner.
3. Upload the matched files as a workflow artifact, with a `manifest.json` (source repository, commit, sizes, and hashes) and a `SHA256SUMS`.

## Local use

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 or later; CI uses 3.12.

```sh
# Validate the configuration
uv run --no-project --with-requirements requirements.txt python scripts/build.py validate

# Run the tests
uv run --no-project --with-requirements requirements.txt python -m unittest discover -s tests
```

To build a tool on Windows, with `git` and `msbuild` on `PATH`:

```sh
uv run --no-project --with-requirements requirements.txt python scripts/build.py build Seatbelt --output artifacts
```

The output goes to `artifacts/Seatbelt/`. Builds run upstream code, so review it first.

`scripts/build.py` automatically downloads and validates the .NET Framework 3.5 and 4.0 reference assemblies that the cataloged tools need, using pinned versions of official Microsoft packages. Tools that target other framework versions may need a locally installed targeting pack.

## Adding a tool

1. Review the upstream source and license, then choose a commit. Branches, tags, and short SHAs are rejected. To get the latest commit on the default branch:

   ```sh
   gh api repos/OWNER/REPO/commits/HEAD --jq .sha
   ```

2. Read the solution and project files at that commit to find the solution path, configuration, platform, and output path.
3. Add an entry to `config.yaml`:

   ```yaml
   - name: ToolName
     repository: https://github.com/OWNER/REPO
     ref: 0123456789abcdef0123456789abcdef01234567
     solution: ToolName.sln
     configuration: Release
     platform: Any CPU
     restore: true
     artifacts:
       - ToolName/bin/Release/ToolName.exe
   ```

   Paths and artifact globs are relative to the upstream repository root, and each glob must match at least one file.

4. Add the tool to the table above, run `validate`, and open a pull request.

To update a tool, review the upstream changes, then change its `ref` and the table.

## Limitations

- Hashes identify the files a build produced. They do not prove that the build is reproducible or that the source is safe.
- Nothing is published to GitHub Releases yet. Workflow artifacts expire according to the repository's retention settings.
- Pins do not update automatically.
- Windows builds have not yet been run from this checkout, so the build steps and artifact paths are not yet confirmed end to end.
