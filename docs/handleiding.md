# PrintPenguin gebruiken

[Terug naar de hoofdpagina](../README.md) · [English](guide.md)

## Taal kiezen

Open **Instellingen** met **Ctrl+,** en kies bij **Taal / Language** voor **Nederlands** of **English**.
Klik op **Toepassen**. De taal verandert direct, zonder nieuwe scan. Om terug te schakelen vanuit het Engels,
open je **Settings**, kies je **Nederlands** en klik je op **Apply**. De app onthoudt de taal voor je account.
Namen en locaties van printers blijven ongewijzigd. Teksten van de printer zelf kunnen in een andere taal staan.

## Printers zoeken en selecteren

Kies je lokale netwerk in de werkbalk. Na de eerste scan kun je met **F5** opnieuw zoeken. Met **Esc** stop je de scan. In KDE vind je PrintPenguin onder **Kantoor**.

- **Printers** toont status, fabrikant, model, IP-adres, beschikbare inkt of toner, webtoegang en meldingen. Klik op een kolomkop om te sorteren. Sorteren op toner of inkt gebruikt het laagste bekende percentage per printer.
- Klik op een rij of gebruik de pijltjestoetsen om de details te bekijken. Dit werkt in alle kolommen en op alle tabbladen. In het detailpaneel zie je de locatie, het serienummer, de tellerstand en het tijdstip van de meting. Je kunt het paneel losmaken of verbergen met F8.
- De kolommen passen zich aan de breedte van het venster aan. In een smal venster verdwijnen eerst minder belangrijke kolommen, zoals **Web** en **Merk**. Die gegevens staan ook in het detailpaneel. Maak je het venster breder, dan komen de kolommen terug. Een breedte die je zelf instelt, blijft tijdens de sessie staan.
- Klik op een lege plek in de lijst of in de filterbalk om de selectie op alle drie de tabbladen op te heffen. Ook na een nieuwe scan blijft de selectie leeg tot je weer een rij kiest.

## Printerdetails en beheerpagina

- Het detailpaneel heeft drie secties: **Printer**, **Gegevens** en **Verbruiksartikelen**. Klik op een titel om die sectie in of uit te klappen. Dat kan ook via het menu **Beeld**. De app onthoudt je keuze.
- Is het venster te smal voor alle open secties, dan klapt de app er automatisch een of meer in. Zo blijft de tekst van de andere secties volledig leesbaar. Klik op een ingeklapte titel om die sectie voorrang te geven. In een breder venster komen de secties vanzelf terug.
- Klik op **Eigenschappen…** om de papierladen, firmware, wachtrij en ondersteuning voor kleur en dubbelzijdig afdrukken te bekijken. Deze knop verschijnt als de printer extra gegevens doorgeeft. Een lege wachtrij bevat nul opdrachten. Bij een onbekend aantal blijft de regel weg.
- Een lade met **68 / 100 vellen** bevat nog 68 van de 100 vellen. **Aanwezig** betekent dat de printer papier detecteert, zonder het aantal te kennen.
- Kies in de printerdetails onder **Printerpagina openen** voor **HTTPS** of **HTTP**. Je ziet alleen de beschikbare knoppen. Dezelfde opties staan in het rechtermuisknopmenu. Met **Enter** of **Ctrl+O** open je de beheerpagina bij voorkeur via HTTPS.

