import math
import sys

import requests
from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QUrl,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QMainWindow,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def fetch_pixmap(url: str) -> QPixmap | None:
    if not url:
        return None
    try:
        r = requests.get(url, timeout=5, headers={"User-Agent": "RisaAssistant/1.0 (personal desktop assistant; contact: support@inet-tech.net) python-requests"})
        r.raise_for_status()
        pm = QPixmap()
        if not pm.loadFromData(r.content):
            return None
        return pm
    except Exception as e:
        print("Image load failed:", e)
        return None


def build_wiki_pixmap(
    url: str,
    source_text: str = "Source: Wikipedia",
    img_w: int = 140,
    img_h: int = 92,
    pad_left: int = 20,
    caption_h: int = 26,
    radius: int = 14,
    border: int = 3,
    scale: int = 2,
):
    raw = fetch_pixmap(url)
    if raw is None:
        return None

    S = scale
    total_w = pad_left + img_w
    total_h = img_h + caption_h

    out = QPixmap(total_w * S, total_h * S)
    out.fill(Qt.GlobalColor.transparent)

    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    img_rect = QRectF(pad_left * S, 0, img_w * S, img_h * S)

    scaled = raw.scaled(
        img_w * S,
        img_h * S,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    sx = (scaled.width() - img_w * S) // 2
    sy = (scaled.height() - img_h * S) // 2

    clip = QPainterPath()
    clip.addRoundedRect(img_rect, radius * S, radius * S)
    p.save()
    p.setClipPath(clip)
    p.drawPixmap(int(img_rect.x()), 0, scaled, sx, sy, img_w * S, img_h * S)
    p.restore()

    inset = border * S / 2
    p.setPen(QPen(QColor(190, 190, 195, 242), border * S))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(
        img_rect.adjusted(inset, inset, -inset, -inset),
        radius * S - inset,
        radius * S - inset,
    )

    font = QFont()
    font.setFamilies(["Inter", "Segoe UI", "Arial"])
    font.setItalic(True)
    font.setPixelSize(12 * S)
    p.setFont(font)
    p.setPen(QColor("#222222"))
    p.drawText(
        QRectF(pad_left * S, (img_h + 4) * S, img_w * S, (caption_h - 4) * S),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop),
        source_text,
    )
    p.end()

    return out, total_w, total_h


class StarBadge(QWidget):
    def __init__(self, size=92, color="#A4C93A"):
        super().__init__()
        self.setFixedSize(size, size)
        self.color = QColor(color)

    def set_color(self, color: str):
        self.color = QColor(color)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        c = QPointF(w / 2, w / 2)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.color)
        p.drawEllipse(self.rect())

        p.setBrush(QColor("#000000"))
        spikes = 28
        outer = w * 0.36
        inner = w * 0.10
        half_width = math.pi / spikes * 0.45
        for i in range(spikes):
            a = 2 * math.pi * i / spikes
            r = outer if i % 2 == 0 else outer * 0.82
            tip = QPointF(c.x() + r * math.cos(a), c.y() + r * math.sin(a))
            b1 = QPointF(c.x() + inner * math.cos(a - half_width * 3),
                         c.y() + inner * math.sin(a - half_width * 3))
            b2 = QPointF(c.x() + inner * math.cos(a + half_width * 3),
                         c.y() + inner * math.sin(a + half_width * 3))
            p.drawPolygon(QPolygonF([tip, b1, b2]))
        p.drawEllipse(c, inner, inner)
        p.end()


