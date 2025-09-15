import sys
from PySide6.QtWidgets import QApplication
from arayuz.ana_pencere import AnaPencere
from arayuz.tema import uygula_koyu_tema
from arayuz.gorunum_yoneticisi import GorunumYoneticisi

def baslat():
    app = QApplication(sys.argv)
    uygula_koyu_tema(app)
    pencere = AnaPencere()
    GorunumYoneticisi().uygula(pencere)
    pencere.show()
    ekran = app.primaryScreen().availableGeometry().center()
    geo = pencere.frameGeometry()
    geo.moveCenter(ekran)
    pencere.move(geo.topLeft())
    sys.exit(app.exec())

if __name__ == "__main__":
    baslat()
