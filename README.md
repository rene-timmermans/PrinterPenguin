# PrinterPenguin

**Nederlands** · [English](README.en.md)

<img src="icons/256-apps-com.infodatek.printerpenguin.png" width="64" alt="PrinterPenguin-icoon">

Welke printer heeft nog genoeg toner? Waar zit het papier vast? PrinterPenguin laat de printers op je lokale netwerk
naast elkaar zien. Klik op een printernaam om de beheerpagina in je browser te openen.

![PrinterPenguin met de status en inktstanden van zeven fictieve netwerkprinters](docs/overzicht.png)

[Verbruiksartikelen](docs/verbruiksartikelen.png) · [Meldingen](docs/meldingen.png) · [Over PrinterPenguin](docs/over-printerpenguin.png)

## Wat het kan

**Printers vinden**
- Zoek via wifi of ethernet naar printers met Bonjour, SNMP en IPP. Je hoeft ze vooraf niet op je computer te installeren.
- Kies een netwerk, een kleiner subnet of één IP-adres. Laat de lijst automatisch verversen of scan opnieuw met **F5**.
- Bekijk merk, model, IP-adres, locatie, serienummer en tellerstand voor zover de printer die doorgeeft.

**Inkt, toner en meldingen**
- Bekijk de voorraad per kleur. Klik op de kolom **Toner / inkt** om te sorteren op het laagste bekende percentage per printer.
- Controleer ook andere verbruiksartikelen, zoals de drum en de vrije ruimte in een opvangbak.
- Filter op storingen, waarschuwingen of printers die niet meer reageren. Je ziet wanneer zo’n printer voor het laatst bereikbaar was.

**Printerbeheer**
- Klik op de printernaam of de kolom **Web** voor de beheerpagina. PrinterPenguin controleert bij herkende printers
  HTTPS op poort 443 en HTTP op poort 80. Als beide werken, opent standaard HTTPS.
- Klik in een andere kolom voor de printerdetails. Met **F8** toon of verberg je het detailpaneel.
- Zoek op naam, merk, locatie of IP-adres en exporteer het gefilterde overzicht naar CSV.

De [handleiding](docs/handleiding.md) beschrijft de sneltoetsen, SNMP-instellingen en de gegevens uit de
[Printer-MIB (RFC 3805)](https://www.rfc-editor.org/rfc/rfc3805.html).

## Installeren

PrinterPenguin is een Nederlandstalige toepassing voor Linux en KDE Plasma. Je hebt Python 3.11 of nieuwer,
PySide6 en het commando `ip` uit iproute2 nodig.

1. [Download PrinterPenguin als zipbestand](https://github.com/rene-timmermans/PrinterPenguin/archive/refs/heads/main.zip)
   en pak het uit in een map die je wilt bewaren.
2. Open een terminal in de uitgepakte map waarin `install.py` staat.
3. Voer `python3 install.py` uit. Open daarna **PrinterPenguin** via het toepassingenmenu.

De starter verwijst naar de uitgepakte map en gebruikt de Python-omgeving waarmee je hem hebt aangemaakt.
Je hebt hiervoor geen beheerdersrechten nodig.

| Wil je… | Voer dan uit in de programmamap |
| --- | --- |
| Eerst kijken met fictieve printers, zonder netwerkverkeer | `sh printerpenguin.sh --demo` |
| Meteen starten zonder menustarter | `sh printerpenguin.sh` |
| De menustarter verwijderen | `python3 install.py --remove` |

**Ontbreekt PySide6?** Met de Python-modules `venv` en `pip` kun je het in de programmamap installeren.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "PySide6>=6.6,<7"
python3 install.py
```

Bij de eerste start scant de app het lokale IPv4-netwerk. Gebruik de app op een vertrouwd netwerk dat je mag beheren.
Printers die niet antwoorden op Bonjour, SNMP of IPP kunnen ontbreken. Kijk dan bij **Instellingen** en controleer
het netwerkbereik, de SNMP-versie en de leescommunity.

## Wat er nieuw is

**0.1.0** De eerste versie brengt de printerlijst, verbruiksartikelen en meldingen samen in één venster.
Je kunt vanuit de lijst de beheerpagina openen en het overzicht als CSV bewaren.

## Licentie

PrinterPenguin is vrije software onder de [GNU General Public License v3.0 of later](LICENSE).
