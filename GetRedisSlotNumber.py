#!/usr/bin/env python3

import sys
import binascii
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QPlainTextEdit, QTextEdit
)
from PyQt5.QtGui import QColor, QPainter, QTextFormat, QTextCursor
from PyQt5.QtCore import QRect, Qt, QSize


class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.code_editor = editor

    def sizeHint(self):
        return QSize(self.code_editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.code_editor.line_number_area_paint_event(event)


class CodeEditor(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self._highlight_color = QColor("#ffffcc")  # 기본 노란색
        self.lineNumberArea = LineNumberArea(self)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)

        self.update_line_number_area_width(0)
        self.highlight_current_line()

    def set_highlight_color(self, color_hex: str):
        self._highlight_color = QColor(color_hex)

    def line_number_area_width(self):
        digits = len(str(max(1, self.blockCount())))
        return 10 + self.fontMetrics().width('9') * digits

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.lineNumberArea.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def update_line_number_area(self, rect, dy):
        if dy:
            self.lineNumberArea.scroll(0, dy)
        else:
            self.lineNumberArea.update(0, rect.y(), self.lineNumberArea.width(), rect.height())

        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.lineNumberArea)
        painter.fillRect(event.rect(), QColor("#eeeeee"))

        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(blockNumber + 1)
                painter.setPen(Qt.black)
                painter.drawText(
                    0, top,
                    self.lineNumberArea.width() - 5,
                    self.fontMetrics().height(),
                    Qt.AlignRight,
                    number
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            blockNumber += 1

    def highlight_line(self, line_number: int):
        extraSelections = []
        if 0 <= line_number < self.blockCount():
            block = self.document().findBlockByNumber(line_number)
            cursor = QTextCursor(block)
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(self._highlight_color)
            selection.format.setProperty(QTextFormat.FullWidthSelection, True)
            selection.cursor = cursor
            selection.cursor.clearSelection()
            extraSelections.append(selection)
        self.setExtraSelections(extraSelections)

    def highlight_current_line(self):
        self.highlight_line(self.get_current_line_number())

    def get_current_line_number(self):
        return self.textCursor().blockNumber()

    # 붙여넣기 시 서식 제거
    def insertFromMimeData(self, source):
        self.insertPlainText(source.text())


class RedisSlotApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔧 Redis 슬롯 계산기 (라인 동기 하이라이트)")
        self.setGeometry(100, 100, 1000, 600)

        self.input_text = CodeEditor()
        self.input_text.setPlaceholderText("여기에 {UUID} 값을 줄바꿈으로 입력하세요")
        self.input_text.set_highlight_color("#ffffcc")  # 노란색

        self.output_text = CodeEditor()
        self.output_text.setReadOnly(True)
        self.output_text.setStyleSheet("background-color: #f4f4f4;")
        self.output_text.set_highlight_color("#cceeff")  # 하늘색

        self.calc_button = QPushButton("🧮 계산하기")
        self.calc_button.setStyleSheet("font-size: 14px; padding: 8px 20px;")
        self.calc_button.clicked.connect(self.calculate_slots)

        self.input_text.cursorPositionChanged.connect(self.sync_highlight_with_output)

        h_layout = QHBoxLayout()
        h_layout.addWidget(self.input_text)
        h_layout.addWidget(self.output_text)

        v_layout = QVBoxLayout()
        v_layout.addLayout(h_layout)
        v_layout.addWidget(self.calc_button)

        self.setLayout(v_layout)

    def calculate_slots(self):
        text = self.input_text.toPlainText().strip()
        lines = text.splitlines()
        results = []

        for line in lines:
            key = line.strip().replace("{", "").replace("}", "")
            if key:
                crc16 = binascii.crc_hqx(key.encode("utf-8"), 0)
                slot = crc16 % 16384
                results.append(f"{key} → CRC16: {crc16}, Redis Slot: {slot}")

        self.output_text.setPlainText("\n".join(results))
        self.sync_highlight_with_output()

    def sync_highlight_with_output(self):
        line_num = self.input_text.get_current_line_number()
        self.input_text.highlight_line(line_num)
        self.output_text.highlight_line(line_num)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RedisSlotApp()
    window.show()
    sys.exit(app.exec_())
