# Reporting security concerns

Use the repository's **Security** tab and **Report a vulnerability** for private reports. Include a minimal reproduction using synthetic data and the affected version. Never post credentials, private code or agent session logs.

## Local behavior

The retrieval commands read local files and print selections. Content can include secrets, and anything the coding agent reads may be sent to its provider. Scope the root to trusted source directories. The scanner does not honor .gitignore. Explicit file reads may load a whole file into memory. Review generated agent instructions before adopting them.

Session receipts are optional. They store digests and timestamps in a local SQLite database. Use a unique session ID and refresh after context loss. Treat cached output as prior evidence, not proof that other files are unchanged.

The optional context-check wrapper runs the command you supply. Use it only for trusted tests. Benchmark scripts that download repositories or execute generated code belong in isolated environments without credentials.
