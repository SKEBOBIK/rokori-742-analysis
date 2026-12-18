# Rokori Companion for Windows

This independent .NET 8 desktop front end relies on an installed Rokori client.
Build with `dotnet build RokoriCompanion.csproj -c Release` on Windows.
Run `bin\Release\net8.0-windows\RokoriCompanion.exe`.

Sign in on the Rokori website in your default browser. Enter a numeric place
ID or leave it empty for the catalog. Press Play on the website to hand the
session to the registered Rokori client. The companion receives no credentials.

The update button downloads the Windows installer from setup.rokori.com,
checks the pinned SHA-256 and asks before starting it. The installer controls
version selection and installation. If the installer changes, use the download
page button. The current build leaves the approved installer in a temporary
directory. There is no background update service.

Run with `--check` to construct the form, test URL handling, check for a local
protocol handler and verify the installer download without executing it.
Exit codes 1 and 2 indicate routing errors, 3 a missing handler and 4 a
download or digest failure. The check passed on the development machine.
Interactive login, gameplay and actual installation remain untested.
