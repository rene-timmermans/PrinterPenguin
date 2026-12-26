"""Translate at display time so scans, protocol values and device identities stay intact."""
import json
from pathlib import Path

# Newer texts have an English source and a Dutch translation in a data file.
NL = json.loads(Path(__file__).with_name("nl.json").read_text(encoding="utf-8"))


EN = {
    "Testpagina": "Test page", "Testpagina…": "Test page…",
    "Afdrukvoorbeeld": "Print preview", "Geselecteerde printer": "Selected printer",
    "Afdrukdoel": "Destination", "Geen, rechtstreeks verzonden": "None, sent directly",
    "Bekend na het kiezen van een wachtrij": "Known after choosing a queue",
    "Datum en tijd": "Date and time", "Papier": "Paper",
    "Afdrukopdracht": "Print job", "Uitvoer": "Output", "Pagina’s / exemplaren": "Pages / copies",
    "Kleur en grijstinten": "Colour and greyscale", "Lijnen en tekst": "Lines and text",
    "Vectoren": "Vectors", "Staand": "Portrait", "Liggend": "Landscape", "Grijstinten": "Greyscale",
    "Lange zijde": "Long edge", "Korte zijde": "Short edge", "Enkelzijdig": "One-sided",
    "Automatisch": "Automatic", "Afdrukken…": "Print…", "PDF opslaan…": "Save PDF…",
    "Rechtstreeks afdrukken…": "Print directly…", "Afdrukken mislukt.": "Printing failed.",
    "PDF opslaan mislukt.": "Could not save PDF.",
    "Kies in het afdrukvenster de wachtrij voor {} ({}).": "Select the queue for {} ({}) in the print dialog.",
    "Eén A4-testpagina als {} naar {} sturen?": "Send one A4 test page as {} to {}?",
    "Deze IPP-verbinding is onversleuteld.": "This IPP connection is unencrypted.",
    "Testpagina verzenden…": "Sending test page…",
    "De printer heeft de opdracht aangenomen.": "The printer accepted the job.",
    "Geen bevestiging ontvangen. Controleer de wachtrij vóór je opnieuw afdrukt.":
        "No confirmation received. Check the queue before printing again.",
    "Certificaat niet vertrouwd. Gebruik het afdrukvenster van het systeem.":
        "Untrusted certificate. Use the system print dialog.",
    "Printer weigert de opdracht (IPP {}).": "Printer rejected the job (IPP {}).",
    # Menus, actions and views
    "&Bestand": "&File",
    "Beel&d": "&View",
    "&Netwerk": "&Network",
    "&Instellingen": "&Settings",
    "Hoofdwerkbalk": "Main toolbar",
    "Nu scannen": "Scan now",
    "Stoppen": "Stop",
    "Automatisch scannen": "Auto scan",
    "Elke {} min opnieuw scannen": "Scan every {} min",
    "Printerpagina openen": "Open printer page",
    "Printerdetails": "Printer details",
    "Printer installeren…": "Install printer…", "Printer installeren": "Install printer",
    "Installeren": "Install", "Naam van de wachtrij": "Queue name", "Verbinding": "Connection",
    "Instellen als mijn standaardprinter": "Set as my default printer",
    "Printerdrivers zoeken…": "Looking for printer drivers…",
    "Zonder driver via IPP (aanbevolen)": "Driverless via IPP (recommended)",
    "Kies een driver…": "Choose a driver…", "PPD-bestand kiezen…": "Choose PPD file…",
    "Geen driver: gegevens onbewerkt doorsturen": "No driver: pass data through unchanged",
    "Deze printer is al geïnstalleerd als {}. Je voegt een extra wachtrij toe.":
        "This printer is already installed as {}. You are adding another queue.",
    "Er is geen passende driver gevonden. Installeer de driver van de fabrikant of kies een "
    "PPD-bestand. Onbewerkt doorsturen werkt alleen met programma’s die de printertaal zelf "
    "maken, zoals labelsoftware.":
        "No suitable driver was found. Install the manufacturer’s driver or choose a PPD file. "
        "Passing data through unchanged only works with programs that produce the printer’s own "
        "language, such as label software.",
    "Gebruik letters, cijfers, punten, streepjes en underscores, zonder spaties.":
        "Use letters, digits, dots, hyphens and underscores, without spaces.",
    "Deze naam is al in gebruik.": "This name is already in use.",
    "Verbinding met de printer controleren…": "Checking the connection to the printer…",
    "De printer antwoordt niet op poort {}.": "The printer does not respond on port {}.",
    "Printer toevoegen. Vul zo nodig je wachtwoord in…": "Adding the printer. Enter your password if asked…",
    "Geen toestemming gekregen. Er is niets geïnstalleerd.": "Permission was not granted. Nothing was installed.",
    "Installeren mislukt.": "Installation failed.", "{} is niet gevonden.": "{} was not found.",
    "{} is geïnstalleerd als {}": "{} is installed as {}",
    "IP-adres {} gekopieerd. Kies in het Windows-venster voor een TCP/IP-adres.":
        "IP address {} copied. Choose a TCP/IP address in the Windows wizard.",
    "Kon het Windows-venster niet openen. IP-adres {} is gekopieerd.":
        "Could not open the Windows wizard. IP address {} was copied.",
    "Exporteren…": "Export…",
    "Instellingen…": "Settings…",
    "Netwerken vernieuwen": "Refresh networks",
    "Afsluiten": "Quit",
    "Filteren": "Filter",
    "Handleiding": "User manual",
    "Zoeken in de handleiding…": "Search the manual…",
    "Inhoud": "Contents",
    "Vorige": "Previous",
    "Volgende": "Next",
    "Terug naar de inhoudsopgave": "Back to the contents",
    "Vorig onderwerp": "Previous topic",
    "Volgend onderwerp": "Next topic",
    "Ctrl+F zoeken · F3 volgende treffer · Shift+F3 vorige treffer":
        "Ctrl+F search · F3 next match · Shift+F3 previous match",
    "Geen treffers": "No matches",
    "Treffer {} van {}": "Match {} of {}",
    "Aantal treffers: {}": "Matches: {}",
    "Over PrintPenguin": "About PrintPenguin",
    "Openen via {}": "Open via {}",
    "IP-adres kopiëren": "Copy IP address",
    "Details tonen": "Show details",
    "Actieve netwerkverbinding": "Active network connection",
    "Netwerk": "Network",
    "Geen netwerk": "No network",
    "Voorbeeldnetwerk": "Sample network",
    "Voorbeeldgegevens": "Sample data",
    "Administratie": "Accounts", "Balie": "Front desk", "Expeditie": "Shipping",
    "Kantoor": "Office", "Kopieerruimte": "Copy room", "Vergaderzaal": "Meeting room",
    "Eerste verdieping": "First floor", "Ontvangst": "Reception", "Magazijn": "Warehouse",
    "Kamer 1.12": "Room 1.12", "Begane grond": "Ground floor", "Atelier": "Workshop", "Zaal 2": "Room 2",
    "Voorbeeldgegevens · Netwerk en weblinks zijn uitgeschakeld": "Sample data · Network access and web links are disabled",
    "Voorbeeldgegevens · Weblinks zijn uitgeschakeld": "Sample data · Web links are disabled",
    "Filter op printer, merk, model, locatie, IP-adres of melding…":
        "Filter by printer, brand, model, location, IP address or alert…",
    "Statusfilter": "Status filter",
    "Alle printers": "All printers",
    "Met melding": "With alerts",
    "Met storing": "With errors",
    "Verbruiksartikelen": "Supplies",
    "Meldingen": "Alerts",
    "Merk": "Brand",
    "IP-adres": "IP address",
    "Locatie": "Location",
    "Serienummer": "Serial number",
    "Teller": "Counter",
    "Eigenschappen…": "Properties…",
    "Eigenschappen van {}": "Properties of {}",
    "Opdrachten in wachtrij": "Queued jobs",
    "Neemt opdrachten aan": "Accepting jobs",
    "Afdrukken in kleur": "Colour printing",
    "Dubbelzijdig": "Two-sided printing",
    "Papierladen": "Paper trays",
    "Lade {}": "Tray {}",
    "Resoluties": "Resolutions", "Pagina’s/min": "Pages/min", "Kleurenpagina’s/min": "Colour pages/min",
    "Maximale snelheid": "Maximum speed",
    "Standaardpapier": "Default media", "Beschikbaar papier": "Loaded media",
    "Papierbronnen": "Paper sources", "Bestandsformaten": "Document formats",
    "Papierformaten": "Paper sizes", "Papiersoorten": "Paper types",
    "Printertalen": "Printer languages", "Afwerking": "Finishing", "Afdrukstanden": "Print modes",
    "IPP-versies": "IPP versions", "Organisatie": "Organisation", "Afdeling": "Department",
    "Ingestelde snelheid": "Speed setting", "Zwarting": "Density", "Afdrukmethode": "Print method",
    "Labelformaat": "Label size", "Tussenruimte": "Label gap", "Sensortype": "Media sensor",
    "Na het afdrukken": "After printing", "Afscheuren": "Tear off", "Lostrekken": "Peel off", "Snijden": "Cut",
    "Netwerkinstellingen": "Network settings",
    "MAC-adres": "MAC address", "Contactpersoon": "Contact", "Tijd sinds opstarten": "Uptime",
    "Geheugen": "Memory", "Uitvoerlades": "Output trays", "Mobiel afdrukken": "Mobile printing",
    "Scannerstatus": "Scanner status", "Scankleuren": "Scan colours", "Scanformaten": "Scan formats",
    "Scannen": "Scanning",
    "Hostnaam": "Host name", "Zwart-witafdrukken": "Monochrome prints", "Kleurafdrukken": "Colour prints",
    "Dubbelzijdige afdrukken": "Two-sided prints", "Kopieën zwart-wit": "Monochrome copies",
    "Kopieën": "Copies", "Kopieën kleur": "Colour copies", "Bedieningspaneel": "Control panel",
    "Scannertypen": "Scanner inputs",
    "Scannerversie": "Scanner version", "Scanresoluties": "Scan resolutions",
    "Ja": "Yes", "Nee": "No", "Sluiten": "Close",
    "Toner / inkt": "Toner / ink",
    "Toner en inkt": "Toner and ink",
    "Webpagina": "Web page",
    "Bron": "Source",
    "Laatst gezien": "Last seen",
    "Kleur": "Colour",
    "Niveau": "Level",
    "Resterend": "Remaining",
    "Omschrijving": "Description",
    "Ernst": "Severity",
    "Melding": "Alert",
    "Informatie": "Information",
    "Selecteer een printer om de details te bekijken.": "Select a printer to see its details.",
    "Geen verbinding": "No connection",
    "Geen webpagina gevonden": "No web page found",
    "Laatste meting": "Last reading",
    "Geen niveaus gemeld": "No levels reported",
    # Status bar, filters and files
    "Geen actieve lokale IPv4-verbinding": "No active local IPv4 connection",
    "Printers zoeken op {}  ·  {} van {} adressen": "Searching for printers on {}  ·  {} of {} addresses",
    "Scannen mislukt  ·  {}": "Scan failed  ·  {}",
    "Scan gestopt": "Scan stopped",
    "{}  ·  Laatste scan om {}": "{}  ·  Last scan at {}",
    "Printers zoeken…": "Searching for printers…",
    "Verbind met je lokale netwerk en druk op F5 om te scannen.": "Connect to your local network and press F5 to scan.",
    "Geen printers gevonden.\nControleer het gekozen netwerk en de SNMP-instellingen of vul het IP-adres van de printer in.":
        "No printers found.\nCheck the selected network and SNMP settings or enter the printer’s IP address.",
    "Geen printers die aan het filter voldoen.": "No printers match the filter.",
    "Deze printers melden geen verbruiksniveaus.": "These printers do not report supply levels.",
    "Geen meldingen.": "No alerts.",
    "{} van {} printers": "{} of {} printers",
    "{} met aandachtspunt": "{} requiring attention",
    "Geen bereikbare printerpagina op poort 443 of 80.": "No printer page available on port 443 or 80.",
    "Kon de standaardbrowser niet openen.": "Could not open the default browser.",
    "Geopend in de standaardbrowser  ·  {}": "Opened in the default browser  ·  {}",
    "Printeroverzicht exporteren": "Export printer list",
    "CSV-bestand (*.csv)": "CSV file (*.csv)",
    "Overzicht opgeslagen in {}": "Printer list saved to {}",
    "Exporteren mislukt": "Export failed",
    # Settings
    "PrintPenguin instellen": "PrintPenguin settings",
    "Taal / Language": "Language / Taal",
    "Actief lokaal netwerk": "Active local network",
    "IPv4-adressen of subnetten": "IPv4 addresses or subnets",
    "Uit": "Off",
    "Leescommunity": "Read community",
    "Automatische scan elke": "Auto scan every", "Scannen bij het starten": "Scan at startup",
    "Nog niet gescand": "Not scanned yet",
    "Kies een netwerk en druk op F5 om te scannen.": "Choose a network and press F5 to scan.",
    "Laat het bereik leeg voor het gekozen netwerk. Scheid meerdere bereiken met een komma. "
    "Printers uit de printerwachtrijen van het systeem worden ook gecontroleerd. "
    "De community blijft alleen in het geheugen. "
    "SNMPv1 en v2c versturen die als leesbare tekst. Gebruik alleen een leescommunity op een vertrouwd netwerk.":
        "Leave the range blank to scan the selected network. Separate multiple ranges with a comma. "
        "Printers from the system’s print queues are checked as well. "
        "The community is kept in memory only. "
        "SNMPv1 and v2c send it in plain text. Use a read-only community on a trusted network.",
    "Annuleren": "Cancel",
    "Toepassen": "Apply",
    "Vul de leescommunity in of zet SNMP uit.": "Enter the read community or turn off SNMP.",
    "Vul een IPv4-adres of subnet in, bijvoorbeeld 192.168.1.0/24.": "Enter an IPv4 address or subnet, such as 192.168.1.0/24.",
    "Kies maximaal 4096 adressen binnen {} of een ander privé IPv4-netwerk.":
        "Choose up to 4096 addresses within {} or another private IPv4 network.",
    "Kies in totaal maximaal 4096 adressen.": "Choose up to 4096 addresses in total.",
    "Kies het IP-adres van de printer.": "Choose the printer’s IP address.",
    "Ongeldig netwerk": "Invalid network",
    # Device status and known IPP / SNMP alerts
    "Geen reactie": "No response",
    "Geen reactie bij de laatste scan": "No response during the last scan",
    "Onbekend": "Unknown",
    "Gereed": "Ready",
    "Afdrukken": "Printing",
    "Opwarmen": "Warming up",
    "Gestopt": "Stopped",
    "Storing": "Error",
    "Waarschuwing": "Warning",
    "Papier op": "Out of paper",
    "Papier nodig": "Paper required",
    "Papier bijna op": "Low paper",
    "Papier vastgelopen": "Paper jam",
    "Klep open": "Cover open",
    "Toner bijna op": "Low toner",
    "Toner of inkt bijna op": "Low toner or ink",
    "Toner of inkt op": "Out of toner or ink",
    "Afvalbak bijna vol": "Waste container almost full",
    "Afvalbak vol": "Waste container full",
    "Onderbroken": "Paused",
    "Uitvoerlade vol": "Output tray full",
    "Uitvoerlade bijna vol": "Output tray almost full",
    "Printer offline": "Printer offline",
    "Invoerlade ontbreekt": "Input tray missing",
    "Uitvoerlade ontbreekt": "Output tray missing",
    "Verbruiksartikel ontbreekt": "Supply missing",
    "Invoerlade leeg": "Input tray empty",
    "Onderhoud achterstallig": "Maintenance overdue",
    "Service nodig": "Service required",
    "Verbinding maken": "Connecting",
    "Uitgeschakeld": "Shut down",
    "Printer gestopt": "Printer stopped",
    "Ongeldig certificaat": "Invalid certificate",
    "Printer buiten gebruik": "Printer out of service",
    "Printer meldt een waarschuwing": "Printer reported a warning",
    "Printermelding {}": "Printer alert {}",
    "Een deel van de SNMP-gegevens ontbreekt": "Some SNMP data is missing",
    # Supplies
    "Zwart": "Black", "Cyaan": "Cyan", "Geel": "Yellow", "Grijs": "Grey", "Rood": "Red",
    "Inkt": "Ink", "Afvalinkt": "Waste ink", "Afvaltoner": "Waste toner",
    "Inktlint": "Ink ribbon", "Ontwikkelaar": "Developer", "Fuserolie": "Fuser oil",
    "Was": "Wax", "Waslint": "Wax ribbon", "Afvalwas": "Waste wax",
    "Coronadraad": "Corona wire", "Olielont": "Oil wick", "Reiniging": "Cleaner",
    "Reinigingskussen": "Cleaning pad", "Transferunit": "Transfer unit", "Olie-eenheid": "Oil unit",
    "Afvalwater": "Waste water", "Lijmtoevoeging": "Glue additive", "Afvalpapier": "Waste paper",
    "Bindmateriaal": "Binding supplies", "Band": "Banding supplies", "Hechtdraad": "Stitching wire",
    "Krimpfolie": "Shrink wrap", "Inpakpapier": "Paper wrap", "Nietjes": "Staples",
    "Inlegvellen": "Inserts", "Omslagen": "Covers", "Overig": "Other", "Drumeenheid": "Drum unit",
    "Onderhoudscartridge (MC)": "Maintenance cartridge (MC)",
    "Aanwezig": "Present", "Ruimte vrij": "Space available", "vrij": "free", "eenheden": "units",
    "afdrukken": "impressions", "vellen": "sheets",
    # About
    "Over {}": "About {}",
    "Bekijk de status en meldingen van je netwerkprinters en zie hoeveel inkt of toner er nog is.":
        "Check the status and alerts of your network printers and see how much ink or toner is left.",
    "Gemaakt door": "Created by",
    "met Codex (OpenAI)": "with Codex (OpenAI)",
    "Licentie": "Licence",
    "Vrije software onder de GNU General Public License, versie 3 of later.":
        "Free software under the GNU General Public License, version 3 or later.",
    "Gebouwd met Python {}, Qt {} en PySide6 {}.": "Built with Python {}, Qt {} and PySide6 {}.",
}


class Language:
    def __init__(self, code="nl"):
        self.code = "en" if code == "en" else "nl"

    def __call__(self, text, *args):
        if self.code == "en":
            text = EN.get(text, text)
        else:
            text = NL.get(text, text)
        return text.format(*args) if args else text

    def counter(self, counter):
        number, _, unit = counter.partition(" ")
        if self.code == "en" and unit in ("afdrukken", "vellen"):
            return f"{number.replace('.', ',')} {self(unit)}"
        if self.code == "en" and unit == "km":
            return counter.replace(",", ".")
        return counter

    def alert(self, message):
        prefix, _, number = message.partition(" ")
        if prefix == "Printermelding" and number.isdigit():
            return self("Printermelding {}", number)
        return self(message)

    def summary(self, printer):
        if printer.missing:
            return self("Geen reactie bij de laatste scan")
        return " · ".join(self.alert(msg) for _, msg in printer.alerts)

    def ink_text(self, printer):
        return "  ".join(f"{self(s.color or s.kind)} {s.format_reading(self)}" for s in printer.inks)

    def label(self, supply):
        if supply.label == f"{supply.kind} · {supply.color}":
            return f"{self(supply.kind)} · {self(supply.color)}"
        return self(supply.label)
