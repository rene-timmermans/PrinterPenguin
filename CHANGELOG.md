# Wijzigingen

Nieuwe functies en verbeteringen per versie. Installatiepakketten staan bij de
[releases](https://github.com/rene-timmermans/PrintPenguin/releases).

## [0.7.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.7.0) (26 december 2026)

PrinterPenguin heet voortaan PrintPenguin. Het venster past zich beter aan en elke melding krijgt uitleg.

- **Nieuwe naam.** Het programma, het commando `printpenguin` en de pakketten hebben de nieuwe naam. De installatie vervangt PrinterPenguin en neemt je instellingen over. Vraagt pacman op Arch Linux of het oude pakket weg mag, antwoord dan met ja.
- **Inklapbare secties in de printerdetails.** Klap **Printer**, **Gegevens** en **Verbruiksartikelen** los van elkaar in of uit. De app onthoudt je keuze.
- **Leesbaar in elk venster.** Is er te weinig ruimte, dan klapt de app een sectie in, zodat de tekst in de andere secties volledig zichtbaar blijft. Klik op een titel om die sectie voorrang te geven. Ook de kolommen in de lijsten passen zich aan de breedte aan.
- **Uitleg bij meldingen.** Dubbelklik op een melding of kies **Details tonen**. Je leest wat de melding betekent, wat je kunt doen en wat de printer letterlijk stuurde.
- **Alleen echte meldingen.** Berichten als ‘Non-alert’, waarmee een printer aangeeft dat er niets aan de hand is, staan niet meer in de lijst.

## [0.6.2](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.2) (23 december 2026)

Op de testpagina zie je nu ook welke driver en welk protocol zijn gebruikt.

- **Driver op de afdruk.** De testpagina noemt de driver van de wachtrij die je in het afdrukvenster kiest.
- **Protocol en adres.** Je ziet of de opdracht via bijvoorbeeld IPP, RAW, LPD of USB naar de printer gaat. Handig om twee wachtrijen voor dezelfde printer te vergelijken.
- **Rechtstreeks afdrukken.** Dan staat er dat er geen driver is gebruikt, met de IPP-versie en of de verbinding versleuteld is.

## [0.6.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.1) (23 december 2026)

Scannen is betrouwbaarder en je bepaalt zelf of de app direct bij het starten scant.

- **Eén apparaat houdt de scan niet meer tegen.** Een misvormd WSD-antwoord kon de scan voor alle printers stoppen. Nu gaat de scan door met de andere apparaten.
- **Scannen bij het starten is uit te zetten.** Handig als je eerst zelf een netwerk wilt kiezen. Je vindt de optie bij **Instellingen**. Standaard staat hij aan.
- **Schonere update op Windows.** De installer verwijdert bibliotheken van een oudere versie.
- **Herkomst van downloads te controleren.** Elk pakket heeft een ondertekend bewijs van herkomst. In [SECURITY.md](https://github.com/rene-timmermans/PrintPenguin/blob/main/SECURITY.md) staat hoe je dat controleert en hoe je een beveiligingsprobleem privé meldt.

## [0.6.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.6.0) (23 december 2026)

Je kunt een gevonden printer nu rechtstreeks vanuit PrinterPenguin installeren.

- **Nieuwe knop Printer installeren….** Selecteer een printer en gebruik de knop in de werkbalk, **Bestand → Printer installeren…**, het rechtermuisknopmenu of **Ctrl+I**.
- **Zonder driver of met een passende driver op Linux.** Printers met IPP hebben meestal geen driver nodig. Voor andere printers toont de app de geïnstalleerde drivers die bij het model passen, of je kiest een PPD-bestand van de fabrikant.
- **Naam, locatie en verbinding zijn al ingevuld.** Je ziet het als de printer al geïnstalleerd is. Een bestaande wachtrij wordt nooit overschreven.
- **Labelprinters zonder driver.** Met **Geen driver: gegevens onbewerkt doorsturen** kun je afdrukken vanuit labelsoftware die de printertaal zelf maakt.
- **Op Windows via het venster van Windows.** De app kopieert het IP-adres en opent het venster om een printer toe te voegen.

## [0.5.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.5.1) (23 december 2026)

De printerdetails tonen meer gegevens, vooral van TSC-labelprinters.

- **Voller paneel Printerdetails.** Het paneel toont in twee kolommen de gegevens die bekend zijn, zoals de firmware, het MAC-adres en de tijd sinds opstarten. Lege regels zijn weg.
- **Meer gegevens van TSC-labelprinters.** De app leest nu ook de statuspagina’s van de printer. Je ziet de afgelegde afstand, het labelformaat, de afdrukmethode, de ingestelde snelheid, de zwarting en de netwerkinstellingen.
- **Herkenbare naam.** Een TSC-labelprinter staat met zijn netwerknaam in de lijst in plaats van als “Barcode Printer”.
- **Duidelijker snelheid.** **Afdruksnelheid** heet nu **Maximale snelheid**, naast de nieuwe **Ingestelde snelheid**.

## [0.5.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.5.0) (23 december 2026)

PrinterPenguin toont van veel meer printers de eigenschappen, ook van labelprinters en printers die alleen WSD ondersteunen.

- **Meer gegevens van labelprinters en andere printers zonder IPP.** Merk, model, firmware, printertaal, afdruksnelheid, kleur en dubbelzijdig komen nu ook via SNMP binnen.
- **Printers die alleen WSD ondersteunen.** De app leest via WS-Print de status, meldingen, verbruiksartikelen, papierladen en mogelijkheden. Via WS-Scan komen de status, invoer, resoluties, kleuren en bestandsformaten van de scanner erbij.
- **WSD-printers beter vindbaar.** Elk adres in het bereik krijgt de zoekvraag ook rechtstreeks. Dat helpt achter een router en bij een firewall die antwoorden op de algemene zoekvraag tegenhoudt.
- **Nieuwe velden bij Eigenschappen….** Als de printer ze meldt, zie je ook het MAC-adres, de tijd sinds opstarten, de contactpersoon, het geheugen, de uitvoerlades en ondersteuning voor AirPrint en Mopria.
- **Geen misleidende waarden meer.** Een serienummer met alleen nullen blijft leeg. Een lint waarvan de printer geen echte meting geeft, toont **Onbekend** in plaats van 0%.

## [0.4.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.4.0) (21 december 2026)

PrinterPenguin vindt nu ook printers achter een router en in meerdere bereiken tegelijk.

- **Printers in een ander privénetwerk achter een router.** In **Instellingen** kun je nu ook een IPv4-adres of subnet in zo’n netwerk invullen, bijvoorbeeld 10.0.108.0/24 vanaf 10.0.103.0/24. Daar zoekt de app via SNMP en IPP.
- **Meerdere bereiken tegelijk.** Vul meerdere adressen of subnetten in, gescheiden door een komma. Samen mogen ze maximaal 4096 adressen bevatten.
- **Printers uit de printerwachtrijen van het systeem in dezelfde scan.** Een scan van een bereik controleert ook die printers: CUPS op Linux en de standaard TCP/IP-printerpoorten op Windows. Een printer waarop je al afdrukt, verschijnt zo in dezelfde scan.

## [0.3.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.3.0) (19 december 2026)

Ondersteuning voor meer printers, een testpagina en een doorzoekbare handleiding.

- **Eigenschappen… toont meer gegevens.** Onder meer papierladen, firmware, wachtrij, kleur, dubbelzijdig afdrukken en scanresoluties; de CSV bevat de nieuwe velden ook. De beschikbare [gegevens per merk](https://github.com/rene-timmermans/PrintPenguin/blob/v0.3.0/docs/printers.md) verschillen per model.
- **Testpagina met Ctrl+P.** Bekijk een testpagina met logo, opdrachtgegevens, kleurvlakken en lijnen. Bewaar een PDF, kies een systeemprinter of druk rechtstreeks af op een geschikte IPP-printer.
- **Handleiding met F1.** Doorzoek de handleiding in het Nederlands of Engels en gebruik **Inhoud**, **Vorige** en **Volgende** om tussen onderwerpen te wisselen.
- **Printerpagina openen is links uitgelijnd** met het model en de status.

## [0.2.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.2.1) (19 december 2026)

Verbeteringen aan de printerlijst en de printerdetails.

- **In KDE staat PrinterPenguin onder Kantoor.**
- **Selectie opheffen met een klik op een lege plek.** Klik op een lege plek in de lijst of in de filterbalk om de selectie op alle drie de tabbladen op te heffen. Ook met één printer zie je zo de gewone statusregel. Na een scan blijft de selectie leeg.
- **Printerpagina openen staat boven de knoppen HTTPS en HTTP.** Dat is in de printerdetails; de aparte actie in het menu en op de werkbalk is vervallen. Het rechtermuisknopmenu, **Enter** en **Ctrl+O** blijven werken.
- **Zwarte inkt of toner is ook in het donkere thema zwart.** Zo zie je het verschil met grijze inkt.

## [0.2.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.2.0) (19 december 2026)

PrinterPenguin is er nu in het Nederlands en het Engels, en een klik op een printer selecteert die printer.

- **Kies Nederlands of English.** Druk op **Ctrl+,** of open **Instellingen**, kies bij **Taal / Language** voor **Nederlands** of **English** en klik op **Toepassen**. De interface en de CSV-export volgen je keuze, zonder herstart, en PrinterPenguin onthoudt de taal voor de volgende keer.
- **Klikken selecteert een printer.** Klik in een willekeurige kolom om de printerdetails te bekijken; ook de printernaam en de kolom **Web** openen de browser niet meer. Gebruik daarvoor **Printerpagina openen**, de knoppen **HTTP** en **HTTPS** in het detailpaneel of het contextmenu. **Enter** en **Ctrl+O** blijven werken.

## [0.1.1](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.1.1) (19 december 2026)

PrinterPenguin toont nu de status en alle zes inktstanden van de Canon PIXMA G650 (G600 series).

- **De status blijft niet meer op ‘Onbekend’ staan.** De printer stuurde vóór het IPP-antwoord een extra bericht (`100 Continue`), waardoor de status niet werd herkend. Je kunt de standaardinstellingen van PrinterPenguin blijven gebruiken.
- **Tot acht inktkleuren in de kolom Toner / inkt.** De kolom toont tot acht herkende kleuren op twee regels, inclusief rood en grijs.
- **Vrije ruimte in de onderhoudscartridge.** In **Printerdetails** en **Verbruiksartikelen** zie je hoeveel ruimte de **Onderhoudscartridge (MC)** nog heeft. Bij 10% gebruikte capaciteit staat er dus **90% vrij**.

## [0.1.0](https://github.com/rene-timmermans/PrintPenguin/releases/tag/v0.1.0) (19 december 2026)

PrinterPenguin laat je netwerkprinters, inkt- en tonerniveaus en meldingen naast elkaar zien. Klik op een printernaam om de beheerpagina in je browser te openen.
