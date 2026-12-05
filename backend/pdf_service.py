from io import BytesIO
from pathlib import Path
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    KeepTogether,
)


# ==========================================
# 1. CẤU HÌNH
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

UPLOAD_DIR = (
    BASE_DIR / "uploads" / "analysis"
).resolve()

GRADCAM_DIR = (
    BASE_DIR / "uploads" / "gradcam"
).resolve()

TEAL = colors.HexColor("#0F766E")
NAVY = colors.HexColor("#123344")
LIGHT = colors.HexColor("#F0F7F7")
BORDER = colors.HexColor("#DCE7E7")
GRAY = colors.HexColor("#64748B")

VN_TZ = timezone(timedelta(hours=7))


# ==========================================
# 2. FONT TIẾNG VIỆT
# ==========================================

def register_fonts():
    font_dir = Path(
        os.environ.get("WINDIR", r"C:\Windows")
    ) / "Fonts"

    regular = font_dir / "arial.ttf"
    bold = font_dir / "arialbd.ttf"

    if not regular.is_file() or not bold.is_file():
        raise RuntimeError(
            "Không tìm thấy font Arial hỗ trợ tiếng Việt"
        )

    if "ReportArial" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("ReportArial", str(regular))
        )

    if "ReportArialBold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("ReportArialBold", str(bold))
        )


# ==========================================
# 3. ĐỊNH DẠNG DỮ LIỆU
# ==========================================

def format_value(value):
    if value is None or value == "":
        return "Chưa có dữ liệu"

    return str(value)


def format_probability(value):
    if value is None:
        return "Chưa có dữ liệu"

    try:
        number = float(value)

        if not 0 <= number <= 1:
            return "Dữ liệu không hợp lệ"

        return f"{number * 100:.2f}%"

    except (ValueError, TypeError):
        return "Dữ liệu không hợp lệ"


def format_datetime(value):
    if value is None:
        return "Chưa có dữ liệu"

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.astimezone(VN_TZ).strftime(
            "%d/%m/%Y %H:%M:%S"
        )

    return str(value)


def get_prediction_text(value):
    if value == "Parasitized":
        return "Parasitized - AI dự đoán có ký sinh trùng"

    if value == "Uninfected":
        return "Uninfected - AI dự đoán không có ký sinh trùng"

    return format_value(value)


# ==========================================
# 4. KIỂM TRA ĐƯỜNG DẪN ẢNH AN TOÀN
# ==========================================

def resolve_image_path(image_path, allowed_dir):
    if not image_path:
        return None

    try:
        path = Path(image_path)

        if path.is_absolute():
            candidates = [path]
        else:
            candidates = [
                PROJECT_DIR / path,
                BASE_DIR / path,
                allowed_dir / path,
            ]

        for candidate in candidates:
            resolved = candidate.resolve()

            if not resolved.is_relative_to(allowed_dir):
                continue

            if resolved.is_file():
                return resolved

        return None

    except (OSError, ValueError, TypeError, RuntimeError):
        return None


def resolve_analysis_image(image_path):
    return resolve_image_path(
        image_path,
        UPLOAD_DIR
    )


def resolve_gradcam_image(image_path):
    return resolve_image_path(
        image_path,
        GRADCAM_DIR
    )


# ==========================================
# 5. TẠO HÌNH ẢNH PDF
# ==========================================

def create_pdf_image(
    image_path,
    max_width=135,
    max_height=110
):
    if not image_path:
        return None

    try:
        reader = ImageReader(str(image_path))

        width, height = reader.getSize()

        if width <= 0 or height <= 0:
            return None

        scale = min(
            max_width / width,
            max_height / height
        )

        image = Image(
            str(image_path),
            width=width * scale,
            height=height * scale
        )

        image.hAlign = "CENTER"

        return image

    except Exception:
        return None


# ==========================================
# 6. TẠO BÁO CÁO PDF
# ==========================================

