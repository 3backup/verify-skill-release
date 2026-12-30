# Contributor checks

- Inspect the working tree, including staged and untracked files. Fetch the confirmed GitHub source and compare the local commit and divergence against the intended release branch. Preserve existing edits.
- Keep examples fictional. Review every distributed file, including metadata and hidden files, before release. Do not include private paths, credentials, real user records or copied session material.
- Run the documented examples from a clean copy. Check a successful case, a failure and an uncertain result. Verify the release tag on GitHub, then independently compare downloaded files with the reviewed files. Check installations and rendered catalog pages separately when applicable.
- This project has no hosted application or database. If that changes, require release checks that stop when the GitHub commit, deployed application or database identity and version cannot be confirmed. Compare local and production schemas, migration histories, required objects, reference data and configuration before any database write. Preserve business data. Require explicit permission and a recovery plan for destructive operations.
