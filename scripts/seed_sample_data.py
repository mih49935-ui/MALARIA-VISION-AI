"""Seed synthetic sample accounts and sample clinical-workflow records into PostgreSQL.

Safety guarantees:
- Refuses to run on protected local databases (MalariaAI_DB, MalariaAI_DB_DEMO, master, etc.).
- Never stores or hardcodes any plaintext password in source code or repository files.
- Uses synthetic names and a Pillow-drawn illustration (no real patient or medical data).
"""
import argparse
from datetime import datetime, timezone
from getpass import getpass
import os
from pathlib import Path
import secrets
import sys

from PIL import Image, ImageDraw
from pwdlib import PasswordHash

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import db  # noqa: E402


PROTECTED_DBS = {"malariaai_db", "malariaai_db_demo", "master", "model", "tempdb", "msdb", "postgres"}


def resolve_passwords(generate: bool, from_env: bool) -> dict[str, str]:
    roles = ("Admin", "User", "Doctor")
    if from_env:
        env_map = {
            "Admin": os.getenv("SAMPLE_ADMIN_PASSWORD", ""),
            "User": os.getenv("SAMPLE_USER_PASSWORD", ""),
            "Doctor": os.getenv("SAMPLE_DOCTOR_PASSWORD", ""),
        }
        for role, val in env_map.items():
            if len(val.strip()) < 8:
                raise SystemExit(f"SAMPLE_{role.upper()}_PASSWORD must be at least 8 non-space characters.")
        return env_map
    if generate:
        return {role: f"{role[:2]}!{secrets.token_urlsafe(10)}A1" for role in roles}
    passwords = {}
    for role in roles:
        val = getpass(f"Enter password for sample {role} account (min 8 chars): ")
        if len(val.strip()) < 8:
            raise SystemExit(f"Password for {role} must be at least 8 non-space characters.")
        passwords[role] = val
    return passwords