class RisaAssistantPopup(QMainWindow):
    text_submitted = Signal(str)

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.popup_width = 540
        self.content_width = self.popup_width - 20 - 60
        self.font_style = "font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif;"
        self._img_counter = 0

        self.main_container = QWidget(self)
        self.main_layout = QVBoxLayout(self.main_container)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(18)

        self.content_card = QWidget()
        self.content_card.setObjectName("ContentCard")
        self.content_layout = QVBoxLayout(self.content_card)
        self.content_layout.setContentsMargins(30, 10, 30, 12)
        self.content_view = QTextBrowser()
        self.content_view.setFrameShape(QTextBrowser.Shape.NoFrame)
        self.content_view.setStyleSheet("QTextBrowser { background: transparent; border: none; }")
        self.content_view.viewport().setAutoFillBackground(False)
        self.content_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content_view.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.content_view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.content_view.setFixedWidth(self.content_width)
        self.content_view.document().setDocumentMargin(0)
        self.content_layout.addWidget(self.content_view)
        self.main_layout.addWidget(self.content_card)

        self.badge = StarBadge(92, "#888888")
        self.main_layout.addWidget(self.badge, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type to RISA...")
        self.input_field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input_field.setFrame(False)
        self.input_field.setFixedSize(500, 62)
        self.input_field.returnPressed.connect(self._on_text_submitted)
        self.main_layout.addWidget(self.input_field, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.setCentralWidget(self.main_container)

        self.setStyleSheet("""
            QWidget#ContentCard {
                background-color: rgba(244, 244, 246, 0.94);
                border: 3px solid rgba(190, 190, 195, 0.95);
                border-radius: 34px;
            }
            QLineEdit {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                            stop:0 rgba(228, 236, 248, 0.95),
                            stop:1 rgba(246, 246, 248, 0.95));
                border: none;
                border-radius: 31px;
                color: #000000;
                font-family: 'Inter', 'Segoe UI', Arial, sans-serif;
                font-size: 18px;
                padding: 0 20px;
                placeholder-text-color: #333333;
            }
        """)

        self.content_card.hide()
        self.anim = None
        self.set_listening_state("idle")

    def _on_text_submitted(self):
        text = self.input_field.text().strip()
        if text:
            self.input_field.clear()
            self.text_submitted.emit(text)

    def set_listening_state(self, state: str):
        if state == "idle":
            self.badge.set_color("#888888")
            self.input_field.setPlaceholderText("Say 'Hey Risa' or type...")
        elif state == "active":
            self.badge.set_color("#A4C93A")
            self.input_field.setPlaceholderText("Type to RISA...")
        elif state == "thinking":
            self.badge.set_color("#4aa3df")
            self.input_field.setPlaceholderText("Thinking...")

    def update_layout_and_animate(self):
        was_visible = self.isVisible()
        old_bottom = self.y() + self.height()

        self.setFixedWidth(self.popup_width)
        self.adjustSize()
        self.resize(self.popup_width, self.sizeHint().height())

        if was_visible:
            self.move(self.x(), old_bottom - self.height())

        self.animate_popup(self.height())

    def _register_image(self, pixmap: QPixmap | None) -> str | None:
        if pixmap is None:
            return None
        self._img_counter += 1
        name = f"risa_img_{self._img_counter}"
        self.content_view.document().addResource(
            QTextDocument.ResourceType.ImageResource, QUrl(name), pixmap
        )
        return name

    def _set_content(self, html: str):
        doc = self.content_view.document()
        doc.setDocumentMargin(0)
        self.content_view.setHtml(html)
        doc.setTextWidth(self.content_width)
        self.content_view.setFixedHeight(int(math.ceil(doc.size().height())) + 4)

    def show_initial_input(self):
        self.content_card.hide()
        self.input_field.setFocus()
        self.update_layout_and_animate()

    def show_thinking(self, prompt_text: str):
        html_content = f"""
        <div style="{self.font_style} color: #111111; font-size: 16px; font-weight: 500; line-height: 140%;">
            <span style="color: #000000; font-size: 12px; font-weight: bold; text-transform: uppercase; letter-spacing: 1px;">Risa • Asking AI...</span><br>
            <div style="padding-top: 6px; color: #555555; font-style: italic;">"{prompt_text}"</div>
            <div style="padding-top: 10px; font-size: 14px; color: #ff8c00; font-weight: bold;">✹ Thinking...</div>
        </div>
        """
        self._set_content(html_content)
        self.content_card.show()
        self.update_layout_and_animate()

    def display_command_card(self, mode: str, data: dict = None):
        if data is None:
            data = {}

        html_content = ""

        if mode == "weather":
            html_content = f"""
            <table width='100%' cellspacing='0' cellpadding='0' style="{self.font_style}">
                <tr>
                    <td valign='middle'>
                        <div style='font-size: 48px; font-weight: 400; color: #111111; line-height: 100%;'>{data.get('temp', '72')}°</div>
                        <div style='font-size: 15px; color: #111111; margin-top: 4px;'>{data.get('condition', 'Sunny')}</div>
                    </td>
                    <td align='right' valign='middle'>
                        <div style='font-size: 14px; color: #222222; font-weight: 500;'>{data.get('humidity', '55')}% Humidity</div>
                        <div style='font-size: 12px; color: #888888; margin-top: 2px;'>{data.get('high', '85')}°High &nbsp;&nbsp; {data.get('low', '63')}°Low</div>
                        <div style='font-size: 15px; color: #111111; margin-top: 4px;'>{data.get('location', 'Bridgewater NJ')}</div>
                    </td>
                </tr>
            </table>
            """
        elif mode == "time":
            html_content = f"""
            <table width='100%' cellspacing='0' cellpadding='0' style="{self.font_style}">
                <tr>
                    <td valign='middle'>
                        <div style='font-size: 48px; font-weight: 400; color: #111111; line-height: 100%;'>{data.get('time', '3:30 PM')}</div>
                    </td>
                    <td align='right' valign='middle'>
                        <div style='font-size: 14px; color: #222222; font-weight: 500;'>{data.get('day', '')}</div>
                        <div style='font-size: 12px; color: #888888; margin-top: 2px;'>{data.get('date', '')}</div>
                    </td>
                </tr>
            </table>
            """
        elif mode == "general":
            html_content = f"""
            <div style="{self.font_style} color: #111111; font-size: 16px; font-weight: 500; line-height: 145%;">
                <span style="color: #666666; font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 1px;">Risa Assistant</span><br>
                <div style="padding-top: 6px;">{data.get('text', '')}</div>
            </div>
            """
        elif mode == "wikipedia":
            subtitle = data.get('subtitle', '')
            title = data.get('title', '')
            text = data.get('text', '')

            built = build_wiki_pixmap(data.get('imgURL', ''))
            img_tag = ""
            if built:
                pm, w, h = built
                name = self._register_image(pm)
                img_tag = f"""
                    <img src="{name}" width="{w}" height="{h}" align="right" style="float: right;">
                """

            subtitle_html = (
                f'<div style="font-size: 15px; color: #111111;">{img_tag}{subtitle}</div>'
                if subtitle else ""
            )
            title_html = f"""
                <div style="font-size: 30px; color: #111111; line-height: 100%; letter-spacing: -0.08em;">
                {"" if subtitle else img_tag}{title}</div>
            """

            html_content = f"""
            <div style="{self.font_style} color: #111111;">
                {subtitle_html}
                {title_html}
                <div style="font-size: 10px; font-style: italic; color: #111111; line-height: 139%; margin-top: 5px;">{text}</div>
            </div>
            """

        if html_content:
            self._set_content(html_content)
            self.content_card.show()
            self.update_layout_and_animate()

    def animate_popup(self, current_height):
        screen = QApplication.primaryScreen()
        screen_geom = screen.availableGeometry()

        self.end_x = screen_geom.left() + int((screen_geom.width() - self.popup_width) / 2)
        self.end_y = screen_geom.bottom() - current_height - 25
        self.start_y = screen_geom.bottom() + 50

        if self.anim and self.anim.state() == QPropertyAnimation.State.Running:
            self.anim.stop()

        if not self.isVisible():
            self.move(self.end_x, self.start_y)
            self.show()

        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(350)
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(QPoint(self.end_x, self.end_y))
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

    def changeEvent(self, event):
        if event.type() == event.Type.ActivationChange and not self.isActiveWindow():
            self.hide()
        super().changeEvent(event)


if __name__ == "__main__":
    print("risa ui, please run main.py instead")
    sys.exit(app.exec())