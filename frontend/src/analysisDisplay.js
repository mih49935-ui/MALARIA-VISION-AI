export function isPersonalAnalysis(analysis) {
  if (analysis.analysis_subject != null) return analysis.analysis_subject === "self";

  // Personal analyses are stored with all patient fields set to SQL NULL.
  return [analysis.patient_id, analysis.patient_code, analysis.patient_name,
    analysis.patient_age, analysis.patient_gender, analysis.sample_date]
    .every((value) => value === null);
}