def create_analysis_pdf(record):
    register_fonts()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=28,
        bottomMargin=48,
        title="MALARIA VISION AI - Bao cao phan tich",
        author="MALARIA VISION AI",
    )

    title_style = ParagraphStyle(
        name="ReportTitle",
        fontName="ReportArialBold",
        fontSize=22,
        leading=26,
        textColor=TEAL,
        alignment=TA_CENTER,
    )

    subtitle_style = ParagraphStyle(
        name="ReportSubtitle",
        fontName="ReportArial",
        fontSize=10,
        leading=13,
        textColor=NAVY,
        alignment=TA_CENTER,
    )

    heading_style = ParagraphStyle(
        name="ReportHeading",
        fontName="ReportArialBold",
        fontSize=12,
        leading=16,
        textColor=TEAL,
        spaceBefore=7,
        spaceAfter=5,
        keepWithNext=True,
    )

    normal_style = ParagraphStyle(
        name="ReportNormal",
        fontName="ReportArial",
        fontSize=9,
        leading=12,
        textColor=NAVY,
    )

    label_style = ParagraphStyle(
        name="ReportLabel",
        fontName="ReportArialBold",
        fontSize=9,
        leading=12,
        textColor=NAVY,
    )

    image_label_style = ParagraphStyle(
        name="ImageLabel",
        fontName="ReportArialBold",
        fontSize=9,
        leading=12,
        textColor=NAVY,
        alignment=TA_CENTER,
    )

    caption_style = ParagraphStyle(
        name="ReportCaption",
        fontName="ReportArial",
        fontSize=8,
        leading=11,
        textColor=GRAY,
        alignment=TA_CENTER,
    )

    story = []

    content_width = document.width - 12

    def paragraph(value, style=normal_style):
        return Paragraph(
            escape(format_value(value)),
            style
        )

    def add_table(rows):
        data = [
            [
                paragraph(label, label_style),
                paragraph(value)
            ]
            for label, value in rows
        ]

        table = Table(
            data,
            colWidths=[
                150,
                content_width - 150
            ],
            hAlign="CENTER",
        )

        table.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0), (0, -1),
                LIGHT
            ),
            (
                "GRID",
                (0, 0), (-1, -1),
                0.5, BORDER
            ),
            (
                "VALIGN",
                (0, 0), (-1, -1),
                "MIDDLE"
            ),
            (
                "LEFTPADDING",
                (0, 0), (-1, -1), 8
            ),
            (
                "RIGHTPADDING",
                (0, 0), (-1, -1), 8
            ),
            (
                "TOPPADDING",
                (0, 0), (-1, -1), 4
            ),
            (
                "BOTTOMPADDING",
                (0, 0), (-1, -1), 4
            ),
        ]))

        story.append(table)
        story.append(Spacer(1, 4))

    # ======================================
    # TIÊU ĐỀ
    # ======================================

    story.append(
        Paragraph(
            "MALARIA VISION AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Hệ thống AI hỗ trợ nghiên cứu ký sinh trùng sốt rét",
            subtitle_style
        )
    )

    story.append(Spacer(1, 7))

    story.append(
        Paragraph(
            "BÁO CÁO KẾT QUẢ PHÂN TÍCH AI",
            subtitle_style
        )
    )

    story.append(Spacer(1, 5))

    # ======================================
    # I. THÔNG TIN LẦN PHÂN TÍCH
    # ======================================

    story.append(
        Paragraph(
            "I. THÔNG TIN LẦN PHÂN TÍCH",
            heading_style
        )
    )

    add_table([
        (
            "Mã phân tích",
            record.get("AnalysisID")
        ),
        (
            "Mã bệnh nhân",
            record.get("PatientCode")
        ),
        (
            "Họ và tên",
            record.get("PatientName")
        ),
        (
            "Tuổi",
            record.get("PatientAge")
        ),
        (
            "Giới tính",
            record.get("PatientGender")
        ),
        (
            "Ngày lấy mẫu",
            record.get("SampleDate")
        ),
        (
            "Ngày phân tích",
            format_datetime(
                record.get("AnalyzedAt")
            )
        ),
        (
            "Người phân tích",
            record.get("AccountName")
            or record.get("AccountEmail")
        ),
    ])

    # ======================================
    # II. KẾT QUẢ DỰ ĐOÁN AI
    # ======================================

    story.append(
        Paragraph(
            "II. KẾT QUẢ DỰ ĐOÁN AI",
            heading_style
        )
    )

    add_table([
        (
            "Kết quả dự đoán",
            get_prediction_text(
                record.get("Prediction")
            )
        ),
        (
            "Điểm dự đoán",
            format_probability(
                record.get("Confidence")
            )
        ),
        (
            "Điểm Parasitized",
            format_probability(
                record.get("ParasitizedProbability")
            )
        ),
        (
            "Điểm Uninfected",
            format_probability(
                record.get("UninfectedProbability")
            )
        ),
        (
            "Mô hình AI",
            record.get("ModelName")
        ),
        (
            "Phiên bản",
            record.get("ModelVersion")
        ),
    ])

    # ======================================
    # III. HÌNH ẢNH VÀ GRAD-CAM
    # ======================================

    gradcam = record.get("GradCAM") or {}

    original_path = resolve_analysis_image(
        record.get("ImagePath")
    )

    heatmap_path = resolve_gradcam_image(
        gradcam.get("heatmap_path")
    )

    overlay_path = resolve_gradcam_image(
        gradcam.get("overlay_path")
    )

    original_image = create_pdf_image(
        original_path
    )

    heatmap_image = create_pdf_image(
        heatmap_path
    )

    overlay_image = create_pdf_image(
        overlay_path
    )

    image_section = [
        Paragraph(
            "III. HÌNH ẢNH VÀ GIẢI THÍCH GRAD-CAM",
            heading_style
        )
    ]

    if original_image or heatmap_image or overlay_image:

        image_data = [
            [
                paragraph(
                    "Ảnh gốc",
                    image_label_style
                ),
                paragraph(
                    "Bản đồ nhiệt",
                    image_label_style
                ),
                paragraph(
                    "Ảnh chồng nhiệt",
                    image_label_style
                ),
            ],
            [
                original_image or paragraph(
                    "Không có ảnh",
                    caption_style
                ),
                heatmap_image or paragraph(
                    "Chưa có Grad-CAM",
                    caption_style
                ),
                overlay_image or paragraph(
                    "Chưa có Grad-CAM",
                    caption_style
                ),
            ],
        ]

        image_table = Table(
            image_data,
            colWidths=[
                content_width / 3
            ] * 3,
            hAlign="CENTER",
        )

        image_table.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0), (-1, 0),
                LIGHT
            ),
            (
                "GRID",
                (0, 0), (-1, -1),
                0.5, BORDER
            ),
            (
                "ALIGN",
                (0, 0), (-1, -1),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0), (-1, -1),
                "MIDDLE"
            ),
            (
                "TOPPADDING",
                (0, 0), (-1, -1), 5
            ),
            (
                "BOTTOMPADDING",
                (0, 0), (-1, -1), 5
            ),
        ]))

        image_section.append(image_table)
        image_section.append(Spacer(1, 4))

        image_section.append(
            paragraph(
                record.get("ImageName"),
                caption_style
            )
        )

    else:
        image_section.append(
            paragraph(
                "Ảnh gốc và ảnh Grad-CAM không khả dụng."
            )
        )

    if gradcam:
        image_section.append(Spacer(1, 4))

        target_layer = format_value(
            gradcam.get("target_layer")
        )

        target_class = format_value(
            gradcam.get("target_class")
        )

        processing_time = format_value(
            gradcam.get("processing_time_ms")
        )

        image_section.append(
            paragraph(
                f"Lớp mục tiêu: {target_layer} | "
                f"Lớp dự đoán: {target_class} | "
                f"Thời gian xử lý: {processing_time} ms"
            )
        )

        if heatmap_image or overlay_image:
            image_section.append(Spacer(1, 3))

            image_section.append(
                paragraph(
                    "Grad-CAM trực quan hóa vùng ảnh "
                    "có ảnh hưởng tương đối đến dự đoán. "
                    "Màu đỏ biểu thị mức đóng góp cao, "
                    "màu vàng biểu thị mức trung gian, "
                    "màu xanh biểu thị mức thấp. "
                    "Bản đồ nhiệt không xác nhận vị trí "
                    "ký sinh trùng."
                )
            )
        else:
            image_section.append(
                paragraph(
                    "Có bản ghi Grad-CAM nhưng "
                    "không đọc được hình ảnh đã lưu."
                )
            )

    else:
        image_section.append(
            paragraph(
                "Chưa có kết quả Grad-CAM "
                "cho lần phân tích này."
            )
        )

    story.append(
        KeepTogether(image_section)
    )

    # ======================================
    # IV. LƯU Ý CHUYÊN MÔN
    # ======================================

    warning_section = [
        Paragraph(
            "IV. LƯU Ý CHUYÊN MÔN",
            heading_style
        ),

        paragraph(
            "Kết quả AI chỉ phục vụ nghiên cứu và học tập. "
            "Không thay thế xét nghiệm, chẩn đoán hoặc "
            "quyết định điều trị của nhân viên y tế. "
            "Điểm dự đoán của mô hình không phải xác suất "
            "bệnh nhân mắc bệnh sốt rét. "
            "Mô hình chỉ được sử dụng với ảnh kính hiển vi "
            "tế bào máu đơn lẻ phù hợp."
        ),

        Spacer(1, 5),

        paragraph(
            "Thời gian xuất báo cáo: "
            + datetime.now(VN_TZ).strftime(
                "%d/%m/%Y %H:%M:%S"
            )
        ),
    ]

    story.append(
        KeepTogether(warning_section)
    )

    # ======================================
    # CHÂN TRANG
    # ======================================

    def draw_footer(canvas, doc):
        canvas.saveState()

        canvas.setStrokeColor(BORDER)

        canvas.line(
            36,
            37,
            A4[0] - 36,
            37
        )

        canvas.setFont(
            "ReportArial",
            8
        )

        canvas.setFillColor(NAVY)

        canvas.drawString(
            36,
            24,
            "MALARIA VISION AI - Báo cáo nghiên cứu"
        )

        canvas.drawRightString(
            A4[0] - 36,
            24,
            f"Trang {doc.page}"
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer,
    )

    buffer.seek(0)

    return buffer