def create_synthetic_cell_image(target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists():
        return
    image = Image.new("RGB", (320, 320), "#f8ece5")
    draw = ImageDraw.Draw(image)
    centers = ((52, 74), (132, 62), (228, 72), (84, 156), (182, 144), (262, 158), (58, 238), (150, 236), (242, 236))
    for idx, (x, y) in enumerate(centers):
        draw.ellipse((x - 26, y - 26, x + 26, y + 26), fill="#d6909a", outline="#9f666f", width=2)
        draw.ellipse((x - 12, y - 11, x + 12, y + 11), fill="#e9b3b8")
        if idx in (1, 4):
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#6a2c70")
    draw.text((12, 294), "SAMPLE - SYNTHETIC ILLUSTRATION", fill="#52242d")
    image.save(target_path, format="PNG")


def seed(generate_passwords: bool, allow_render_db: bool = False, env_passwords: bool = False) -> int:
    with db.get_connection() as conn:
        cur = conn.cursor()
        db_name = str(cur.execute("SELECT current_database()").fetchval() or "")
        if db_name.casefold() in PROTECTED_DBS or (
            not allow_render_db and not db_name.startswith("MalariaAI_Package")
        ):
            raise RuntimeError(
                f"Refusing to seed database '{db_name}'. Pass --allow-render-db only for an isolated Render/cloud sample DB."
            )

        existing = cur.execute('SELECT COUNT(*) FROM dbo."Users"').fetchval()
        if existing > 0:
            print(f"Database '{db_name}' already contains {existing} user(s); skipping duplicate seed.")
            return 0

        passwords = resolve_passwords(generate_passwords, env_passwords)
        hasher = PasswordHash.recommended()
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        accounts = [
            ("Admin", "Quản trị viên Mẫu", "admin.sample@example.com"),
            ("User", "Người dùng Mẫu", "user.sample@example.com"),
            ("Doctor", "BS. Bác sĩ Mẫu", "doctor.sample@example.com"),
        ]
        user_ids: dict[str, int] = {}
        for role, full_name, email in accounts:
            uid = cur.execute(
                'INSERT INTO dbo."Users"("FullName", "Email", "Phone", "PasswordHash", "Role", "IsActive") '
                'VALUES (?, ?, ?, ?, ?, 1) RETURNING "UserID"',
                full_name,
                email,
                "0900000000",
                hasher.hash(passwords[role]),
                role,
            ).fetchval()
            user_ids[role] = int(uid)

        doctor_id = int(
            cur.execute(
                'INSERT INTO dbo."DoctorProfiles"('
                '"UserID", "FullName", "Specialization", "Qualification", "Workplace", "YearsOfExperience", '
                '"Biography", "VerificationStatus", "VerifiedBy", "VerifiedAt", "VerificationNote", "IsDemo", "IsActive"'
                ') VALUES (?, ?, ?, ?, ?, ?, ?, \'VERIFIED\', ?, ?, ?, 0, 1) RETURNING "DoctorID"',
                user_ids["Doctor"],
                "BS. Bác sĩ Mẫu",
                "Huyết học - Ký sinh trùng",
                "Bác sĩ Chuyên khoa I",
                "Phòng thí nghiệm Mô phỏng",
                5,
                "Hồ sơ mẫu tổng hợp dùng để kiểm thử quy trình đồ án.",
                user_ids["Admin"],
                now,
                "Xác minh tự động trong dữ liệu mẫu tổng hợp.",
            ).fetchval()
        )

        model_id = cur.execute(
            'INSERT INTO dbo."AIModels"("ModelName", "Version", "ModelPath", "Accuracy", "PrecisionScore", "RecallScore", "F1Score") '
            'VALUES (\'MobileNetV2\', \'1.0\', \'ai_training/models/malaria_mobilenetv2.keras\', '
            '0.927207, 0.953854, 0.895177, 0.923585) RETURNING "ModelID"'
        ).fetchval()

        sample_img = BACKEND_DIR / "uploads" / "analysis" / "SAMPLE-ILLUSTRATION.png"
        create_synthetic_cell_image(sample_img)

        a1 = int(
            cur.execute(
                'INSERT INTO dbo."AnalysisHistory"('
                '"UserID", "ModelID", "ImageName", "ImagePath", "Prediction", "Confidence", "AnalyzedAt", '
                '"AccountName", "AccountEmail", "ParasitizedProbability", "UninfectedProbability", "ModelName", "Status"'
                ') VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, \'MobileNetV2\', \'success\') RETURNING "AnalysisID"',
                user_ids["User"],
                model_id,
                "SAMPLE-CELL-1.png",
                str(sample_img),
                "Parasitized",
                0.9412,
                now,
                "Người dùng Mẫu",
                "user.sample@example.com",
                0.9412,
                0.0588,
            ).fetchval()
        )
        cur.execute(
            'INSERT INTO dbo."AnalysisHistory"('
            '"UserID", "ModelID", "ImageName", "ImagePath", "Prediction", "Confidence", "AnalyzedAt", '
            '"AccountName", "AccountEmail", "ParasitizedProbability", "UninfectedProbability", "ModelName", "Status"'
            ') VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, \'MobileNetV2\', \'success\') RETURNING "AnalysisID"',
            user_ids["User"],
            model_id,
            "SAMPLE-CELL-2.png",
            str(sample_img),
            "Uninfected",
            0.9625,
            now,
            "Người dùng Mẫu",
            "user.sample@example.com",
            0.0375,
            0.9625,
        )

        share_id = int(
            cur.execute(
                'INSERT INTO dbo."AnalysisShares"("AnalysisID", "OwnerUserID", "DoctorID", "IsActive", "SharedAt") '
                'VALUES (?, ?, ?, 1, ?) RETURNING "ShareID"',
                a1,
                user_ids["User"],
                doctor_id,
                now,
            ).fetchval()
        )
        req_id = int(
            cur.execute(
                'INSERT INTO dbo."ReviewRequests"('
                '"AnalysisID", "UserID", "DoctorID", "ShareID", "Title", "Description", "Status", "IsOpen", "AcceptedAt", "CompletedAt"'
                ') VALUES (?, ?, ?, ?, ?, ?, \'COMPLETED\', 0, ?, ?) RETURNING "RequestID"',
                a1,
                user_ids["User"],
                doctor_id,
                share_id,
                "Mẫu yêu cầu xem xét tế bào nghi nhiễm",
                "Dữ liệu minh họa tổng hợp phục vụ chấm đồ án.",
                now,
                now,
            ).fetchval()
        )
        cur.execute(
            'INSERT INTO dbo."ReviewResponses"('
            '"RequestID", "DoctorID", "ReviewResult", "Comments", "Recommendation", "ResponseStatus", "ImageQuality", "AIAssessment", "UpdatedAt", "SentAt"'
            ') VALUES (?, ?, \'AGREE_WITH_AI\', ?, ?, \'SENT\', ?, ?, ?, ?)',
            req_id,
            doctor_id,
            "Nhận xét mẫu tổng hợp: ghi nhận vùng nghi ngờ trên ảnh minh họa.",
            "Đây là bản ghi mẫu tổng hợp, không thay thế kết luận y khoa.",
            "Ảnh minh họa rõ nét (dữ liệu tổng hợp)",
            "Phù hợp với kết quả tham khảo của MobileNetV2.",
            now,
            now,
        )
        cur.execute(
            'INSERT INTO dbo."Notifications"("UserID", "RequestID", "Title", "Content", "NotificationType") VALUES (?, ?, ?, ?, ?)',
            user_ids["User"],
            req_id,
            "Đã có nhận xét chuyên môn mẫu",
            "Bác sĩ mẫu đã hoàn tất nhận xét cho yêu cầu minh họa.",
            "REVIEW_COMPLETED",
        )
        cur.execute(
            'INSERT INTO dbo."AuditLogs"("UserID", "Action", "Module", "Description", "Status") VALUES (?, ?, ?, ?, \'Success\')',
            user_ids["Admin"],
            "SAMPLE_SEED",
            "Setup",
            f"Initialized synthetic sample data in {db_name}",
        )
        conn.commit()

        print(f"Seeded synthetic sample data into '{db_name}' successfully.")
        if not env_passwords:
            print("Sample accounts created (save these credentials locally; not stored in Git):")
            for role, _, email in accounts:
                print(f"  {role:6s} | {email:25s} | password={passwords[role]}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed synthetic sample data into Render/isolated PostgreSQL.")
    parser.add_argument("--generate-passwords", action="store_true")
    parser.add_argument("--allow-render-db", action="store_true")
    parser.add_argument("--env-passwords", action="store_true")
    args = parser.parse_args()
    raise SystemExit(seed(args.generate_passwords, args.allow_render_db, args.env_passwords))
