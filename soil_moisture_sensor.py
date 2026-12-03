"""Capteur d'humidité du sol (broche numérique DO sur GPIO Raspberry Pi)

Utilise un module d'humidité du sol numérique (VCC, GND, DO) branché sur une
broche GPIO du Raspberry Pi (par défaut : BCM GPIO 4 / Broche physique 7).

Câblage type (Raspberry Pi 3) :
    - VCC -> Broche 1 (3.3V)
    - GND -> Broche 9 (GND)
    - DO  -> Broche 7 (GPIO 4)
"""

try:
    import gpiozero
    from gpiozero.pins.mock import MockFactory
except ImportError:
    gpiozero = None
    MockFactory = None


class _SimulatedInputDevice:
    """Repli logiciel si gpiozero n'est pas installé (mode test hors RPi)."""

    def __init__(self, pin, pull_up=False):
        self.pin = pin
        self.pull_up = pull_up
        self.value = 1 if pull_up else 0


class SoilMoistureSensor:
    """Capteur numérique d'humidité du sol (détection de seuil sur DO).

    Arguments :
    pin:           Numéro BCM du GPIO relié à DO (par défaut : 4)
    dry_when_high: True si DO sort HIGH (1) lorsque le sol est sec (défaut : True)
    pull_up:       Mode de résistance pull interne pour DigitalInputDevice
                   (défaut : False pour qu'un fil débranché reste à LOW/sécurité)
    mock_on_fail:  Utiliser MockFactory automatiquement si GPIO indisponible
    debug:         None, bool ou pourcentage (0-100) pour simuler les mesures
    """

    def __init__(
        self,
        pin=4,
        dry_when_high=True,
        pull_up=False,
        mock_on_fail=True,
        debug=None,
    ):
        self.pin = pin
        self.dry_when_high = dry_when_high
        self.pull_up = pull_up
        self.mock_on_fail = mock_on_fail
        self.debug = debug

        self.raw = 0
        self.is_dry = False
        self.percent = 100.0
        self.device = None

        if self.debug is None:
            self._init_device()

    def _init_device(self):
        if gpiozero is None:
            if not self.mock_on_fail:
                raise ImportError("gpiozero est requis lorsque mock_on_fail=False")
            self.device = _SimulatedInputDevice(self.pin, pull_up=self.pull_up)
            return

        try:
            self.device = gpiozero.DigitalInputDevice(
                self.pin, pull_up=self.pull_up
            )
        except Exception:
            if not self.mock_on_fail:
                raise
            gpiozero.Device.pin_factory = MockFactory()
            self.device = gpiozero.DigitalInputDevice(
                self.pin, pull_up=self.pull_up
            )

    @property
    def is_simulated(self):
        if self.debug is not None:
            return True
        if isinstance(self.device, _SimulatedInputDevice):
            return True
        if MockFactory is not None and gpiozero is not None:
            return isinstance(gpiozero.Device.pin_factory, MockFactory)
        return False

    def measure(self):
        """Lit l'état du seuil numérique et renvoie le pourcentage sensor_value."""
        if self.debug is not None:
            if isinstance(self.debug, bool):
                self.is_dry = self.debug
                self.raw = int(self.is_dry if self.dry_when_high else not self.is_dry)
                self.percent = 0.0 if self.is_dry else 100.0
            else:
                self.percent = round(max(0.0, min(100.0, float(self.debug))), 2)
                self.is_dry = self.percent < 50.0
                self.raw = int(self.is_dry if self.dry_when_high else not self.is_dry)
            return {"sensor_value": self.percent}

        if self.device is None:
            self._init_device()

        self.raw = int(self.device.value)
        self.is_dry = (self.raw == 1) if self.dry_when_high else (self.raw == 0)
        self.percent = 0.0 if self.is_dry else 100.0

        return {"sensor_value": self.percent}

    def status(self):
        """Renvoie la lecture complète avec l'état de détection du seuil."""
        reading = self.measure()
        return {
            **reading,
            "is_dry": self.is_dry,
            "raw": self.raw,
            "pin": self.pin,
            "simulated": self.is_simulated,
        }

    def __str__(self):
        """Affiche un résumé lisible de l'état du capteur."""
        etat = "SEC (arrosage requis)" if self.is_dry else "HUMIDE (ok)"
        return (
            f"GPIO {self.pin} | Brut {self.raw} | "
            f"État {etat} | Humidité {self.percent}%"
        )


if __name__ == "__main__":
    from time import sleep

    sensor = SoilMoistureSensor(pin=4)

    while True:
        sensor.measure()
        print(sensor)
        sleep(1)
