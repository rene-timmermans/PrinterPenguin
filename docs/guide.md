# Using PrintPenguin

[Project page](../README.en.md) · [Nederlands](handleiding.md)

## Choose a language

PrintPenguin starts in Dutch. Press **Ctrl+,** to open **Instellingen**. Choose **English** under
**Taal / Language** and click **Toepassen**. The language changes immediately without a new scan.
To switch back, open **Settings**, choose **Nederlands** and click **Apply**.

PrintPenguin remembers your language for your account. Printer names and locations stay as configured.
Messages supplied by the printer itself may appear in a different language.

## Find and select printers

Choose your network in the toolbar. After the first scan, press **F5** to scan again or **Esc** to stop. In KDE you can find PrintPenguin under **Office**.

- **Printers** lists device status, brand, model, IP address, ink or toner levels, web access and alerts.
  Click a column heading to sort. **Toner / ink** sorts by the lowest known percentage for each printer.
- Select a row in any tab to see the details. This also works in the printer name and **Web** columns.
  The details panel shows the location, serial number, counter and time of the last reading when available.
  Press **F8** to hide or show it.
- Columns adapt to the width of the window. In a narrow window less important columns such as **Web** and **Brand** disappear first.
  The details panel shows the same information. The columns return when you widen the window. A width you set yourself is kept during the session.
- Click an empty area of the list or the filter bar to clear the selection on all three tabs.
  The selection stays empty across scans until you choose another row.

## Printer details and management page

- The details panel has three sections: **Printer**, **Information** and **Supplies**. Click a title to collapse or expand that section. You can also use the **View** menu. PrintPenguin remembers your choice.
- If the window is too narrow for all open sections, one or more collapse automatically, so the text in the others stays fully readable. Click a collapsed title to give that section priority. The sections return by themselves in a wider window.
- Select **Properties…** to see trays, firmware, the print queue and support for colour and two-sided printing. This button appears when the printer reports additional details. An empty queue shows zero jobs. If the count is unknown the row is omitted.
- A tray showing **68 / 100 sheets** has 68 sheets left out of 100. **Present** means the printer detects paper without reporting the exact number.
- Under **Open printer page** in the details panel, choose **HTTPS** or **HTTP** to open the management page.
  Only available protocols appear here and in the right-click menu. **Enter** and **Ctrl+O** use HTTPS when available.

