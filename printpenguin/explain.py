"""Plain-language meaning of an alert and what the user can do about it."""
from .i18n import EN

# Keyed by the English text of the alert: what it means, and what to do.
PAPER = "Add paper to the tray and check that the paper guides touch the stack."
COVER = "Close all covers and doors firmly. Remove any paper or cartridge that is in the way."
SUPPLY = "Open the Supplies tab to see which cartridge or tank it is, and keep a new one ready."
CHECK = "Look at the printer’s display or open the printer page for the exact cause."
EXPLANATIONS = {
    "Low paper": ("A paper tray is almost empty. The printer still works.", PAPER),
    "Out of paper": ("The printer cannot continue because a paper tray is empty.", PAPER),
    "Input tray empty": ("One of the paper trays is empty. The printer can still use other trays.", PAPER),
    "Paper required": ("The printer is waiting for paper of the right size or type.",
                       "Load the paper that the print job asks for. The printer’s display usually shows the size."),
    "Paper jam": ("Paper is stuck in the printer, so printing has stopped.",
                  "Open the covers and gently pull the paper out in the direction it normally travels. "
                  "Check for torn pieces and close everything again."),
    "Cover open": ("A cover or door is open. The printer waits until it is closed.", COVER),
    "Low toner": ("The toner is almost used up. The printer still works.", SUPPLY),
    "Low toner or ink": ("One of the colours is almost used up. The printer still works.", SUPPLY),
    "Out of toner or ink": ("One of the colours is used up. The printer may refuse to print.",
                            "Open the Supplies tab to see which colour it is. Replace the cartridge or refill the tank."),
    "Supply missing": ("The printer does not detect a cartridge or another supply.",
                       "Check that all cartridges are present and click firmly into place."),
    "Waste container almost full": ("The container for waste toner or ink is almost full. The printer still works.",
                                    "Keep a new container or maintenance cartridge ready."),
    "Waste container full": ("The container for waste toner or ink is full. The printer may refuse to print.",
                             "Replace the container or maintenance cartridge."),
    "Output tray almost full": ("The tray with printed pages is almost full.", "Take the printed pages out of the tray."),
    "Output tray full": ("The printer waits because the tray with printed pages is full.",
                         "Take the printed pages out of the tray."),
    "Input tray missing": ("A paper tray is not in the printer or not fully closed.", "Push the paper tray in until it clicks."),
    "Output tray missing": ("The tray for printed pages is missing or not in place.", "Put the output tray back in place."),
    "Maintenance overdue": ("The printer indicates that planned maintenance has not been carried out yet.",
                            "Check on the printer page which part needs maintenance or contact your supplier."),
    "Service required": ("The printer reports a fault that may need a technician.",
                         "Turn the printer off and on again. If the alert returns, contact your supplier."),
    "Printer offline": ("The printer reports that it is not ready to receive jobs.",
                        "Check on the printer whether it is set to online and connected to the network."),
    "Paused": ("The printer has been paused. Jobs wait until it is resumed.", "Resume printing on the printer or on its printer page."),
    "Connecting": ("A connection to the printer is being made.", "Wait a moment and scan again."),
    "Shut down": ("The printer is turned off or shutting down.", "Turn the printer on and scan again."),
    "Printer stopped": ("The printer has stopped and does not process jobs. It gave no further reason.", CHECK),
    "Printer out of service": ("The printer reports that it cannot be used. It gave no further reason.", CHECK),
    "Printer reported a warning": ("Something needs attention, but the printer did not say what.", CHECK),
    "Invalid certificate": ("The security certificate of the printer could not be verified.",
                            "Check the date and time on the printer and renew the certificate on the printer page."),
    "Some SNMP data is missing": ("The printer answered only part of the questions, so some values may be missing. "
                                  "This is not a fault in the printer.", "Scan again to complete the data."),
    "No response during the last scan": ("The printer was found earlier but did not answer the last scan. "
                                         "The values shown are from the last time it was seen.",
                                         "Check that the printer is on, not asleep and connected to the network. Then scan again."),
}
UNKNOWN = ("The printer sent this alert itself. PrintPenguin has no further explanation for it.",
           "Look up the text or code in the printer’s manual, or open the printer page for more information.")


def explain(t, message):
    """Return the meaning and the advice in the language of the interface."""
    return tuple(t(text) for text in EXPLANATIONS.get(EN.get(message, message), UNKNOWN))
