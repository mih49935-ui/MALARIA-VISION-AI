from db import get_connection, get_analysis_detail


def get_owned_gradcam_record(user_id: int, analysis_id: int):
    record = get_analysis_detail(user_id, analysis_id)
    if not record:
        return None

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "GradCAMID","AnalysisID","ModelID","TargetClass","TargetLayer",'
            '"HeatmapPath","OverlayPath","ProcessingTimeMs","CreatedAt","AlgorithmVersion" '
            'FROM dbo."GradCAMResults" WHERE "AnalysisID"=? ORDER BY "CreatedAt" DESC LIMIT 1',
            (analysis_id,),
        )
        row = cursor.fetchone()

    if not row:
        return {"analysis": record, "gradcam": None}
    return {
        "analysis": record,
        "gradcam": {
            "gradcam_id": row[0], "analysis_id": row[1], "model_id": row[2],
            "target_class": row[3], "target_layer": row[4], "heatmap_path": row[5],
            "overlay_path": row[6], "processing_time_ms": row[7], "created_at": row[8],
            "algorithm_version": row[9],
        },
    }


def insert_or_update_gradcam_result(record: dict):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "GradCAMID" FROM dbo."GradCAMResults" '
            'WHERE "AnalysisID"=? AND "ModelID"=? AND "TargetClass"=? AND "TargetLayer"=? AND "AlgorithmVersion"=?',
            (
                record["AnalysisID"], record["ModelID"], record["TargetClass"],
                record["TargetLayer"], record["AlgorithmVersion"],
            ),
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                'UPDATE dbo."GradCAMResults" SET "HeatmapPath"=?,"OverlayPath"=?,"ProcessingTimeMs"=?,"CreatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                'WHERE "GradCAMID"=?',
                (record["HeatmapPath"], record["OverlayPath"], record["ProcessingTimeMs"], existing[0]),
            )
        else:
            cursor.execute(
                'INSERT INTO dbo."GradCAMResults" '
                '("AnalysisID","ModelID","TargetClass","TargetLayer","HeatmapPath","OverlayPath","ProcessingTimeMs","CreatedAt","AlgorithmVersion") '
                'VALUES (?,?,?,?,?,?,?,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),?) '
                'RETURNING "GradCAMID","CreatedAt"',
                (
                    record["AnalysisID"], record["ModelID"], record["TargetClass"], record["TargetLayer"],
                    record["HeatmapPath"], record["OverlayPath"], record["ProcessingTimeMs"], record["AlgorithmVersion"],
                ),
            )
        connection.commit()