# ==========================================
# 7. BÁO CÁO THỐNG KÊ NÂNG CAO
# ==========================================

def _draw_pie_chart(path, parasitized, uninfected):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (560, 330), "white")
    draw = ImageDraw.Draw(image)
    total = parasitized + uninfected
    if total <= 0:
        draw.text((180, 150), "Chưa có dữ liệu", fill="#64748B")
        image.save(path, format="PNG")
        return

    left, top, right, bottom = 60, 25, 300, 265
    parasitized_angle = 360.0 * parasitized / total
    draw.pieslice((left, top, right, bottom), start=270, end=270 + parasitized_angle, fill="#D56A6A", outline="white")
    draw.pieslice((left, top, right, bottom), start=270 + parasitized_angle, end=630, fill="#48A58E", outline="white")

    parasitized_rate = parasitized * 100.0 / total
    uninfected_rate = uninfected * 100.0 / total
    draw.text((330, 75), "Parasitized", fill="#B94B4E")
    draw.text((330, 100), f"{parasitized} lượt ({parasitized_rate:.2f}%)", fill="#1F2937")
    draw.text((330, 145), "Uninfected", fill="#087E8B")
    draw.text((330, 170), f"{uninfected} lượt ({uninfected_rate:.2f}%)", fill="#1F2937")
    image.save(path, format="PNG")


