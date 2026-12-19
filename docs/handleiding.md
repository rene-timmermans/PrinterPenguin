# PrinterPenguin gebruiken

[Terug naar de hoofdpagina](../README.md) · [English](guide.md)

## Taal kiezen

Open **Instellingen** met **Ctrl+,** en kies bij **Taal / Language** voor **Nederlands** of **English**.
Klik op **Toepassen**. De taal verandert direct, zonder nieuwe scan. Om terug te schakelen vanuit het Engels,
open je **Settings**, kies je **Nederlands** en klik je op **Apply**. De app onthoudt de taal voor je account.
Namen en locaties van printers blijven ongewijzigd. Teksten van de printer zelf kunnen in een andere taal staan.

## Gebruik

- **Printers** toont status, fabrikant, model, IP-adres, beschikbare inkt of toner, webtoegang en meldingen. Klik op een kolomkop om te sorteren. Sorteren op toner of inkt gebruikt het laagste bekende percentage per printer.
- Klik op een rij of gebruik de pijltjestoetsen om de details te bekijken. Dit werkt in alle kolommen en op alle tabbladen. In het detailpaneel zie je de locatie, het serienummer, de tellerstand en het tijdstip van de meting. Je kunt het paneel losmaken of verbergen met F8.
- Klik op een lege plek in de lijst of in de filterbalk om de selectie op alle drie de tabbladen op te heffen. Ook na een nieuwe scan blijft de selectie leeg tot je weer een rij kiest.
- Kies in de printerdetails onder **Printerpagina openen** voor **HTTPS** of **HTTP**. Je ziet alleen de beschikbare knoppen. Dezelfde opties staan in het rechtermuisknopmenu. Met **Enter** of **Ctrl+O** open je de beheerpagina bij voorkeur via HTTPS.
- **Verbruiksartikelen** laat per artikel het type, de kleur, het niveau en de omschrijving zien. Bij een opvangbak geeft de balk de vrije ruimte aan. ‘Aanwezig’ betekent dat er voorraad is zonder bekend getal. ‘Onbekend’ betekent dat de printer geen bruikbare waarde opgeeft.
- **Onderhoudscartridge (MC)** vangt overtollige inkt op, onder meer bij het reinigen van de printkop. Bij de [Canon PIXMA G650](https://www.canon.nl/store/canon-mc-g02-onderhoudscartridge/4589C001/) zie je deze apart van de zes inkttanks. Meldt de printer 10% gebruikt, dan toont PrinterPenguin **90% vrij**. Deze waarde telt niet mee bij het sorteren op inktniveau.
- **Meldingen** bundelt apparatuurstatus, papier- en tonerwaarschuwingen en de meldingen van de printer zelf.
- **Automatisch scannen** start na afloop van elke scan een wachttijd van standaard twee minuten. Een eerder gevonden printer die niet meer reageert, blijft tijdens de sessie zichtbaar met de laatste meettijd. Het webadres wordt dan uitgeschakeld. Een afgebroken scan verandert de overige printers niet in onbereikbare printers.
- **Exporteren** schrijft het gefilterde overzicht naar een CSV-bestand in de gekozen taal, inclusief serienummers en IP-adressen. De printerlijst en de netwerkinstellingen blijven alleen tijdens de sessie in het geheugen.
- **Help → Over PrinterPenguin** toont de versie, de makers en de licentie. Het venster volgt je [lichte](over-printerpenguin.png) of [donkere](over-printerpenguin-donker.png) kleurenschema.

| Toets | Functie |
| --- | --- |
| F5 / Esc | Scannen / stoppen |
| Ctrl+R | Automatisch scannen aan of uit |
| Ctrl+F | Zoeken |
| Ctrl+1, 2 of 3 | Tabblad kiezen |
| Enter of Ctrl+O | Printerpagina openen |
| F8 | Printerdetails tonen of verbergen |
| Ctrl+, | Instellingen openen |
| Ctrl+Shift+S | Overzicht exporteren |
| F1 | Hulp |

## Netwerk en detectie

Kies je wifi- of ethernetverbinding in de werkbalk. De eerste scan start automatisch. Gebruik dit alleen op netwerken die je mag beheren. De detectie is beperkt tot rechtstreeks aangesloten private IPv4-netwerken en IPv4-link-local. Bij een netwerk groter dan 4096 adressen start de app met de lokale /24. In **Instellingen** kun je één IPv4-adres of een subnet tot en met 4096 adressen binnen de gekozen verbinding invullen. Laat het veld leeg om het standaardbereik te gebruiken.

1. De app vraagt via [mDNS](https://www.rfc-editor.org/rfc/rfc6762.html) op UDP 5353 naar IPP-, IPPS-, LPD- en datastream-printerdiensten. Bij één handmatig opgegeven adres slaat hij deze stap over.
2. De app gebruikt alleen SNMP GET en GETNEXT op UDP 161. De [Printer-MIB uit RFC 3805](https://www.rfc-editor.org/rfc/rfc3805.html) levert de printernaam, het serienummer, de verbruiksartikelen, de kleuren, de teller en de meldingen. De [Host Resources MIB uit RFC 2790](https://www.rfc-editor.org/rfc/rfc2790.html) levert de apparaatbeschrijving, status en foutbits. De app leest de tabelindexen van het apparaat zelf.
3. De app vraagt ook [IPP-printerattributen](https://www.rfc-editor.org/rfc/rfc8011.html) op via TCP 631. Hij gebruikt het aangekondigde pad of `/ipp/print` en ondersteunt IPP over TLS. Een bruikbare IPP-meting kan een ontbrekende SNMP-meting aanvullen.
4. Alleen bij herkende printers controleert de app met een HTTP HEAD-verzoek of HTTPS op 443 en HTTP op 80 antwoorden. De controle volgt geen omleidingen en stuurt geen aanmeldgegevens. De pagina opent rechtstreeks op het gevonden IP-adres. Voor lokale statusvragen accepteert de app ook zelfondertekende certificaten. Bij het openen van de webpagina voert de browser zijn eigen certificaatcontrole uit.

Standaard staat **SNMPv2c** met de leescommunity `public` aan. Kies in de instellingen SNMPv1, een andere leescommunity of **Uit**. SNMPv1 en v2c versturen de community onversleuteld. Gebruik alleen een leescommunity op een vertrouwd netwerk. De app schrijft de community niet naar schijf.

Een printer zonder bruikbare Bonjour-, SNMP- of IPP-respons kan ontbreken. Slaapstand, clientisolatie op wifi en firewalls kunnen detectie verhinderen. Probeer dan het printeradres apart, controleer de SNMP-versie en leescommunity en scan opnieuw. De app ondersteunt geen SNMPv3 of IPv6. Een open webpoort alleen telt niet als bewijs dat het apparaat een printer is.

## Demo en tests

De demomodus gebruikt fictieve gegevens en opent geen netwerkverbindingen. De tests gebruiken gesimuleerde printerantwoorden en browseracties.

```sh
sh printerpenguin.sh --demo
QT_QPA_PLATFORM=offscreen python3 -B -m unittest discover -s tests -v
```

Een losse scan met JSON-uitvoer kan vanuit de projectmap met `python3 -B -m printerpenguin.report`. Met `--help` zie je de opties voor het netwerk, het bereik en de SNMP-versie.
