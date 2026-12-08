"""
einzeln.py – Hauskern läuft am PC nur einmal.

Wer zuerst startet, hält eine Sperre auf eine kleine Datei im Datenordner (das Betriebssystem gibt sie auch nach
einem Absturz wieder frei). Ein zweiter Start legt nur einen Zettel („zeig dich“) daneben und beendet sich;
das laufende Hauskern holt daraufhin sein Fenster nach vorn. Kein Netzwerk, kein offener Port.
"""
import os
import time


class Einzeln:
    def __init__(self, ordner):
        self.sperrdatei = os.path.join(ordner, "laeuft.lock")
        self.zettel = os.path.join(ordner, "zeigen.flag")
        self.fd = None

    def _versuchen(self):
        try:
            fd = os.open(self.sperrdatei, os.O_RDWR | os.O_CREAT, 0o600)  # wird nicht an Kindprozesse vererbt
        except OSError:
            return None  # Datei nicht anlegbar → lieber ohne Sperre starten als gar nicht
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        return fd

    def sperren(self, warten=0.0):
        """True = wir sind die einzige Instanz. Nach einem Update kurz warten, bis die alte weg ist."""
        ende = time.time() + warten
        while True:
            fd = self._versuchen()
            if fd is not False:
                self.fd = fd
                self._zettel_weg()  # liegengebliebenen Zettel vom letzten Mal nicht beachten
                return True
            if time.time() >= ende:
                return False
            time.sleep(0.25)

    def melden(self, warten=10.0):
        """Das laufende Hauskern bitten, sich zu zeigen. True = es hat den Zettel abgeholt."""
        try:
            with open(self.zettel, "w", encoding="ascii") as f:
                f.write("1")
        except OSError:
            return False
        ende = time.time() + warten
        while time.time() < ende:
            if not os.path.exists(self.zettel):
                return True
            time.sleep(0.2)
        return False

    def angeklopft(self):
        return os.path.exists(self.zettel) and self._zettel_weg()

    def _zettel_weg(self):
        try:
            os.remove(self.zettel)
            return True
        except OSError:
            return False

    def freigeben(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None
