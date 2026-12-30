# Verify a skill release

A correct repository can still produce a stale catalog preview or an incomplete installation. Check those outcomes independently before announcing a release.

## Install with the skills CLI

```sh
npx skills add 3backup/verify-skill-release --skill verify-skill-release
```

Choose the target agent and project during installation. For a manual installation, use the folder below.

## Check installed files

Copy the [skill folder](skills/verify-skill-release) to an empty project's `.agents/skills/` directory, preserving the folder name. Open the project in Codex and try this prompt.

> Use $verify-skill-release to compare the tested skill with an installed copy. Work offline. Show what changed and which checks remain open.

For a quick file comparison, use Python 3.9 or later and pass two individual skill folders. Use a disposable project so unrelated installed skills stay untouched.

```sh
python3 skills/verify-skill-release/scripts/compare.py ./tested/example ./installed/example
python3 -B -m unittest discover -s tests
```

Exit codes are 0 for a match, 1 for differences and 2 for an incomplete check. Use two independent copies. A shared file, even under a different name through a hard link, makes the comparison incomplete. A successful comparison covers file names and bytes only. You still need to check the source revision, installation path, permissions, runtime behavior and catalog content. This tool never fetches a repository or executes the inspected files.

## Check a catalog preview

The included example uses fictional data. From the repository root, try the preview check with Python 3.9 or later.

```sh
cd skills/verify-skill-release
python3 scripts/preview.py examples/release.html examples/listing.html \
  --previous examples/prior.html --command-file examples/command.txt \
  --repo example/invoice-kit --skill review-invoice --expanded
```

Expected exit code **1**. The install command and both headings match. The listing tells readers to round each line item. The release says to round the final total. The checker identifies the earlier text as `matches_previous`. To try a passing check, copy `examples/release.html` to a separate file and pass that copy as the second argument. Omit `--expanded` for an unverified result with exit code **2**.

For real checks, supply independent HTML fragments containing just the rendered skill content, excluding metadata and page navigation. Expand the full listing first. Give the command as a separate one-line text file. The tool recognizes `npx skills add OWNER/REPO --skill SLUG` and the equivalent full HTTPS GitHub repository URL. Check other formats manually. Each file must be a regular UTF-8 file of at most 2,000,000 bytes.

This offline comparison covers headings and visible text grouped by section. It normalizes Unicode and whitespace. It cannot verify capture completeness, URL destinations, images, CSS visibility, code indentation, availability or the origin of the files. Inspect these separately. The tool never executes the command, interprets scripts or contacts the catalog.

## License

[MIT](LICENSE)
