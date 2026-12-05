from datetime import date, datetime, timezone
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import PieChart, LineChart, BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


TEAL = "087E8B"
TEAL_DARK = "066671"
WHITE = "FFFFFF"
LIGHT_TEAL = "DFF4F2"
LIGHT_RED = "FDEAEA"
LIGHT_GRAY = "F4F7F7"
TEXT_DARK = "1F2937"


thin_border = Border(
    left=Side(style="thin", color="D9E6E5"),
    right=Side(style="thin", color="D9E6E5"),
    top=Side(style="thin", color="D9E6E5"),
    bottom=Side(style="thin", color="D9E6E5"),
)


def safe_excel_text(value):
    """Ngăn dữ liệu văn bản được Excel hiểu như công thức."""
    if value is None:
        return ""
    if isinstance(value, (datetime, date, int, float, Decimal)):
        if isinstance(value, Decimal):
            return float(value)
        return value

    text = str(value)
    text = text.replace("\r", " ").replace("\n", " ").strip()
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def style_header(row):
    for cell in row:
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.font = Font(bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border


def set_sheet_title(ws, title, subtitle=None, end_column=8):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_column)
    title_cell = ws.cell(1, 1, title)
    title_cell.fill = PatternFill("solid", fgColor=TEAL_DARK)
    title_cell.font = Font(size=16, bold=True, color=WHITE)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    if subtitle:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=end_column)
        sub_cell = ws.cell(2, 1, subtitle)
        sub_cell.font = Font(size=10, italic=True, color="64748B")
        sub_cell.alignment = Alignment(horizontal="center")


