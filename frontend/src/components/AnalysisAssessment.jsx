import "./AnalysisAssessment.css";

export default function AnalysisAssessment({ assessment, heading: Heading = "h3" }) {
  return (
    <section className="analysis-assessment">
      <Heading>Nhận định kết quả AI và khuyến nghị</Heading>
      {assessment ? (
        <>
          <p><strong>Độ tin cậy của mô hình MobileNetV2</strong> {(assessment.confidence * 100).toFixed(2)}%</p>
          {assessment.messages.map((message) => <p key={message}>{message}</p>)}
        </>
      ) : <p>Chưa có nhận định MobileNetV2 cho kết quả này.</p>}
    </section>
  );
}
