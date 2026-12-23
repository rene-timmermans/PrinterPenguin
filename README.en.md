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
- Discover printers over Wi-Fi or Ethernet using Bonjour, WSD, SNMP and IPP. You don’t need to install them on your computer first.
- Choose a network, one or more subnets or single IP addresses, also behind a router. Printers from the system’s print queues are included automatically. Refresh automatically or press **F5** for a new scan.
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
- Open **Properties…** for tray levels, firmware, queue status, duplex and scanner capabilities. Available data varies [by make and model](docs/printers.md).
- Press **Ctrl+P** to preview a [test page](docs/test-page.png) with the logo, job details, colour patches and line patterns. Print via the system or directly over IPP, or save a PDF.
- Install a printer you found with **Ctrl+I**. Linux uses IPP without a driver or a matching driver. On Windows the system’s own wizard opens.
- Press **F1** for a [searchable manual](docs/manual.png) with a table of contents and previous and next buttons.

The [user guide](docs/guide.md) covers keyboard shortcuts, SNMP settings and data from the
[Printer MIB (RFC 3805)](https://www.rfc-editor.org/rfc/rfc3805.html).

## Installation

Download the package for your system from the latest [release](https://github.com/rene-timmermans/PrinterPenguin/releases/latest).

**Linux** — Download the package for your distribution and run the install command in the download folder.
Your package manager installs Python, Qt and the other dependencies. Start PrinterPenguin from **Office**
in the KDE application menu or run `printerpenguin`.

| Distribution | Download 0.6.2 | Install | Uninstall |
| --- | --- | --- | --- |
| Arch Linux | [Arch package](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-1-any.pkg.tar.zst) | `sudo pacman -U ./printerpenguin-0.6.2-1-any.pkg.tar.zst` | `sudo pacman -R printerpenguin` |
| Debian 13 and Ubuntu 26.04 | [DEB](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin_0.6.2-1_all.deb) | `sudo apt install ./printerpenguin_0.6.2-1_all.deb` | `sudo apt remove printerpenguin` |
| Fedora | [RPM](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-1.noarch.rpm) | `sudo dnf install ./printerpenguin-0.6.2-1.noarch.rpm` | `sudo dnf remove printerpenguin` |

Ubuntu requires the *universe* repository. You can also [run from source](docs/source.md).

**Windows 10 and 11 (64-bit)** — Run the [installer](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-windows-x64-setup.exe).
It installs for your account by default. Uninstall from **Settings → Apps**.
For a portable copy, extract the entire [ZIP file](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-windows-x64.zip)
and open `PrinterPenguin.exe`. Both downloads include Python and Qt. The Windows files are unsigned.

Use `--demo` to try the app with fictional printers and no network traffic.

PrinterPenguin scans the local IPv4 network at startup. Use it on a trusted network you are authorised to manage. You can turn off scanning at startup in **Settings**.
Printers that don’t respond to Bonjour, WSD, SNMP or IPP may be missing. Check the network range, SNMP version and
read community in **Settings**.

## What’s new

**[0.6.2](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.2)** The test page also shows the driver and protocol used.

**[0.6.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.1)** A scan continues when one device sends an unexpected reply. You can turn off scanning at startup.

**[0.6.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.0)** Install a printer you found with the **Install printer…** button. Linux uses IPP without a driver or a matching driver. On Windows the system’s own wizard opens.

**[0.5.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.5.1)** The printer details show more information and no empty rows. TSC label printers also show their network name, distance printed, label size and print settings.

**[0.5.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.5.0)** See many more properties, including those of label printers and printers that only support WSD. New details include the MAC address, uptime, print speed and scanner status.

**[0.4.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.4.0)** Scan printers behind a router and enter several ranges separated by commas. Printers from the system’s print queues are included automatically.

**[0.3.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.3.0)** Support for more printers. Inspect additional properties, print a test page and search the built-in manual. **Open printer page** now lines up with the model and status.

**[0.2.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.1)** You can clear the selection even with a single printer.
The web buttons now have their own heading in the details panel. Black ink stays black in dark mode.
In KDE, look for PrinterPenguin under **Office**.

**[0.2.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.0)** Select a row to see printer details without opening your browser.
Switch between English and Dutch in **Settings**. PrinterPenguin remembers your choice.

**[0.1.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.1)** Support for more printers.
Printer details also show how much space is left in the maintenance cartridge (MC).

**[0.1.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.0)** The first version brings printers, supplies and alerts together in one window.
Open a printer’s management page from the list or save the overview as CSV.

## License

PrinterPenguin is free software under the [GNU General Public License v3.0 or later](LICENSE).
