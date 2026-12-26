# PrintPenguin

**Nederlands** · [English](README.en.md)

<img src="icons/256-apps-com.infodatek.printpenguin.png" width="64" alt="PrintPenguin-icoon">

Welke printer heeft nog genoeg toner? Waar zit het papier vast? PrintPenguin laat de printers op je lokale netwerk
naast elkaar zien. Klik op een rij om de details van die printer te bekijken.

![PrintPenguin met de status en inktstanden van zeven fictieve netwerkprinters](docs/overzicht.png)

[Printer installeren](docs/installeren.png) · [Zes kleuren inkt](docs/zes-kleuren.png) ·
[Meldingen](docs/meldingen.png) · [Uitleg bij een storing](docs/uitleg.png) ·
[Verbruiksartikelen](docs/verbruiksartikelen.png) · [Instellingen](docs/instellingen.png) ·
[Over PrintPenguin](docs/over-printpenguin-donker.png)

## Wat het kan

**Printers vinden**
- Zoek via wifi of ethernet naar printers met Bonjour, WSD, SNMP en IPP. Je hoeft ze vooraf niet op je computer te installeren.
- Kies een netwerk, een of meer subnetten of losse IP-adressen, ook achter een router. Printers uit de printerwachtrijen van het systeem komen automatisch mee. Laat de lijst automatisch verversen of scan opnieuw met **F5**.
- Bekijk merk, model, IP-adres, locatie, serienummer en tellerstand voor zover de printer die doorgeeft.

**Inkt, toner en meldingen**
- Bekijk de voorraad per kleur. Klik op de kolom **Toner / inkt** om te sorteren op het laagste bekende percentage per printer.
- Controleer ook andere verbruiksartikelen, zoals de drum en de vrije ruimte in een opvangbak.
- Dubbelklik op een melding om te lezen wat die betekent en wat je kunt doen.
- Filter op storingen, waarschuwingen of printers die niet meer reageren. Je ziet wanneer zo’n printer voor het laatst bereikbaar was.

**Printerbeheer**
- Klik in een willekeurige kolom om een printer te selecteren. Met **F8** toon of verberg je het detailpaneel.
- Klap de secties van het detailpaneel in of uit. In een smal venster kiest de app zelf wat past, zodat de tekst leesbaar blijft.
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

### Linux

Download het pakket voor jouw distributie bij de nieuwste [release](https://github.com/rene-timmermans/PrintPenguin/releases/latest). Voer het
installatiecommando uit in de downloadmap en vervang `<versie>` door het versienummer op het pakket.
De pakketbeheerder installeert Python, Qt en de andere benodigde onderdelen. Start PrintPenguin daarna via
**Kantoor** in het KDE-toepassingenmenu of met `printpenguin`.

| Distributie | Installeren | Verwijderen |
|---|---|---|
| Arch Linux | `sudo pacman -U ./printpenguin-<versie>-1-any.pkg.tar.zst` | `sudo pacman -R printpenguin` |
| Debian 13 en Ubuntu 26.04 | `sudo apt install ./printpenguin_<versie>-1_all.deb` | `sudo apt remove printpenguin` |
| Fedora | `sudo dnf install ./printpenguin-<versie>-1.noarch.rpm` | `sudo dnf remove printpenguin` |

Op Ubuntu is de pakketbron *universe* nodig. Je kunt PrintPenguin ook
[vanuit de broncode starten](docs/broncode.md).

### Windows 10 en 11

Download `printpenguin-<versie>-windows-x64-setup.exe` voor 64-bit Windows bij de nieuwste [release](https://github.com/rene-timmermans/PrintPenguin/releases/latest) en start het.
Standaard installeer je PrintPenguin voor je eigen account. Verwijderen kan via **Instellingen → Apps**.
Voor gebruik zonder installatie pak je `printpenguin-<versie>-windows-x64.zip`
volledig uit en open je `PrintPenguin.exe`. Python en Qt zijn inbegrepen. De Windows-bestanden zijn niet digitaal ondertekend.

### Eerste start

Gebruik `--demo` om de app te bekijken met fictieve printers, zonder netwerkverkeer.

Bij het starten scant de app het lokale IPv4-netwerk. Gebruik de app op een vertrouwd netwerk dat je mag beheren. Bij **Instellingen** kun je het scannen bij het starten uitzetten.
Printers die niet antwoorden op Bonjour, WSD, SNMP of IPP kunnen ontbreken. Kijk dan bij **Instellingen** en controleer
het netwerkbereik, de SNMP-versie en de leescommunity.

## Taal

PrintPenguin is er in het Nederlands en Engels en start in het Nederlands. Kies een andere taal via
**Instellingen → Taal / Language** en klik op **Toepassen**.

## Wat er nieuw is

**[0.7.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.7.0)** PrinterPenguin heet voortaan PrintPenguin. Het detailpaneel heeft inklapbare secties, de weergave past zich aan smalle vensters aan en bij elke melding lees je wat die betekent.

**[0.6.2](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.2)** De testpagina toont ook de gebruikte driver en het protocol.

**[0.6.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.1)** Een scan loopt door als één apparaat een onverwacht antwoord geeft. Scannen bij het starten kun je uitzetten.

**[0.6.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.0)** Installeer een gevonden printer met de knop **Printer installeren…**. Op Linux kan dat via IPP zonder driver of met een passende driver. Op Windows opent het venster van Windows zelf.

**[0.5.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.5.1)** De printerdetails tonen meer gegevens en geen lege regels. Van TSC-labelprinters zie je ook de netwerknaam, de afgelegde afstand, het labelformaat en de afdrukinstellingen.

Alle versies staan bij de [releases](https://github.com/rene-timmermans/PrintPenguin/releases).

## Licentie

PrintPenguin is vrije software onder de [GNU General Public License v3.0 of later](LICENSE).

---

[Bekijk alle programma’s en downloads op OddWare](https://oddware.homelinux.com/)