def _draw_line_chart(path, series):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (560, 330), "white")
    draw = ImageDraw.Draw(image)
    if not series:
        draw.text((180, 150), "Chưa có dữ liệu", fill="#64748B")
        image.save(path, format="PNG")
        return

    left, top, right, bottom = 55, 30, 530, 285
    max_value = max([int(item.get("count") or 0) for item in series] or [1])
    max_value = max(max_value, 1)
    draw.line((left, bottom, right, bottom), fill="#CBD5E1", width=2)
    draw.line((left, top, left, bottom), fill="#CBD5E1", width=2)

    for tick in range(5):
        y = bottom - tick * (bottom - top) / 4
        value = tick * max_value / 4
        draw.line((left, y, right, y), fill="#E5ECEC", width=1)
        draw.text((8, y - 7), f"{value:.0f}", fill="#64748B")

    points = []
    if len(series) == 1:
        xs = [left + (right - left) / 2]
    else:
        xs = [left + i * (right - left) / (len(series) - 1) for i in range(len(series))]
    for x, item in zip(xs, series):
        value = int(item.get("count") or 0)
        y = bottom - value / max_value * (bottom - top)
        points.append((x, y))
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill="#087E8B", outline="#087E8B")
        draw.text((x - 18, bottom + 8), str(item.get("period", "")), fill="#64748B")
    if len(points) > 1:
        draw.line(points, fill="#087E8B", width=4)
    image.save(path, format="PNG")


