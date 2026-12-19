# PrinterPenguin

[Nederlands](README.md) · **English**

<img src="icons/256-apps-com.infodatek.printerpenguin.png" width="64" alt="PrinterPenguin icon">

Which printer still has enough toner? Where is the paper jam? PrinterPenguin shows printers on your local
network side by side. Select a row to see the printer’s details.

**Switch to English** by pressing **Ctrl+,** to open **Instellingen**. Choose **English** under
**Taal / Language** and click **Toepassen**. The app remembers your choice.

![PrinterPenguin showing the status and ink levels of seven fictional network printers](docs/overview.png)

[Supplies](docs/supplies.png) · [Alerts](docs/alerts.png) · [Settings](docs/settings.png) · [About PrinterPenguin](docs/about.png)

## What it does

**Find printers**
- Discover printers over Wi-Fi or Ethernet using Bonjour, SNMP and IPP. You don’t need to install them on your computer first.
- Choose a network, a smaller subnet or one IP address. Refresh automatically or press **F5** for a new scan.
- Check the make, model, IP address, location, serial number and print count when the printer reports them.

**Ink, toner and alerts**
- See the remaining supply of each colour. Click **Toner / ink** to sort printers by their lowest known percentage.
- Check other supplies, including drum life and free space in a waste container.
- Filter by warnings, errors or printers that stopped responding. See when each printer last responded.

**Manage printers**
- Click any column to select a printer. Press **F8** to show or hide the details panel.
- Click an empty area of the list or the filter bar to clear the selection on all three tabs.
- In the details panel, choose **HTTPS** or **HTTP** under **Open printer page** to open the management page in your browser.
- Search by name, brand, location or IP address and export the filtered list to CSV.

The [user guide](docs/guide.md) covers keyboard shortcuts, SNMP settings and data from the
[Printer MIB (RFC 3805)](https://www.rfc-editor.org/rfc/rfc3805.html).

## Installation

**Linux** — Download the package for your distribution and run the install command in the download folder.
Your package manager installs Python, Qt and the other dependencies. Start PrinterPenguin from **Office**
in the KDE application menu or run `printerpenguin`.

| Distribution | Download 0.2.1 | Install | Uninstall |
| --- | --- | --- | --- |
| Arch Linux | [Arch package](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.2.1/printerpenguin-0.2.1-1-any.pkg.tar.zst) | `sudo pacman -U ./printerpenguin-0.2.1-1-any.pkg.tar.zst` | `sudo pacman -R printerpenguin` |
| Debian 13 and Ubuntu 26.04 | [DEB](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.2.1/printerpenguin_0.2.1-1_all.deb) | `sudo apt install ./printerpenguin_0.2.1-1_all.deb` | `sudo apt remove printerpenguin` |
| Fedora | [RPM](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.2.1/printerpenguin-0.2.1-1.noarch.rpm) | `sudo dnf install ./printerpenguin-0.2.1-1.noarch.rpm` | `sudo dnf remove printerpenguin` |

Ubuntu requires the *universe* repository. You can also [run from source](docs/source.md).

**Windows 10 and 11 (64-bit)** — Run the [installer](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.2.1/printerpenguin-0.2.1-windows-x64-setup.exe).
It installs for your account by default. Uninstall from **Settings → Apps**.
For a portable copy, extract the entire [ZIP file](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.2.1/printerpenguin-0.2.1-windows-x64.zip)
and open `PrinterPenguin.exe`. Both downloads include Python and Qt. The Windows files are unsigned.

Use `--demo` to try the app with fictional printers and no network traffic.

PrinterPenguin scans the local IPv4 network at startup. Use it on a trusted network you are authorised to manage.
Printers that don’t respond to Bonjour, SNMP or IPP may be missing. Check the network range, SNMP version and
read community in **Settings**.

## What’s new

**[0.2.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.1)** You can clear the selection even with a single printer.
The web buttons now have their own heading in the details panel. Black ink stays black in dark mode.
In KDE, look for PrinterPenguin under **Office**.

**[0.2.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.0)** Select a row to see printer details without opening your browser.
Switch between English and Dutch in **Settings**. PrinterPenguin remembers your choice.

**[0.1.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.1)** PrinterPenguin now reads the status and all six ink levels of the Canon PIXMA G650.
Printer details also show how much space is left in the maintenance cartridge (MC).

**[0.1.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.0)** The first version brings printers, supplies and alerts together in one window.
Open a printer’s management page from the list or save the overview as CSV.

## License

PrinterPenguin is free software under the [GNU General Public License v3.0 or later](LICENSE).
