from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem


class WordWrapDelegate(QStyledItemDelegate):
    def paint(self, painter, option: QStyleOptionViewItem, index):
        opt = QStyleOptionViewItem(option)
        opt.wrapText = True
        super().paint(painter, opt, index)

    def sizeHint(self, option: QStyleOptionViewItem, index):
        opt = QStyleOptionViewItem(option)
        opt.wrapText = True
        s = super().sizeHint(opt, index)
        if s.height() > 200:
            s.setHeight(200)
        return s
