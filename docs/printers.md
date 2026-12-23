# Wat kan PrinterPenguin uitlezen?

[Handleiding](handleiding.md) · [English guide](guide.md) · [Terug naar de hoofdpagina](../README.md)

Open **Eigenschappen…** bij een printer. Alleen velden waarvoor het apparaat iets doorgeeft verschijnen in het venster. Een lege wachtrij toont **0**. Een onbekende inktstand of een onbekend aantal vellen blijft **Onbekend**. De gegevens zijn een momentopname van de laatste scan. De bron staat in de printerdetails.

## Ook voor nieuwe modellen

De app probeert dezelfde standaardvragen bij elk merk. Een nieuw model kan daardoor al gegevens tonen voordat er een apart merkprofiel bestaat.

| Bron | Wat de app ermee doet |
| --- | --- |
| [Bonjour / DNS-SD](https://www.rfc-editor.org/rfc/rfc6763.html) en [WS-Discovery](https://learn.microsoft.com/en-us/windows/win32/wsdapi/probematches-message) | Bonjour kan naam, merk, model, locatie, kleur, duplex en het IPP-pad melden. De app herkent ook LPD- en datastream-aankondigingen. WSD zoekt uitsluitend naar printers. Beide zoekmethoden worden overgeslagen bij één handmatig adres. Daarnaast stelt de app elk gescand adres de WSD-vraag rechtstreeks via UDP-poort 3702. Dat werkt ook achter een router of als een firewall antwoorden op multicast tegenhoudt. |
| [WS-Print en WS-Scan](https://learn.microsoft.com/en-us/windows-hardware/drivers/print/ws-print-v1-1) | Een WSD-printer kan naam, merk, model, serienummer, firmware, status, meldingen, wachtrij, verbruiksartikelen, papierladen, geheugen en mogelijkheden melden. Van een scanner leest de app status, invoer, resoluties, kleuren en bestandsformaten. Deze gegevens vullen aan wat via SNMP en IPP ontbreekt. De app volgt alleen webadressen die naar het IP-adres van de printer zelf wijzen. |
| [Printer-MIB](https://www.rfc-editor.org/rfc/rfc3805.html), [Host Resources](https://www.rfc-editor.org/rfc/rfc2790.html) en [ENTITY-MIB](https://www.rfc-editor.org/rfc/rfc6933.html) | SNMPv1 of v2c leest onder meer serienummer, status, foutbits, tekst van het bedieningspaneel, tellers, papierladen, verbruiksartikelen, firmware en model. Ook kleur, dubbelzijdig, resolutie, printertalen, snelheid, uitvoerlades, geheugen, MAC-adres, contactpersoon en de tijd sinds opstarten kunnen hieruit komen. De app volgt de tabelindexen van het apparaat. |
| [IPP en IPPS](https://www.rfc-editor.org/rfc/rfc8011.html) | Get-Printer-Attributes vraagt om apparaatidentificatie, de wachtrijgrootte, beschikbare media, afdrukstanden, snelheden, resoluties, afwerking, uitvoerlades, AirPrint en Mopria en [andere printerattributen](https://www.iana.org/assignments/ipp-registrations/ipp-registrations.xhtml). Openstaande documenten en gebruikersnamen worden niet opgevraagd. |
| [PWG 5100.13](https://ftp.pwg.org/pub/pwg/candidates/cs-ippnodriver20-20230301-5100.13.pdf) en CUPS | Via IPP leest de app zowel printer-input-tray en printer-supply als de marker-velden. Een bekende meting kan een ontbrekende SNMP-waarde aanvullen. Bij een afvalreservoir toont de app de resterende ruimte. |
| [eSCL / AirScan](https://github.com/OpenPrinting/go-mfp/blob/master/proto/escl/scannercapabilities.go) | Bij herkende printers vraagt de app via HTTP(S) op poort 443 of 80 om ScannerCapabilities. Een multifunctional kan model, serienummer, scannerprotocol, glasplaat, documentinvoer, scanresoluties, kleuren en bestandsformaten melden. |

## Labelprinters

Labelprinters ondersteunen vaak geen IPP. Merk, model en printertaal leest de app dan uit de IEEE 1284-apparaat-ID via SNMP. HP heeft dat veld vastgelegd, maar ook andere merken beantwoorden het. De snelheid staat in mm/s. Een serienummer met alleen nullen is niet ingesteld en blijft leeg. Een lint waarvan minder dan een millimeter over zou zijn is geen echte meting en toont **Onbekend**.

Bij printers van TSC leest de app ook vier vaste pagina’s van de ingebouwde webserver. Daar staan de netwerknaam, de afgelegde afstand, het labelformaat, de afdrukmethode, de ingestelde snelheid en zwarting en de netwerkinstellingen. Via SNMP geeft de printer die niet door. De app vraagt de pagina’s alleen op en wijzigt niets. De bron is dan **Web**.

## Aanvullende merkgegevens

Na herkenning via SNMP gebruikt de app het ondernemingsnummer uit sysObjectID of de fabrikant in de apparaatbeschrijving om gerichte, alleen-lezen vragen te kiezen. De [merkprofielen](../printerpenguin/vendors.py) bevatten de numerieke OID’s. De links in de tabel verwijzen naar de gebruikte MIB-beschrijvingen of praktijkvoorbeelden. De resultaten kunnen verschillen tussen productlijnen en firmwareversies.

| Merk | Mogelijke aanvullingen op de standaardgegevens |
| --- | --- |
| [Brother](https://github.com/lausser/GLPlugin/blob/master/lib/Monitoring/GLPlugin/SNMP/MibsAndOids/BROTHERMIB.pm) | Serienummer en firmware. |
| [Canon](https://github.com/fusioninventory/fusioninventory-agent/issues/379) | Afdruk-, kopieer- en scantellers. Ook printers die alleen via IPP reageren kunnen per kleur inkt en vrije ruimte in een onderhoudscartridge melden. |
| [Epson](https://github.com/remetremet/SNMP-OIDs/blob/master/OIDs/Printer-Epson-WorkForce-M300.md) | Model, serienummer en afdrukteller. |
| [HP](https://github.com/remetremet/SNMP-OIDs/blob/master/OIDs/Printer-HP-ColorLaserJetPro-MFP-M479.md) | Firmware en tellers voor totaal, zwart-wit, kleur en [dubbelzijdig](https://github.com/vvalchev/printer-scanner/blob/master/snmp_func.go). |
| [Konica Minolta](https://github.com/vvalchev/printer-scanner/blob/master/snmp_func.go) | Kopieën en afdrukken apart voor zwart-wit en kleur. |
| [Kyocera](https://github.com/fusioninventory/fusioninventory-agent/issues/638) | Afdrukken en scans. |
| [Lexmark](https://mibs.observium.org/mib/LEXMARK-MPS-MIB/tables) | Model en serienummer van het apparaat met de juiste Host Resources-index. |
| [Ricoh](https://oid-base.com/get/1.3.6.1.4.1.367.3.2.1.2.19.2.0) | Afdrukteller. |
| [Samsung](https://mibs.observium.org/mib/SAMSUNG-PRINTER-EXT-MIB/) | Model, firmware en serienummer. |
| [Xerox](https://mibs.observium.org/object/XEROX-HOST-RESOURCES-EXT-MIB/xcmHrDevInfoSerialNumber) | Serienummer uit de apparaattabel. |
| [Zebra](https://mibs.librenms.org/mib/zebra/ZEBRA-MIB/) | Model en firmware. |
| Andere merken, waaronder OKI, Sharp, Toshiba, Pantum en Dymo | De algemene protocollen hierboven. De beschikbare velden hangen af van de printer en van wat een eventuele printserver doorgeeft. |

Bij een teller kan een afdruk één bedrukte zijde zijn. Een vel kan twee afdrukken bevatten. Fabrikanten kunnen de tellers voor afdrukken, kopiëren en scannen ieder anders indelen. PrinterPenguin telt deze waarden niet bij elkaar op.

WS-Print meldt niveaus als percentage. Van een afvalbak zegt de specificatie niet of dat de gebruikte of de vrije ruimte is. De app toont dan **Onbekend**.

## Afdrukken en grenzen

**Ctrl+P** opent altijd eerst een voorbeeld. Een geïnstalleerde printer kan via het afdrukvenster van het systeem werken, ook wanneer een eigen stuurprogramma nodig is. Voor rechtstreeks afdrukken controleert de app of de printer IPP Print-Job en PDF of JPEG meldt. Bij JPEG is ook gemelde A4-ondersteuning nodig. Het document wordt uitsluitend na bevestiging naar het eerder geraadpleegde adres gestuurd.

De app gebruikt geen PJL-opdrachten op de ruwe afdrukpoort, vraagt geen beheerderswachtwoorden en leest geen HTML-beheerpagina’s uit, behalve bij labelprinters van TSC. LPD en raw printing worden alleen herkend via Bonjour. SNMPv3, IPv6, USB en bedrijfseigen clouddiensten zijn geen bronnen voor dit overzicht. Apparaten die alleen zulke diensten aanbieden kunnen ontbreken.

## Wat is getest?

Voor versie 0.3.0 zijn IPP en eSCL uitgelezen op een echte multifunctional. Die gaf onder meer zes inkttanks, een onderhoudscartridge, twee papierbronnen, firmware, wachtrijstatus, papierformaten en scanresoluties door. SNMP zonder IPP is uitgelezen op een echte labelprinter, een TSC ATP-600Pro. WS-Print en WS-Scan zijn alleen getest met een nagebootste printer volgens de schema’s van Microsoft, nog niet op een echt apparaat. Voor de [overige protocolvarianten](../tests/test_protocols.py) en [elf merkprofielen](../tests/test_compatibility.py) zijn gesimuleerde antwoorden gebruikt. PDF, JPEG en de afdrukopdracht zijn gecontroleerd zonder een fysieke afdruk te maken. Een test met gesimuleerde antwoorden geeft geen garantie dat elk apparaat van dat merk die gegevens doorgeeft.
