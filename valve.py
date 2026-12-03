try:
    import gpiozero
    from gpiozero.pins.mock import MockFactory
except ImportError:
    gpiozero = None
    MockFactory = None
from datetime import datetime
from time import sleep


class _SimulatedOutputDevice:
    """Repli logiciel si gpiozero n'est pas installé (mode test hors RPi)."""

    def __init__(self, pin, active_high=False):
        self.pin = pin
        self.active_high = active_high
        self.value = 0

    def on(self):
        self.value = 1

    def off(self):
        self.value = 0


class Valve:
    """Électrovanne pilotée via un module relais à 1 canal.

    Câblage type (Raspberry Pi 3) :
        - VCC    -> Broche 2 ou 4 (5V)
        - GND    -> Broche 6 (GND)
        - Signal -> Broche 11 (GPIO 17)

    Paramètres :
        relay_pin:     Défaut 17 (BCM GPIO 17 / Broche physique 11)
        active_high:   Défaut False (relais actif à l'état bas). Passer à True
                       si le relais s'active à l'état haut (3.3V).
        mock_on_fail:  Défaut True. Utilise MockFactory si GPIO absent.
        debug:         Défaut False. Affiche les messages de débogage.

    Les temporisations sont bloquantes.
    """

    def __init__(
        self,
        relay_pin=17,
        active_high=False,
        mock_on_fail=True,
        debug=False,
    ):
        self.relay_pin = relay_pin
        self.active_high = active_high
        self.debug = debug

        if gpiozero is None:
            if not mock_on_fail:
                raise ImportError("gpiozero est requis lorsque mock_on_fail=False")
            if self.debug:
                print(f"{datetime.now()} | gpiozero absent. Utilisation du mode simulé.")
            self.relay = _SimulatedOutputDevice(relay_pin, active_high=active_high)
            return

        try:
            self.relay = gpiozero.DigitalOutputDevice(
                relay_pin, active_high=active_high
            )
        except Exception:
            if not mock_on_fail:
                raise
            if self.debug:
                print(f"{datetime.now()} | Erreur GPIO. Utilisation du mode simulé.")
            gpiozero.Device.pin_factory = MockFactory()
            self.relay = gpiozero.DigitalOutputDevice(
                relay_pin, active_high=active_high
            )

    def off(self):
        """Ferme immédiatement la vanne."""
        self.__off()

    def on(self, duration=None):
        """Ouvre la vanne.

        duration: Laisse la vanne ouverte si None. Si <= 0, la vanne reste fermée.
                  Sinon, attend duration secondes puis referme la vanne.
        """
        if duration is not None and duration <= 0:
            if self.debug:
                print(
                    f"{datetime.now()} | Durée <= 0 ({duration}s), la vanne reste fermée"
                )
            self.off()
            return

        self.__on()

        if duration is not None:
            if self.debug:
                print(f"{datetime.now()} | Arrosage pendant {duration} secondes")
            sleep(duration)
            self.off()

    def __off(self):
        if self.debug:
            print(f"{datetime.now()} | Fermeture de la vanne")
        self.relay.off()

    def __on(self):
        if self.debug:
            print(f"{datetime.now()} | Ouverture de la vanne")
        self.relay.on()

    def timer(self, duration):
        """Alias lisible pour ouvrir la vanne pendant duration secondes."""
        self.on(duration=duration)

    def status(self):
        """Renvoie True si la vanne est ouverte, False sinon."""
        return bool(self.relay.value)


if __name__ == "__main__":
    v = Valve(debug=True)
    v.on(duration=5)
