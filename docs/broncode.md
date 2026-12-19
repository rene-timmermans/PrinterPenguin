# PrinterPenguin vanuit de broncode starten

[Terug naar de hoofdpagina](../README.md)

PrinterPenguin is ook vanuit de broncode te starten op Linux. Je hebt Python 3.11 of nieuwer,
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