def _draw_bar_chart(path, prediction_series):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (560, 330), "white")
    draw = ImageDraw.Draw(image)
    if not prediction_series:
        draw.text((180, 150), "Chưa có dữ liệu", fill="#64748B")
        image.save(path, format="PNG")
        return

    left, top, right, bottom = 55, 30, 530, 285
    max_value = max([int(item.get("parasitized") or 0) + int(item.get("uninfected") or 0) for item in prediction_series] or [1])
    max_value = max(max_value, 1)
    draw.line((left, bottom, right, bottom), fill="#CBD5E1", width=2)
    draw.line((left, top, left, bottom), fill="#CBD5E1", width=2)

    count = len(prediction_series)
    group_width = (right - left) / max(count, 1)
    bar_width = min(28, group_width * 0.28)
    for i, item in enumerate(prediction_series):
        center = left + group_width * (i + 0.5)
        parasitized = int(item.get("parasitized") or 0)
        uninfected = int(item.get("uninfected") or 0)
        p_height = parasitized / max_value * (bottom - top)
        u_height = uninfected / max_value * (bottom - top)
        draw.rectangle((center - bar_width - 2, bottom - p_height, center - 2, bottom), fill="#D56A6A")
        draw.rectangle((center + 2, bottom - u_height, center + bar_width + 2, bottom), fill="#48A58E")
        draw.text((center - 20, bottom + 8), str(item.get("period", "")), fill="#64748B")

    draw.rectangle((left, 6, left + 16, 22), fill="#D56A6A")
    draw.text((left + 22, 7), "Parasitized", fill="#1F2937")
    draw.rectangle((left + 145, 6, left + 161, 22), fill="#48A58E")
    draw.text((left + 167, 7), "Uninfected", fill="#1F2937")
    image.save(path, format="PNG")