- Afhankelijk van het apparaat zie je ook de resoluties, afdruksnelheid, papierformaten, afwerking, bestandsformaten, tellers en informatie over de scanner. De CSV bevat deze eigenschappen ook. In het [overzicht per merk](https://github.com/rene-timmermans/PrintPenguin/blob/main/docs/printers.md) staat hoe de app ze opvraagt.

## Een testpagina afdrukken

Selecteer een printer en klik op **Testpagina…** of druk op **Ctrl+P**. Controleer het logo, de kleurvlakken, de grijsstappen, de fijne lijnen en de tekst. Het voorbeeld vermeldt het geselecteerde apparaat. Bij uitvoer vult de app de opdrachtgegevens in.

- **Afdrukken…** opent het afdrukvenster van het systeem. Controleer de gekozen wachtrij, ook als je maar één netwerkprinter ziet. Op de afdruk staan de gekozen bestemming, de driver, het protocol (zoals IPP, RAW of LPD), het papierformaat, de afdrukstand, de renderresolutie, de kleurmodus, de dubbelzijdige instelling en het aantal exemplaren.
- **Rechtstreeks afdrukken…** verschijnt bij geschikte IPP-printers die opdrachten aannemen. Leg A4-papier klaar. Controleer het adres voordat je de opdracht bevestigt. De app verstuurt één PDF of, voor printers die JPEG nodig hebben, een afbeelding op 300 dpi. De printer bepaalt de uiteindelijke afdrukinstellingen. Bij IPPS is een vertrouwd certificaat nodig. Bij IPP gaat de opdracht onversleuteld over je netwerk.
- **PDF opslaan…** bewaart één A4-pagina. De naam en het IP-adres van de geselecteerde printer staan erop. In de demo kun je alleen het voorbeeld bekijken en de PDF bewaren.

Een bevestiging betekent dat de printer de opdracht heeft aangenomen. Controleer bij twijfel eerst de wachtrij. De app verstuurt een opdracht nooit automatisch opnieuw.

## Een printer installeren

Selecteer een printer en klik op **Printer installeren…** of druk op **Ctrl+I**. De app vult de naam, locatie en verbinding in.

- **Zonder driver via IPP** is de aanbevolen keuze bij printers die dat ondersteunen. Andere printers hebben een driver nodig. De app toont de geïnstalleerde drivers die bij het merk en modelnummer passen. Je kunt ook een PPD-bestand van de fabrikant kiezen.
- **Geen driver** stuurt gegevens onbewerkt door. Dat werkt alleen met programma’s die de printertaal zelf maken, zoals labelsoftware. CUPS wil deze mogelijkheid in een latere versie verwijderen.
- Het systeem vraagt om een beheerderswachtwoord. PrintPenguin ziet dat wachtwoord niet. Een bestaande wachtrij wordt nooit overschreven.
- Op Windows kopieert de app het IP-adres en opent het venster van Windows om een printer toe te voegen. Kies daar voor een TCP/IP-adres en plak het adres.

Op Linux zijn CUPS en polkit nodig. Verwijderen kan via de printerinstellingen van je systeem.

## Inkt, toner en onderhoud

- **Verbruiksartikelen** laat per artikel het type, de kleur, het niveau en de omschrijving zien. Bij een opvangbak geeft de balk de vrije ruimte aan. ‘Aanwezig’ betekent dat er voorraad is zonder bekend getal. ‘Onbekend’ betekent dat de printer geen bruikbare waarde opgeeft.
- **Onderhoudscartridge (MC)** vangt overtollige inkt op, onder meer bij het reinigen van de printkop. Bij printers die dit doorgeven zie je de vrije ruimte apart van de inkttanks. Meldt de printer 10% gebruikt, dan toont PrintPenguin **90% vrij**. Deze waarde telt niet mee bij het sorteren op inktniveau.

## Meldingen en automatisch scannen

- **Meldingen** bundelt apparatuurstatus, papier- en tonerwaarschuwingen en de meldingen van de printer zelf.
- Dubbelklik op een melding of kies **Details tonen** in het rechtermuisknopmenu voor uitleg. Je leest wat de melding betekent, wat je kunt doen en welk bericht de printer letterlijk stuurde. In het detailpaneel open je dezelfde uitleg met **Uitleg…**.
- Sommige printers sturen ook een bericht als er niets aan de hand is, zoals ‘Non-alert’. Zo’n bericht telt niet als melding.
- **Automatisch scannen** start na afloop van elke scan een wachttijd van standaard twee minuten. Een eerder gevonden printer die niet meer reageert, blijft tijdens de sessie zichtbaar met de laatste meettijd. Het webadres wordt dan uitgeschakeld. Een afgebroken scan verandert de overige printers niet in onbereikbare printers.

## Filteren en exporteren

Typ een naam, merk, locatie of IP-adres in de filterbalk. Combineer dit met het statusfilter **Met melding**, **Met storing** of **Geen reactie**. Wis de tekst en kies **Alle printers** om alles weer te zien.

- **Exporteren** schrijft het gefilterde overzicht naar een CSV-bestand in de gekozen taal, inclusief serienummers en IP-adressen. De printerlijst en de netwerkinstellingen blijven alleen tijdens de sessie in het geheugen.
- **Help → Over PrintPenguin** toont de versie, de makers en de licentie. Het venster volgt je [lichte](over-printpenguin.png) of [donkere](over-printpenguin-donker.png) kleurenschema.

## Sneltoetsen

| Toets | Functie |
| --- | --- |
| F5 / Esc | Scannen / stoppen |
| Ctrl+R | Automatisch scannen aan of uit |
| Ctrl+P | Testpagina bekijken, afdrukken of opslaan |
| Ctrl+I | Geselecteerde printer installeren |
| Ctrl+F | Zoeken |
| Ctrl+1, 2 of 3 | Tabblad kiezen |
| Enter of Ctrl+O | Printerpagina openen |
| F8 | Printerdetails tonen of verbergen |
| Ctrl+, | Instellingen openen |
| Ctrl+Shift+S | Overzicht exporteren |
| F1 | Handleiding openen |

In de handleiding spring je met **Inhoud**, **Vorige** en **Volgende** tussen onderwerpen. Met **Ctrl+F** zoek je in de hele tekst. **Enter** of **F3** gaat naar de volgende treffer, **Shift+F3** naar de vorige. Je kunt het venster naast de printerlijst open laten staan.

## Netwerk en detectie

Kies je wifi- of ethernetverbinding in de werkbalk. De eerste scan start automatisch. Zet **Scannen bij het starten** uit bij **Instellingen** als je eerst zelf een netwerk wilt kiezen. Gebruik dit alleen op netwerken die je mag beheren. De automatische detectie is beperkt tot rechtstreeks aangesloten private IPv4-netwerken en IPv4-link-local. Bij een netwerk groter dan 4096 adressen start de app met de lokale /24. In **Instellingen** kun je een of meer IPv4-adressen of subnetten invullen, gescheiden door een komma, met in totaal maximaal 4096 adressen. Dat mag binnen de gekozen verbinding zijn of in een ander privénetwerk (10.0.0.0/8, 172.16.0.0/12 of 192.168.0.0/16) achter een router. Bonjour werkt niet over een router; daar zoekt de app via SNMP, IPP en rechtstreekse WSD-vragen. Laat het veld leeg om het standaardbereik te gebruiken.

Bij een bereik controleert de app ook de printers uit de printerwachtrijen van het systeem: CUPS op Linux en de standaard TCP/IP-printerpoorten op Windows. Zo verschijnt een printer achter een router waarop je al afdrukt in dezelfde scan. De app neemt alleen privé-IPv4-adressen over; een hostnaam zoekt hij op via DNS. Bij één ingevuld adres slaat de app deze stap over.

1. De app vraagt via [mDNS](https://www.rfc-editor.org/rfc/rfc6762.html) op UDP 5353 naar IPP-, IPPS-, LPD- en datastream-printerdiensten. Bij één handmatig opgegeven adres slaat hij deze stap over.
2. De app gebruikt alleen SNMP GET en GETNEXT op UDP 161. De [Printer-MIB uit RFC 3805](https://www.rfc-editor.org/rfc/rfc3805.html) levert de printernaam, het serienummer, de verbruiksartikelen, de kleuren, de teller en de meldingen. De [Host Resources MIB uit RFC 2790](https://www.rfc-editor.org/rfc/rfc2790.html) levert de apparaatbeschrijving, status en foutbits. De app leest de tabelindexen van het apparaat zelf.
3. De app vraagt ook [IPP-printerattributen](https://www.rfc-editor.org/rfc/rfc8011.html) op via TCP 631. Bij een ontbrekend pad probeert hij ook `/ipp/print`, `/ipp/printer` en `/ipp`. IPP over TLS is mogelijk. De app leest onder meer de [standaardgegevens over verbruiksartikelen en papierladen](https://ftp.pwg.org/pub/pwg/candidates/cs-ippnodriver20-20230301-5100.13.pdf) en de [IPP-tellers](https://www.iana.org/assignments/ipp-registrations/ipp-registrations.xhtml). Een bruikbare IPP-meting kan een ontbrekende SNMP-meting aanvullen.
4. Alleen bij herkende printers controleert de app met een HTTP HEAD-verzoek of HTTPS op 443 en HTTP op 80 antwoorden. De controle volgt geen omleidingen en stuurt geen aanmeldgegevens. De pagina opent rechtstreeks op het gevonden IP-adres. Voor lokale statusvragen accepteert de app ook zelfondertekende certificaten. Bij het openen van de webpagina voert de browser zijn eigen certificaatcontrole uit.

5. Bij een netwerkbereik zoekt de app tegelijk met Bonjour naar WSD-printers via UDP 3702. Elk adres krijgt die vraag ook rechtstreeks, zodat het ook werkt als een firewall antwoorden op multicast tegenhoudt. Van een WSD-printer leest de app via WS-Print en WS-Scan de status, voorraden en mogelijkheden. De app volgt alleen adressen die naar de printer zelf wijzen.
6. Bij een herkende printer probeert de app via eSCL de scannerfuncties te lezen. Er wordt geen document gescand. Via SNMP vraagt de app ook de [ENTITY-MIB](https://www.rfc-editor.org/rfc/rfc6933.html) en de bij het merk passende gegevens op. De IPP-poort is standaard 631. Bonjour kan ook 80, 443 of 8631 aangeven.

## Leescommunity en ontbrekende printers

De leescommunity is de toegangscode voor het opvragen van printergegevens via SNMP. Het veld verbergt de tekens. Je hebt hiervoor geen beheerderswachtwoord van de printer nodig.

Standaard staat **SNMPv2c** met de leescommunity `public` aan. Kies in de instellingen SNMPv1, een andere leescommunity of **Uit**. SNMPv1 en v2c versturen de community onversleuteld. Gebruik alleen een leescommunity op een vertrouwd netwerk. De app schrijft de community niet naar schijf.

Een printer zonder bruikbare Bonjour-, WSD-, SNMP- of IPP-respons kan ontbreken. Slaapstand, clientisolatie op wifi en firewalls kunnen detectie verhinderen. Probeer dan het printeradres apart, controleer de SNMP-versie en leescommunity en scan opnieuw. De app ondersteunt geen SNMPv3 of IPv6. Een open webpoort alleen telt niet als bewijs dat het apparaat een printer is.

## Demo en tests

De demomodus gebruikt fictieve gegevens en opent geen netwerkverbindingen. De tests gebruiken gesimuleerde printerantwoorden en browseracties.

```sh
sh printpenguin.sh --demo
QT_QPA_PLATFORM=offscreen python3 -B -m unittest discover -s tests -v
```

Een losse scan met JSON-uitvoer kan vanuit de projectmap met `python3 -B -m printpenguin.report`. Met `--help` zie je de opties voor het netwerk, het bereik en de SNMP-versie.
