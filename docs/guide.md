# Using PrinterPenguin

[Project page](../README.en.md) · [Nederlands](handleiding.md)

## Choose a language

PrinterPenguin starts in Dutch. Press **Ctrl+,** to open **Instellingen**. Choose **English** under
**Taal / Language** and click **Toepassen**. The language changes immediately without a new scan.
To switch back, open **Settings**, choose **Nederlands** and click **Apply**.

PrinterPenguin remembers your language for your account. Printer names and locations stay as configured.
Messages supplied by the printer itself may appear in a different language.

## Check a printer

- **Printers** lists device status, brand, model, IP address, ink or toner levels, web access and alerts.
  Click a column heading to sort. **Toner / ink** sorts by the lowest known percentage for each printer.
- Select a row in any tab to see the details. This also works in the printer name and **Web** columns.
  The details panel shows the location, serial number, counter and time of the last reading when available.
  Press **F8** to hide or show it.
- Click an empty area of the list or the filter bar to clear the selection on all three tabs.
  The selection stays empty across scans until you choose another row.
- Under **Open printer page** in the details panel, choose **HTTPS** or **HTTP** to open the management page.
  Only available protocols appear here and in the right-click menu. **Enter** and **Ctrl+O** use HTTPS when available.
- **Supplies** lists the type, colour, level and description of each item. *Present* means the printer reports
  some supply remaining without a number. *Unknown* means there is no usable reading.
- A **maintenance cartridge (MC)** collects waste ink. If a printer reports 10% used, PrinterPenguin shows
  **90% free**. Waste containers do not affect sorting by ink level.
- **Alerts** lists errors, warnings and information reported by the printer.
- **Auto scan** waits two minutes by default after each scan. A previously detected printer that stops
  responding stays in the list with its last readings and its web links disabled. Stopping a scan early
  leaves the status of the other printers intact.
- **Export** saves the filtered list as a CSV file in the selected language, including serial numbers and
  IP addresses. The inventory and network settings are kept in memory only for the current session.

| Shortcut | Action |
| --- | --- |
| F5 / Esc | Scan / stop scanning |
| Ctrl+R | Toggle auto scan |
| Ctrl+F | Focus the search box |
| Ctrl+1, 2 or 3 | Choose a tab |
| Enter or Ctrl+O | Open the selected printer page |
| F8 | Show or hide printer details |
| Ctrl+, | Open settings |
| Ctrl+Shift+S | Export to CSV |
| F1 | Show help |

## Network and discovery

Choose a Wi-Fi or Ethernet connection in the toolbar. Scanning starts automatically. Use PrinterPenguin
only on trusted networks you are authorised to manage. Discovery is limited to directly connected private
IPv4 and link-local networks. For networks larger than 4096 addresses the default is the local /24.
In **Settings** you can enter a single address or a subnet of up to 4096 addresses on the selected network.
Leave the range blank to use the default.

1. [mDNS](https://www.rfc-editor.org/rfc/rfc6762.html) on UDP 5353 looks for IPP, IPPS, LPD and data stream
   printer services. This step is skipped when checking a single address.
2. SNMP GET and GETNEXT on UDP 161 read the [Printer MIB](https://www.rfc-editor.org/rfc/rfc3805.html)
   and the [Host Resources MIB](https://www.rfc-editor.org/rfc/rfc2790.html) for names, supplies, counters,
   status and alerts.
3. [IPP](https://www.rfc-editor.org/rfc/rfc8011.html) on TCP 631 uses the advertised path or `/ipp/print`.
   IPP over TLS is supported. IPP can fill in readings missing from SNMP.
4. For recognised printers, HTTP HEAD requests check HTTPS on port 443 and HTTP on port 80 without
   following redirects or sending credentials. Local status checks accept self-signed certificates.
   Your browser performs its own certificate checks when you open a printer page.

The default is **SNMPv2c** with the read community `public`. You can choose SNMPv1, change the read
community or turn SNMP off. Both versions send the community in plain text. Use a read-only community.
The app does not save it to disk.

If a printer is missing, check its sleep mode, the network range, Wi-Fi client isolation and firewall
settings. Try scanning its address directly and check the SNMP settings. PrinterPenguin does not
support SNMPv3 or IPv6. A web server alone is insufficient to identify a printer.

## Demo and tests

Use `--demo` for fictional printers without network traffic. To run from the project directory on Linux,
see [Running from source](source.md). The tests use simulated printer responses and browser actions.

```sh
sh printerpenguin.sh --demo
QT_QPA_PLATFORM=offscreen python3 -B -m unittest discover -s tests -v
```