def create_statistics_pdf(statistics, exported_by, filters):
    register_fonts()
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="MALARIA VISION AI - Bao cao thong ke",
        author=str(exported_by),
    )

    styles = {
        "title": ParagraphStyle("StatTitle", fontName="ReportArialBold", fontSize=18, leading=22, textColor=NAVY, alignment=TA_CENTER),
        "heading": ParagraphStyle("StatHeading", fontName="ReportArialBold", fontSize=12, leading=16, textColor=TEAL, spaceBefore=10, spaceAfter=6),
        "body": ParagraphStyle("StatBody", fontName="ReportArial", fontSize=9, leading=13, textColor=NAVY),
        "small": ParagraphStyle("StatSmall", fontName="ReportArial", fontSize=8, leading=11, textColor=GRAY),
    }

    story = []
    story.append(Paragraph("MALARIA VISION AI", styles["title"]))
    story.append(Spacer(1, 5))
    story.append(Paragraph("BÁO CÁO THỐNG KÊ PHÂN TÍCH", styles["heading"]))

    range_filter = filters.get("range", "all")
    range_text = {"today": "Hôm nay", "7d": "7 ngày gần nhất", "30d": "30 ngày gần nhất", "all": "Tất cả thời gian"}.get(range_filter, str(range_filter))
    date_from = filters.get("date_from") or "Không giới hạn"
    date_to = filters.get("date_to") or "Không giới hạn"

    export_time = datetime.now(VN_TZ).strftime("%d/%m/%Y %H:%M:%S")
    meta = Table([
        ["Khoảng thời gian:", range_text],
        ["Từ ngày:", date_from],
        ["Đến ngày:", date_to],
        ["Người xuất báo cáo:", str(exported_by)],
        ["Thời gian xuất:", export_time],
    ], colWidths=[120, 380])
    meta.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "ReportArial"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (-1, -1), NAVY),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(meta)

    total = int(statistics.get("total_analyses") or 0)
    parasitized = int(statistics.get("parasitized") or 0)
    uninfected = int(statistics.get("uninfected") or 0)
    summary_data = [
        ["Chỉ số", "Giá trị"],
        ["Tổng lượt phân tích", str(total)],
        ["Tổng số bệnh nhân được phân tích", str(statistics.get("total_patients") or 0)],
        ["Số lượt dự đoán Parasitized", str(parasitized)],
        ["Số lượt dự đoán Uninfected", str(uninfected)],
        ["Tỷ lệ Parasitized", f"{float(statistics.get('parasitized_rate') or 0):.2f}%"],
        ["Tỷ lệ Uninfected", f"{float(statistics.get('uninfected_rate') or 0):.2f}%"],
        ["Điểm dự đoán trung bình", "Chưa có dữ liệu" if statistics.get("average_confidence_percent") is None else f"{float(statistics['average_confidence_percent']):.2f}%"],
    ]
    summary = Table(summary_data, colWidths=[330, 170])
    summary.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "ReportArialBold"),
        ("FONTNAME", (0, 1), (-1, -1), "ReportArial"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("TEXTCOLOR", (0, 1), (-1, -1), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("TỔNG QUAN", styles["heading"]))
    story.append(summary)

    temp_dir = Path(__import__("tempfile").gettempdir())

    pie_path = temp_dir / f"malaria_stats_pie_{os.getpid()}.png"
    line_path = temp_dir / f"malaria_stats_line_{os.getpid()}.png"
    bar_path = temp_dir / f"malaria_stats_bar_{os.getpid()}.png"

    time_mode = filters.get("time_mode", "day")
    time_series = statistics.get("by_month") if time_mode == "month" else statistics.get("by_year") if time_mode == "year" else statistics.get("by_day")
    time_series = time_series or []
    prediction_series = statistics.get("prediction_by_month") if time_mode == "month" else statistics.get("prediction_by_year") if time_mode == "year" else statistics.get("prediction_by_day")
    prediction_series = prediction_series or []

    _draw_pie_chart(pie_path, parasitized, uninfected)
    _draw_line_chart(line_path, time_series)
    _draw_bar_chart(bar_path, prediction_series)

    story.append(Paragraph("BIỂU ĐỒ", styles["heading"]))
    chart_table = Table([[Image(str(pie_path), width=250, height=150), Image(str(line_path), width=250, height=150)]], colWidths=[250, 250])
    chart_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BOX", (0, 0), (-1, -1), 0.25, BORDER)]))
    story.append(chart_table)
    story.append(Spacer(1, 8))
    story.append(Image(str(bar_path), width=500, height=295))

    def distribution_table(title, rows):
        story.append(Paragraph(title, styles["heading"]))
        data = [["Nhóm", "Số lượt", "Parasitized", "Uninfected"]]
        for row in rows or []:
            data.append([str(row.get("group", "Không rõ")), str(row.get("count") or 0), str(row.get("parasitized") or 0), str(row.get("uninfected") or 0)])
        if len(data) == 1:
            data.append(["Không có dữ liệu", "0", "0", "0"])
        table = Table(data, colWidths=[150, 110, 120, 120])
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "ReportArialBold"),
            ("FONTNAME", (0, 1), (-1, -1), "ReportArial"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(table)

    distribution_table("THỐNG KÊ THEO GIỚI TÍNH", statistics.get("by_gender") or [])
    distribution_table("THỐNG KÊ THEO NHÓM TUỔI", statistics.get("by_age_group") or [])

    story.append(Paragraph("BẢNG TỔNG HỢP THEO THỜI GIAN", styles["heading"]))
    time_data = [["Mốc thời gian", "Tổng lượt", "Parasitized", "Uninfected", "Confidence TB"]]
    prediction_map = {str(row.get("period")): row for row in prediction_series}
    for row in time_series:
        period = str(row.get("period", ""))
        pred = prediction_map.get(period, {})
        confidence = row.get("average_confidence")
        time_data.append([
            period,
            str(row.get("count") or 0),
            str(pred.get("parasitized") or 0),
            str(pred.get("uninfected") or 0),
            "Chưa có dữ liệu" if confidence is None else f"{float(confidence):.2f}%",
        ])
    if len(time_data) == 1:
        time_data.append(["Không có dữ liệu", "0", "0", "0", "Chưa có dữ liệu"])
    time_table = Table(time_data, colWidths=[120, 85, 100, 100, 95])
    time_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "ReportArialBold"),
        ("FONTNAME", (0, 1), (-1, -1), "ReportArial"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ]))
    story.append(time_table)

    story.append(Spacer(1, 12))
    story.append(Paragraph("LƯU Ý CHUYÊN MÔN", styles["heading"]))
    story.append(Paragraph(
        "Tỷ lệ dự đoán Parasitized/Uninfected phản ánh kết quả mô hình trong dữ liệu của tài khoản, không phải tỷ lệ mắc bệnh thực tế. Điểm dự đoán trung bình là trung bình Confidence của các lượt phân tích, không phải độ chính xác của mô hình. Báo cáo chỉ phục vụ nghiên cứu và học tập, không thay thế chẩn đoán y tế chuyên môn.",
        styles["body"],
    ))

    doc.build(story)

    try:
        pie_path.unlink(missing_ok=True)
        line_path.unlink(missing_ok=True)
        bar_path.unlink(missing_ok=True)
    except OSError:
        pass

    buffer.seek(0)
    return buffer