- Depending on the device, you may also see resolutions, print speed, paper sizes, finishing options, file formats, counters and scanner capabilities. These properties are included in the CSV export. See the [manufacturer overview in Dutch](https://github.com/rene-timmermans/PrintPenguin/blob/main/docs/printers.md) for data sources.

## Print a test page

Select a printer and click **Test page…** or press **Ctrl+P**. Check the logo, colour patches, grey steps, fine lines and text. The preview identifies the selected device. The final sheet includes the actual job settings, the driver and the protocol, such as IPP, RAW or LPD.

- **Print…** opens the system print dialog. Check the selected queue even if only one printer appears in the list. The sheet includes the destination, paper size, orientation, rendering resolution, colour mode, duplex setting and number of copies.
- **Print directly…** appears for compatible IPP printers accepting jobs. Load A4 paper and check the address before confirming. PrintPenguin sends a single PDF or a 300 dpi image for printers that need JPEG. The device controls the final print settings. IPPS requires a trusted certificate. IPP sends the document over the network without encryption.
- **Save PDF…** saves one A4 sheet, including the selected printer name and IP address. Demo mode only allows preview and PDF export.

A confirmation means the printer accepted the job. If in doubt, check the queue before resubmitting. PrintPenguin never automatically resends a job.

## Install a printer

Select a printer and click **Install printer…** or press **Ctrl+I**. The app fills in the name, location and connection.

- **Driverless via IPP** is recommended for printers that support it. Other printers need a driver. The app lists installed drivers that match the brand and model number. You can also choose a PPD file from the manufacturer.
- **No driver** passes data through unchanged. This only works with programs that produce the printer’s own language, such as label software. CUPS plans to remove this option in a later version.
- The system asks for an administrator password. PrintPenguin never sees it. An existing queue is never overwritten.
- On Windows the app copies the IP address and opens the Windows wizard for adding a printer. Choose a TCP/IP address there and paste it.

Linux needs CUPS and polkit. Use your system’s printer settings to remove a printer.

## Ink, toner and maintenance

- **Supplies** lists the type, colour, level and description of each item. *Present* means the printer reports
  some supply remaining without a number. *Unknown* means there is no usable reading.
- A **maintenance cartridge (MC)** collects waste ink. If a printer reports 10% used, PrintPenguin shows
  **90% free**. Waste containers do not affect sorting by ink level.

## Alerts and automatic scans

- **Alerts** lists errors, warnings and information reported by the printer.
- Double-click an alert or choose **Show details** in the right-click menu for an explanation. It tells you what the alert means,
  what you can do and which message the printer literally sent. **Explain…** in the details panel opens the same explanation.
- Some printers also send a message when nothing is wrong, such as ‘Non-alert’. That does not count as an alert.
- **Auto scan** waits two minutes by default after each scan. A previously detected printer that stops
  responding stays in the list with its last readings and its web links disabled. Stopping a scan early
  leaves the status of the other printers intact.

## Filter and export

Type a name, brand, location or IP address into the filter bar. Combine it with **With alerts**, **With errors** or **No response**. Clear the text and choose **All printers** to see every printer again.

- **Export** saves the filtered list as a CSV file in the selected language, including serial numbers and
  IP addresses. The inventory and network settings are kept in memory only for the current session.

## Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| F5 / Esc | Scan / stop scanning |
| Ctrl+R | Toggle auto scan |
| Ctrl+P | Preview, print or save a test page |
| Ctrl+I | Install the selected printer |
| Ctrl+F | Focus the search box |
| Ctrl+1, 2 or 3 | Choose a tab |
| Enter or Ctrl+O | Open the selected printer page |
| F8 | Show or hide printer details |
| Ctrl+, | Open settings |
| Ctrl+Shift+S | Export to CSV |
| F1 | Open the manual |

In the manual, use **Contents**, **Previous** and **Next** to navigate between topics. Press **Ctrl+F** to search the entire manual. **Enter** and **F3** select the next match, **Shift+F3** the previous one. You can keep the manual open alongside the printer list.

## Network and discovery

Choose a Wi-Fi or Ethernet connection in the toolbar. Scanning starts automatically. Turn off
**Scan at startup** in **Settings** if you want to choose a network first. Use PrintPenguin
only on trusted networks you are authorised to manage. Automatic discovery is limited to directly connected
private IPv4 and link-local networks. For networks larger than 4096 addresses the default is the local /24.
In **Settings** you can enter one or more addresses or subnets, separated by commas, up to 4096 addresses
in total. They may be on the selected network or in another private network (10.0.0.0/8, 172.16.0.0/12 or
192.168.0.0/16) behind a router. Bonjour does not cross a router, so routed ranges are checked with
SNMP, IPP and direct WSD requests. Leave the range blank to use the default.

When scanning a range, PrintPenguin also checks the printers from the system’s print queues: CUPS on Linux
and Standard TCP/IP printer ports on Windows. A printer behind a router that you already print to then shows
up in the same scan. Only private IPv4 addresses are used; host names are looked up in DNS. This step is
skipped when you enter single addresses only.

1. [mDNS](https://www.rfc-editor.org/rfc/rfc6762.html) on UDP 5353 looks for IPP, IPPS, LPD and data stream
   printer services. This step is skipped when checking a single address.
2. SNMP GET and GETNEXT on UDP 161 read the [Printer MIB](https://www.rfc-editor.org/rfc/rfc3805.html)
   and the [Host Resources MIB](https://www.rfc-editor.org/rfc/rfc2790.html) for names, supplies, counters,
   status and alerts.
3. [IPP](https://www.rfc-editor.org/rfc/rfc8011.html) on TCP 631 uses the advertised path or `/ipp/print`.
   If the path is missing, it also tries `/ipp/printer` and `/ipp`. IPP over TLS is supported. [Standard tray and supply data](https://ftp.pwg.org/pub/pwg/candidates/cs-ippnodriver20-20230301-5100.13.pdf) and [IPP counters](https://www.iana.org/assignments/ipp-registrations/ipp-registrations.xhtml) can fill gaps in SNMP readings.
4. For recognised printers, HTTP HEAD requests check HTTPS on port 443 and HTTP on port 80 without
   following redirects or sending credentials. Local status checks accept self-signed certificates.
   Your browser performs its own certificate checks when you open a printer page.

5. For network ranges, WSD printer discovery runs on UDP 3702 alongside Bonjour. Each address is also asked directly, which works when a firewall drops replies to multicast. For a WSD printer, WS-Print and WS-Scan provide status, supplies and capabilities. Only links that point to the printer itself are followed.
6. For recognised printers, PrintPenguin reads eSCL scanner capabilities without scanning a document. SNMP also reads the [ENTITY MIB](https://www.rfc-editor.org/rfc/rfc6933.html) and manufacturer-specific data. Bonjour may indicate ports 80, 443 or 8631 instead of the default IPP port 631.

## Read community and missing printers

The read community is the access code for reading printer data over SNMP. The field masks the characters. You do not need the printer administrator password.

The default is **SNMPv2c** with the read community `public`. You can choose SNMPv1, change the read
community or turn SNMP off. Both versions send the community in plain text. Use a read-only community.
The app does not save it to disk.

If a printer is missing, check its sleep mode, the network range, Wi-Fi client isolation and firewall
settings. Try scanning its address directly and check the SNMP settings. PrintPenguin does not
support SNMPv3 or IPv6. A web server alone is insufficient to identify a printer.

## Demo and tests

Use `--demo` for fictional printers without network traffic. To run from the project directory on Linux,
see [Running from source](source.md). The tests use simulated printer responses and browser actions.

```sh
sh printpenguin.sh --demo
QT_QPA_PLATFORM=offscreen python3 -B -m unittest discover -s tests -v
```
