# PrinterPenguin

**Nederlands** · [English](README.en.md)

<img src="icons/256-apps-com.infodatek.printerpenguin.png" width="64" alt="PrinterPenguin-icoon">

Welke printer heeft nog genoeg toner? Waar zit het papier vast? PrinterPenguin laat de printers op je lokale netwerk
naast elkaar zien. Klik op een rij om de details van die printer te bekijken.

![PrinterPenguin met de status en inktstanden van zeven fictieve netwerkprinters](docs/overzicht.png)

[Verbruiksartikelen](docs/verbruiksartikelen.png) · [Meldingen](docs/meldingen.png) · [Instellingen](docs/instellingen.png) · [Over PrinterPenguin](docs/over-printerpenguin.png)

## Wat het kan

**Printers vinden**
- Zoek via wifi of ethernet naar printers met Bonjour, WSD, SNMP en IPP. Je hoeft ze vooraf niet op je computer te installeren.
- Kies een netwerk, een of meer subnetten of losse IP-adressen, ook achter een router. Printers uit de printerwachtrijen van het systeem komen automatisch mee. Laat de lijst automatisch verversen of scan opnieuw met **F5**.
- Bekijk merk, model, IP-adres, locatie, serienummer en tellerstand voor zover de printer die doorgeeft.

**Inkt, toner en meldingen**
- Bekijk de voorraad per kleur. Klik op de kolom **Toner / inkt** om te sorteren op het laagste bekende percentage per printer.
- Controleer ook andere verbruiksartikelen, zoals de drum en de vrije ruimte in een opvangbak.
- Filter op storingen, waarschuwingen of printers die niet meer reageren. Je ziet wanneer zo’n printer voor het laatst bereikbaar was.

**Printerbeheer**
- Klik in een willekeurige kolom om een printer te selecteren. Met **F8** toon of verberg je het detailpaneel.
- Klik op een lege plek in de lijst of in de filterbalk om de selectie op alle drie de tabbladen op te heffen.
- Kies in de printerdetails onder **Printerpagina openen** voor **HTTPS** of **HTTP** om de beheerpagina in je browser te openen.
- Zoek op naam, merk, locatie of IP-adres en exporteer het gefilterde overzicht naar CSV.
- Bekijk bij **Eigenschappen…** de papierladen, firmware, wachtrij, dubbelzijdige afdrukmogelijkheden en scannerfuncties. Welke gegevens je ziet, verschilt [per merk en model](docs/printers.md).
- Open met **Ctrl+P** een [testpagina](docs/testpagina.png) met logo, opdrachtgegevens en kleur- en lijnproeven. Druk af via het systeem of rechtstreeks met IPP, of sla de pagina op als PDF.
- Installeer een gevonden printer met **Ctrl+I**. Op Linux kan dat via IPP zonder driver of met een passende driver. Op Windows opent het venster van Windows zelf.
- Open met **F1** de [doorzoekbare handleiding](docs/handleiding.png) met inhoudsopgave en knoppen voor het vorige en volgende onderwerp.