def create_history_excel(records, exported_by, filters):
    wb = Workbook()
    wb.remove(wb.active)

    total = len(records)
    parasitized = sum(1 for record in records if record.get("Prediction") == "Parasitized")
    uninfected = sum(1 for record in records if record.get("Prediction") == "Uninfected")
    parasitized_ratio = parasitized / total if total else 0
    uninfected_ratio = uninfected / total if total else 0

    # =============================================================
    # SHEET 1: TỔNG QUAN
    # =============================================================
    overview = wb.create_sheet("Tổng quan")
    set_sheet_title(overview, "MALARIA VISION AI", "Báo cáo thống kê lịch sử phân tích", 5)

    overview.append([])
    overview.append(["Chỉ số", "Giá trị"])
    style_header(overview[4])

    overview.append(["Tổng số lượt phân tích", total])
    overview.append(["Số kết quả Parasitized", parasitized])
    overview.append(["Số kết quả Uninfected", uninfected])
    overview.append(["Tỷ lệ Parasitized", parasitized_ratio])
    overview.append(["Tỷ lệ Uninfected", uninfected_ratio])

    for row in overview.iter_rows(min_row=5, max_row=9, min_col=1, max_col=2):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")
        row[0].fill = PatternFill("solid", fgColor=LIGHT_GRAY)
        row[0].font = Font(bold=True, color=TEXT_DARK)

    overview[8][1].number_format = "0.00%"
    overview[9][1].number_format = "0.00%"

    overview["A12"] = "Nhóm dự đoán"
    overview["B12"] = "Số lượng"
    style_header(overview[12][0:2])
    overview["A13"] = "Parasitized"
    overview["B13"] = parasitized
    overview["A14"] = "Uninfected"
    overview["B14"] = uninfected

    for row in overview.iter_rows(min_row=13, max_row=14, min_col=1, max_col=2):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")

    chart = PieChart()
    chart.title = "Tỷ lệ kết quả dự đoán"
    chart.height = 8
    chart.width = 12
    chart.legend.position = "b"
    chart.add_data(Reference(overview, min_col=2, min_row=12, max_row=14), titles_from_data=True)
    chart.set_categories(Reference(overview, min_col=1, min_row=13, max_row=14))
    chart.dataLabels = DataLabelList()
    chart.dataLabels.showPercent = True
    chart.dataLabels.showLeaderLines = True
    overview.add_chart(chart, "D4")

    overview.column_dimensions["A"].width = 28
    overview.column_dimensions["B"].width = 18
    overview.column_dimensions["C"].width = 3
    overview.column_dimensions["D"].width = 18
    overview.column_dimensions["E"].width = 18
    overview.freeze_panes = "A4"

    # =============================================================
    # SHEET 2: LỊCH SỬ PHÂN TÍCH
    # =============================================================
    history = wb.create_sheet("Lịch sử phân tích")
    set_sheet_title(history, "MALARIA VISION AI", "Dữ liệu lịch sử phân tích theo bộ lọc đang áp dụng", 15)

    headers = [
        "STT", "Mã phân tích", "Mã bệnh nhân", "Họ tên bệnh nhân", "Tuổi", "Giới tính",
        "Ngày lấy mẫu", "Kết quả dự đoán AI", "Điểm dự đoán", "Điểm Parasitized",
        "Điểm Uninfected", "Mô hình AI", "Phiên bản mô hình", "Ngày giờ phân tích", "Người thực hiện",
    ]
    history.append([])
    history.append(headers)
    style_header(history[4])

    for index, record in enumerate(records, start=1):
        analyzed_at = record.get("AnalyzedAt")
        sample_date = record.get("SampleDate")

        values = [
            index,
            record.get("AnalysisID"),
            record.get("PatientCode"),
            record.get("PatientName"),
            record.get("PatientAge"),
            record.get("PatientGender"),
            sample_date,
            record.get("Prediction"),
            record.get("Confidence"),
            record.get("ParasitizedProbability"),
            record.get("UninfectedProbability"),
            record.get("ModelName"),
            record.get("ModelVersion"),
            analyzed_at,
            record.get("AccountName") or record.get("AccountEmail"),
        ]

        row_number = history.max_row + 1
        for column_number, value in enumerate(values, start=1):
            cell = history.cell(row_number, column_number)
            cell.value = safe_excel_text(value)
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")

        prediction = record.get("Prediction")
        if prediction == "Parasitized":
            history.cell(row_number, 8).fill = PatternFill("solid", fgColor=LIGHT_RED)
            history.cell(row_number, 8).font = Font(color="B94B4E", bold=True)
        elif prediction == "Uninfected":
            history.cell(row_number, 8).fill = PatternFill("solid", fgColor="DFF4F2")
            history.cell(row_number, 8).font = Font(color=TEAL_DARK, bold=True)

    history.freeze_panes = "A5"
    history.auto_filter.ref = f"A4:O{history.max_row}"

    for row_number in range(5, history.max_row + 1):
        for column_number in (9, 10, 11):
            history.cell(row_number, column_number).number_format = "0.00%"
        history.cell(row_number, 7).number_format = "dd/mm/yyyy"
        history.cell(row_number, 14).number_format = "dd/mm/yyyy hh:mm:ss"

    widths = [8, 14, 16, 24, 8, 12, 16, 22, 16, 18, 16, 18, 18, 22, 22]
    for index, width in enumerate(widths, start=1):
        history.column_dimensions[get_column_letter(index)].width = width

    report = wb.create_sheet("Thông tin báo cáo")
    set_sheet_title(report, "MALARIA VISION AI", "Thông tin phạm vi và điều kiện xuất báo cáo", 2)

    report.append([])
    export_time = datetime.now().replace(tzinfo=None)
    filter_lines = {
        "Tìm kiếm": filters.get("search") or "Tất cả",
        "Giới tính": filters.get("gender") or "Tất cả",
        "Kết quả dự đoán": filters.get("prediction") or "Tất cả",
        "Ngày bắt đầu": filters.get("date_from") or "Không áp dụng",
        "Ngày kết thúc": filters.get("date_to") or "Không áp dụng",
        "Thứ tự sắp xếp": "Mới nhất" if filters.get("sort", "desc") == "desc" else "Cũ nhất",
    }

    info = [
        ("Tên hệ thống", "MALARIA VISION AI"),
        ("Người xuất", exported_by),
        ("Thời gian xuất", export_time),
    ]
    info.extend(filter_lines.items())

    report.append(["Thông tin", "Giá trị"])
    style_header(report[4])
    for label, value in info:
        report.append([safe_excel_text(label), safe_excel_text(value)])

    for row in report.iter_rows(min_row=5, max_row=report.max_row, min_col=1, max_col=2):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        row[0].fill = PatternFill("solid", fgColor=LIGHT_GRAY)
        row[0].font = Font(bold=True, color=TEXT_DARK)

    report[8][1].number_format = "dd/mm/yyyy hh:mm:ss"
    report.column_dimensions["A"].width = 26
    report.column_dimensions["B"].width = 42
    report.freeze_panes = "A5"

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ==========================================
# BÁO CÁO THỐNG KÊ NÂNG CAO
# ==========================================

