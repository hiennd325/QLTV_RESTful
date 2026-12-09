"""Gửi thử một email để kiểm tra cấu hình SMTP trong .env.

Cách dùng:
    python -m scripts.test_mail nguoinhan@example.com
"""

import logging
import sys

from backend.core import send_reminder_email
from config import load_config


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if len(sys.argv) != 2:
        print("Cách dùng: python -m scripts.test_mail <email_nguoi_nhan>")
        return 2

    recipient = sys.argv[1]
    cfg = load_config()
    sender = cfg.get("smtp_email", "")

    if not sender or sender.startswith("your_email") or "@" not in sender:
        print("Chưa cấu hình SMTP_EMAIL thật trong .env (đang là giá trị mẫu).")
        return 1
    if not cfg.get("smtp_password"):
        print("Chưa cấu hình SMTP_PASSWORD trong .env.")
        return 1

    print(f"Đang gửi thử qua {cfg['smtp_server']}:{cfg['smtp_port']} tới {recipient} ...")
    sent = send_reminder_email(
        cfg,
        recipient,
        "Bạn",
        "Sách kiểm tra cấu hình email",
        "2099-12-31",
    )
    if sent:
        print("Gửi thành công. Hãy kiểm tra hộp thư (cả mục Spam).")
        return 0
    print("Gửi thất bại. Xem log lỗi SMTP ở trên để biết nguyên nhân.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
