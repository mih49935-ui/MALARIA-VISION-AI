from math import isfinite


ASSESSMENT_TITLE = "Nhận định kết quả AI và khuyến nghị"
_CLASSIFICATION_NOTE = "Đây là dự đoán phân loại ảnh, không phải chẩn đoán bệnh."

_MESSAGES = {
    "Parasitized": (
        "AI dự đoán ảnh có dấu hiệu nghi ngờ ký sinh trùng sốt rét.",
        "Bệnh lý liên quan cần xem xét: Sốt rét (Malaria).",
        _CLASSIFICATION_NOTE,
        "Hãy gửi kết quả để bác sĩ xem xét và thực hiện xét nghiệm xác nhận khi phù hợp.",
    ),
    "Uninfected": (
        "AI dự đoán ảnh không có dấu hiệu ký sinh trùng sốt rét.",
        _CLASSIFICATION_NOTE,
        "Kết quả không loại trừ khả năng mắc sốt rét.",
        "Hãy tham khảo bác sĩ nếu có triệu chứng hoặc nghi ngờ mắc bệnh.",
    ),
}


def assess_analysis(prediction, confidence, model_name):
    if model_name != "MobileNetV2" or prediction not in _MESSAGES:
        return None
    if confidence is None or not isfinite(confidence) or not 0 <= confidence <= 1:
        return None
    return {"confidence": confidence, "messages": _MESSAGES[prediction]}
