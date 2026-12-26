# PrintPenguin

[Nederlands](README.md) · **English**

<img src="icons/256-apps-com.infodatek.printpenguin.png" width="64" alt="PrintPenguin icon">

Which printer still has enough toner? Where is the paper jam? PrintPenguin shows printers on your local
network side by side. Select a row to see the printer’s details.

**Switch to English** by pressing **Ctrl+,** to open **Instellingen**. Choose **English** under
**Taal / Language** and click **Toepassen**. The app remembers your choice.

![PrintPenguin showing the status and ink levels of seven fictional network printers](docs/overview.png)

[Install a printer](docs/install-printer.png) · [Six ink colours](docs/six-colours.png) ·
[Alerts](docs/alerts.png) · [Alert details](docs/alert-details.png) ·
[Supplies](docs/supplies.png) · [Settings](docs/settings.png) · [About PrintPenguin](docs/about.png)

## What it does

**Find printers**
- Discover printers over Wi-Fi or Ethernet using Bonjour, WSD, SNMP and IPP. You don’t need to install them on your computer first.
- Choose a network, one or more subnets or single IP addresses, also behind a router. Printers from the system’s print queues are included automatically. Refresh automatically or press **F5** for a new scan.
- Check the make, model, IP address, location, serial number and print count when the printer reports them.

**Ink, toner and alerts**
- See the remaining supply of each colour. Click **Toner / ink** to sort printers by their lowest known percentage.
- Check other supplies, including drum life and free space in a waste container.
- Double-click an alert to read what it means and what you can do.
- Show only [printers with alerts](docs/with-alerts.png) or printers that stopped responding. See when each printer last responded.

**Manage printers**
- Click any column to select a printer. Press **F8** to show or hide the details panel.
- Collapse or expand the sections of the details panel. In a narrow window the app picks what fits, so the text stays readable.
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

### Linux

Download the package for your distribution from the latest [release](https://github.com/rene-timmermans/PrintPenguin/releases/latest). Run the installation
command in your downloads folder and replace `<version>` with the version number on the package.
Your package manager installs Python, Qt and the other dependencies. Start PrintPenguin from **Office**
in the KDE application menu or run `printpenguin`.

| Distribution | Install | Uninstall |
|---|---|---|
| Arch Linux | `sudo pacman -U ./printpenguin-<version>-1-any.pkg.tar.zst` | `sudo pacman -R printpenguin` |
| Debian 13 and Ubuntu 26.04 | `sudo apt install ./printpenguin_<version>-1_all.deb` | `sudo apt remove printpenguin` |
| Fedora | `sudo dnf install ./printpenguin-<version>-1.noarch.rpm` | `sudo dnf remove printpenguin` |

Ubuntu requires the *universe* repository. You can also [run from source](docs/source.md).

### Windows 10 and 11

Download `printpenguin-<version>-windows-x64-setup.exe` for 64-bit Windows from the latest [release](https://github.com/rene-timmermans/PrintPenguin/releases/latest) and run it.
It installs for your account by default. Uninstall from **Settings → Apps**.
For a portable copy, extract all of `printpenguin-<version>-windows-x64.zip`
and open `PrintPenguin.exe`. Both downloads include Python and Qt. The Windows files are unsigned.

### First start

Use `--demo` to try the app with fictional printers and no network traffic.

PrintPenguin scans the local IPv4 network at startup. Use it on a trusted network you are authorised to manage. You can turn off scanning at startup in **Settings**.
Printers that don’t respond to Bonjour, WSD, SNMP or IPP may be missing. Check the network range, SNMP version and
read community in **Settings**.

## Language

PrintPenguin is available in Dutch and English and starts in Dutch. Choose another language through
**Settings → Language / Taal** and click **Apply**.

## What's new

**[0.7.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.7.0)** PrinterPenguin is now called PrintPenguin. The details panel has collapsible sections, the layout adapts to narrow windows and every alert explains what it means.

**[0.6.2](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.2)** The test page also shows the driver and protocol used.

**[0.6.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.1)** A scan continues when one device sends an unexpected reply. You can turn off scanning at startup.

**[0.6.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.0)** Install a printer you found with the **Install printer…** button. Linux uses IPP without a driver or a matching driver. On Windows the system’s own wizard opens.

**[0.5.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.5.1)** The printer details show more information and no empty rows. TSC label printers also show their network name, distance printed, label size and print settings.

All versions are listed under [releases](https://github.com/rene-timmermans/PrintPenguin/releases).

## License

PrintPenguin is free software under the [GNU General Public License v3.0 or later](LICENSE).

---

[Explore all apps and downloads on OddWare](https://oddware.homelinux.com/)