def create_statistics_excel(statistics, exported_by, filters):
    wb = Workbook()
    wb.remove(wb.active)

    time_mode = filters.get("time_mode", "day")
    if time_mode == "month":
        time_series = statistics.get("by_month") or []
        prediction_series = statistics.get("prediction_by_month") or []
    elif time_mode == "year":
        time_series = statistics.get("by_year") or []
        prediction_series = statistics.get("prediction_by_year") or []
    else:
        time_series = statistics.get("by_day") or []
        prediction_series = statistics.get("prediction_by_day") or []

    overview = wb.create_sheet("Tổng quan")
    set_sheet_title(overview, "MALARIA VISION AI", "Báo cáo thống kê phân tích", 4)
    overview.append([])
    overview.append(["Chỉ số", "Giá trị"])
    style_header(overview[4])

    range_filter = filters.get("range", "all")
    range_text = {"today": "Hôm nay", "7d": "7 ngày", "30d": "30 ngày", "all": "Tất cả"}.get(range_filter, str(range_filter))
    average = statistics.get("average_confidence_percent")
    overview_rows = [
        ("Khoảng thời gian", range_text),
        ("Từ ngày", safe_excel_text(filters.get("date_from") or "Không giới hạn")),
        ("Đến ngày", safe_excel_text(filters.get("date_to") or "Không giới hạn")),
        ("Người xuất báo cáo", safe_excel_text(exported_by)),
        ("Thời gian xuất", datetime.now().replace(tzinfo=None)),
        ("Tổng số lượt phân tích", int(statistics.get("total_analyses") or 0)),
        ("Tổng số bệnh nhân được phân tích", int(statistics.get("total_patients") or 0)),
        ("Số lượt dự đoán Parasitized", int(statistics.get("parasitized") or 0)),
        ("Số lượt dự đoán Uninfected", int(statistics.get("uninfected") or 0)),
        ("Tỷ lệ Parasitized", float(statistics.get("parasitized_rate") or 0) / 100.0),
        ("Tỷ lệ Uninfected", float(statistics.get("uninfected_rate") or 0) / 100.0),
        ("Điểm dự đoán trung bình", None if average is None else float(average) / 100.0),
    ]
    for values in overview_rows:
        overview.append(list(values))

    for row in overview.iter_rows(min_row=5, max_row=overview.max_row, min_col=1, max_col=2):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        row[0].fill = PatternFill("solid", fgColor=LIGHT_GRAY)
        row[0].font = Font(bold=True, color=TEXT_DARK)

    # Overview rows: 14,15,16 correspond to three percentage fields in the list below.
    for row_number in (14, 15, 16):
        overview.cell(row_number, 2).number_format = "0.00%" if overview.cell(row_number, 2).value is not None else "General"
    overview.freeze_panes = "A5"
    overview.column_dimensions["A"].width = 34
    overview.column_dimensions["B"].width = 28

    time_sheet = wb.create_sheet("Theo thời gian")
    set_sheet_title(time_sheet, "MALARIA VISION AI", "Tổng hợp theo ngày/tháng/năm", 5)
    time_sheet.append([])
    time_headers = ["Ngày, tháng hoặc năm", "Tổng lượt phân tích", "Parasitized", "Uninfected", "Điểm dự đoán trung bình"]
    time_sheet.append(time_headers)
    style_header(time_sheet[4])
    prediction_map = {str(row.get("period")): row for row in prediction_series}
    for row in time_series:
        period = str(row.get("period", ""))
        pred = prediction_map.get(period, {})
        confidence = row.get("average_confidence")
        time_sheet.append([
            safe_excel_text(period),
            int(row.get("count") or 0),
            int(pred.get("parasitized") or 0),
            int(pred.get("uninfected") or 0),
            None if confidence is None else float(confidence) / 100.0,
        ])
    for row in time_sheet.iter_rows(min_row=5, max_row=time_sheet.max_row, min_col=1, max_col=5):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")
    for row_number in range(5, time_sheet.max_row + 1):
        time_sheet.cell(row_number, 5).number_format = "0.00%"
    time_sheet.freeze_panes = "A5"
    time_sheet.auto_filter.ref = f"A4:E{time_sheet.max_row}"
    for index, width in enumerate([24, 22, 16, 16, 26], start=1):
        time_sheet.column_dimensions[get_column_letter(index)].width = width

    def add_distribution_sheet(name, title, rows):
        ws = wb.create_sheet(name)
        set_sheet_title(ws, "MALARIA VISION AI", title, 4)
        ws.append([])
        ws.append([name, "Số lượt phân tích", "Parasitized", "Uninfected"])
        style_header(ws[4])
        for row in rows or []:
            ws.append([
                safe_excel_text(row.get("group", "Không rõ")),
                int(row.get("count") or 0),
                int(row.get("parasitized") or 0),
                int(row.get("uninfected") or 0),
            ])
        for row in ws.iter_rows(min_row=5, max_row=ws.max_row, min_col=1, max_col=4):
            for cell in row:
                cell.border = thin_border
                cell.alignment = Alignment(vertical="center")
        ws.freeze_panes = "A5"
        ws.auto_filter.ref = f"A4:D{ws.max_row}"
        ws.column_dimensions["A"].width = 22
        for column in ("B", "C", "D"):
            ws.column_dimensions[column].width = 20

    add_distribution_sheet("Theo giới tính", "Phân bố kết quả theo giới tính", statistics.get("by_gender") or [])
    add_distribution_sheet("Theo nhóm tuổi", "Phân bố kết quả theo nhóm tuổi", statistics.get("by_age_group") or [])

    charts = wb.create_sheet("Biểu đồ")
    set_sheet_title(charts, "MALARIA VISION AI", "Biểu đồ thống kê nâng cao", 12)

    charts["A4"] = "Nhóm dự đoán"
    charts["B4"] = "Số lượt"
    style_header(charts[4][0:2])
    charts["A5"] = "Parasitized"
    charts["B5"] = int(statistics.get("parasitized") or 0)
    charts["A6"] = "Uninfected"
    charts["B6"] = int(statistics.get("uninfected") or 0)

    pie = PieChart()
    pie.title = "Tỷ lệ kết quả dự đoán"
    pie.height = 7
    pie.width = 10
    pie.add_data(Reference(charts, min_col=2, min_row=4, max_row=6), titles_from_data=True)
    pie.set_categories(Reference(charts, min_col=1, min_row=5, max_row=6))
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent = True
    pie.dataLabels.showLeaderLines = True
    charts.add_chart(pie, "D4")

    charts["A9"] = "Mốc thời gian"
    charts["B9"] = "Tổng lượt"
    charts["C9"] = "Parasitized"
    charts["D9"] = "Uninfected"
    style_header(charts[9][0:4])
    prediction_map = {str(row.get("period")): row for row in prediction_series}
    for index, row in enumerate(time_series, start=10):
        period = str(row.get("period", ""))
        pred = prediction_map.get(period, {})
        charts.cell(index, 1, safe_excel_text(period))
        charts.cell(index, 2, int(row.get("count") or 0))
        charts.cell(index, 3, int(pred.get("parasitized") or 0))
        charts.cell(index, 4, int(pred.get("uninfected") or 0))

    if time_series:
        line = LineChart()
        line.title = "Xu hướng lượt phân tích"
        line.style = 13
        line.height = 8
        line.width = 13
        line.y_axis.title = "Lượt"
        line.x_axis.title = "Thời gian"
        line.add_data(Reference(charts, min_col=2, min_row=9, max_row=9 + len(time_series)), titles_from_data=True)
        line.set_categories(Reference(charts, min_col=1, min_row=10, max_row=9 + len(time_series)))
        charts.add_chart(line, "D18")

        bar = BarChart()
        bar.type = "col"
        bar.title = "So sánh kết quả dự đoán"
        bar.height = 8
        bar.width = 13
        bar.y_axis.title = "Lượt"
        bar.x_axis.title = "Thời gian"
        bar.add_data(Reference(charts, min_col=3, max_col=4, min_row=9, max_row=9 + len(time_series)), titles_from_data=True)
        bar.set_categories(Reference(charts, min_col=1, min_row=10, max_row=9 + len(time_series)))
        charts.add_chart(bar, "D34")

    charts.freeze_panes = "A5"
    charts.column_dimensions["A"].width = 24
    for column in ("B", "C", "D"):
        charts.column_dimensions[column].width = 18

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
