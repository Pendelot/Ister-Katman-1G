from PySide6.QtCore import QObject, QRunnable, Signal
from uygulama.boru_hatti import BoruHatti


class Isaretci(QObject):
    ilerleme = Signal(str)
    bitti = Signal(str, dict)
    hata = Signal(str)


class TaraIsci(QRunnable):
    def __init__(self, pdf_yolu: str, bildirim: Isaretci):
        super().__init__()
        self.pdf_yolu = pdf_yolu
        self.bildirim = bildirim
        self.boru = BoruHatti()

    def _log(self, msg: str):
        self.bildirim.ilerleme.emit(msg)

    def run(self):
        try:
            jsonl_yolu, sayaclar = self.boru.tara_pdf(self.pdf_yolu, self._log)
            self.bildirim.bitti.emit(jsonl_yolu, sayaclar)
        except Exception as e:
            self.bildirim.hata.emit(str(e))
