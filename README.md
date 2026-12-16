# GPResult
---
The **documentation** can be found at this [link](https://alt-domain.altlinux.team/gpresult).

---

The program is designed to display applied user and machine policies in ALT Linux OS.

GPResult retrieves the applied policies from the `alterator-backend-gpresult` D-Bus service via [`libalterator-glib`](https://altlinux.space/alterator/libalterator-glib). The policies themselves are applied by [`gpupdate`](https://github.com/altlinux/gpupdate), which writes the GPO/GPT settings that the backend then reads.

---
## Required packages
The package is based on the [Sisyphus](https://packages.altlinux.org/ru/sisyphus/) repository.

The `gpresult` package depends on the following packages:

```bash
rpm-build-python3
gettext-tools
python3-module-distro
libalterator-glib
```
---
## Summary
GPResult is a console utility. Help on available options can be obtained with the command `gpresult --help`.

The project supports **Russian** and **English** languages. The system language is used by default.

The current user is determined by the process's real UID. A normal
`sudo gpresult` therefore queries root's policies. A user without policies
has an empty user section; machine policies are still available. `--user`
and `--machine` restrict the report to the corresponding scope.

Use `gpresult --username alice` to show Alice's policies alongside machine
policies, or `gpresult -u --username alice` to show only Alice's policies.
The order of these options does not matter. `--username` cannot be combined
with `--machine`. If a local lookup fails to find the requested account,
`gpresult` exits with status 1 without generating a report.

Use `--previous` (`-p`) to show previous values alongside current ones. Verbose
and HTML reports include previous preference attributes when the backend and
library provide them. Raw output remains limited to policy keys.

This client requires the `GPResultManager` API from libalterator-glib commit
`f108d1d` or later, including the matching `Alterator-1.0.typelib`. Older
library builds also use version `0.1.7`, so that version number alone does
not identify a compatible build.

## Remote reports

Use `--remote USER@HOST` with an SSH login and a host name, address or SSH
alias. The login is also the default user for the report. Use `--username`
to select another user without changing the SSH login.

```bash
gpresult --remote admin@client01 -m
gpresult --remote alice@client01 -u -p
gpresult --remote admin@client01 --username alice -H report.html
```

The local session needs `alterator-module-remote` with the two-argument
`Connect` method and a matching libalterator-glib. Configure SSH access
and verify the host key beforehand. The remote computer needs the
`gpresult1` backend on the system bus, `systemd-stdio-bridge` and
`remote-polkit-agent`.

The remote backend lists users with stored policy data. Use the spelling
of the account name on that machine. If an explicit `--username` has no
entry, `gpresult` prints a warning. A user-only report exits with status 1.
A combined report still shows machine policies. Remote reports show the
supplied host and omit local OS and profile details. HTML files are saved locally.

## HTML reports

Save a report with `gpresult --html report.html` (or `gpresult -H report.html`)
and open the file in a web browser. The `.html` extension is added
automatically if omitted.

## Development checks

Run tests against the library and typelib from the same build:

```bash
GI_TYPELIB_PATH=/path/to/libalterator-glib/build \
LD_LIBRARY_PATH=/path/to/libalterator-glib/build/src \
python3 -m unittest discover -s tests -v

ruff check .
ruff format --check --diff
```

Tests requiring the new typelib are explicitly skipped when it is unavailable.

---
## TODO
> Add error handling

> Get away from using getpwnam

> Which groups the user is a member of

> ...