De [handleiding](docs/handleiding.md) beschrijft de sneltoetsen, SNMP-instellingen en de gegevens uit de
[Printer-MIB (RFC 3805)](https://www.rfc-editor.org/rfc/rfc3805.html).

## Installeren

Download het pakket voor jouw systeem bij de nieuwste [release](https://github.com/rene-timmermans/PrinterPenguin/releases/latest).

**Linux** — Download het pakket voor jouw distributie en voer het installatiecommando uit in de downloadmap.
De pakketbeheerder installeert Python, Qt en de andere benodigde onderdelen. Start PrinterPenguin daarna via
**Kantoor** in het KDE-toepassingenmenu of met `printerpenguin`.

| Distributie | Download 0.6.2 | Installeren | Verwijderen |
| --- | --- | --- | --- |
| Arch Linux | [Arch-pakket](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-1-any.pkg.tar.zst) | `sudo pacman -U ./printerpenguin-0.6.2-1-any.pkg.tar.zst` | `sudo pacman -R printerpenguin` |
| Debian 13 en Ubuntu 26.04 | [DEB](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin_0.6.2-1_all.deb) | `sudo apt install ./printerpenguin_0.6.2-1_all.deb` | `sudo apt remove printerpenguin` |
| Fedora | [RPM](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-1.noarch.rpm) | `sudo dnf install ./printerpenguin-0.6.2-1.noarch.rpm` | `sudo dnf remove printerpenguin` |

Op Ubuntu is de pakketbron *universe* nodig. Je kunt PrinterPenguin ook
[vanuit de broncode starten](docs/broncode.md).

**Windows 10 en 11 (64-bit)** — Start het [installatieprogramma](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-windows-x64-setup.exe).
Standaard installeer je PrinterPenguin voor je eigen account. Verwijderen kan via **Instellingen → Apps**.
Voor gebruik zonder installatie pak je de [draagbare ZIP](https://github.com/rene-timmermans/PrinterPenguin/releases/download/v0.6.2/printerpenguin-0.6.2-windows-x64.zip)
volledig uit en open je `PrinterPenguin.exe`. Python en Qt zijn inbegrepen. De Windows-bestanden zijn niet digitaal ondertekend.

De app start in het Nederlands. Kies via **Instellingen → Taal / Language** een taal en klik op **Toepassen**.
Gebruik `--demo` om de app te bekijken met fictieve printers, zonder netwerkverkeer.

Bij het starten scant de app het lokale IPv4-netwerk. Gebruik de app op een vertrouwd netwerk dat je mag beheren. Bij **Instellingen** kun je het scannen bij het starten uitzetten.
Printers die niet antwoorden op Bonjour, WSD, SNMP of IPP kunnen ontbreken. Kijk dan bij **Instellingen** en controleer
het netwerkbereik, de SNMP-versie en de leescommunity.

## Wat er nieuw is

**[0.6.2](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.2)** De testpagina toont ook de gebruikte driver en het protocol.

**[0.6.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.1)** Een scan loopt door als één apparaat een onverwacht antwoord geeft. Scannen bij het starten kun je uitzetten.

**[0.6.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.6.0)** Installeer een gevonden printer met de knop **Printer installeren…**. Op Linux kan dat via IPP zonder driver of met een passende driver. Op Windows opent het venster van Windows zelf.

**[0.5.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.5.1)** De printerdetails tonen meer gegevens en geen lege regels. Van TSC-labelprinters zie je ook de netwerknaam, de afgelegde afstand, het labelformaat en de afdrukinstellingen.

**[0.5.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.5.0)** Bekijk veel meer eigenschappen, ook van labelprinters en printers die alleen WSD ondersteunen. Nieuw zijn onder meer het MAC-adres, de tijd sinds opstarten, de afdruksnelheid en de scannerstatus.

**[0.4.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.4.0)** Scan ook printers achter een router en vul meerdere bereiken in, gescheiden door een komma. Printers uit de printerwachtrijen van het systeem komen automatisch mee.

**[0.3.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.3.0)** Ondersteuning voor meer printers. Bekijk de extra eigenschappen, druk een testpagina af en doorzoek de ingebouwde handleiding. De tekst **Printerpagina openen** staat links uitgelijnd met het model en de status.

**[0.2.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.1)** Ook met één printer kun je de selectie opheffen.
De knoppen voor de printerpagina staan onder een eigen kop in de printerdetails.
De zwarte inktbalk is nu ook in het donkere thema zwart. In KDE vind je PrinterPenguin onder **Kantoor**.

**[0.2.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.2.0)** Selecteer een rij om de printerdetails te bekijken. De browser blijft dicht.
Via **Instellingen** wissel je direct tussen Nederlands en Engels. PrinterPenguin onthoudt je taalkeuze.

**[0.1.1](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.1)** Ondersteuning voor meer printers.
Bij de printerdetails zie je ook hoeveel ruimte de onderhoudscartridge (MC) nog heeft.

**[0.1.0](https://github.com/rene-timmermans/PrinterPenguin/releases/tag/v0.1.0)** De eerste versie brengt de printerlijst, verbruiksartikelen en meldingen samen in één venster.
Je kunt vanuit de lijst de beheerpagina openen en het overzicht als CSV bewaren.

## Licentie

PrinterPenguin is vrije software onder de [GNU General Public License v3.0 of later](LICENSE).
