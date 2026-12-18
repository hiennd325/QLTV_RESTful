import io, os
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
from backend.core import get_current_user, get_db
from backend.database import Database
from backend.models import BookModel, BorrowModel, FineModel, MemberModel, ReportModel

_AUTH = [Depends(get_current_user)]
dashboard_router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"], dependencies=_AUTH)
reports_router = APIRouter(prefix="/api/reports", tags=["Reports"], dependencies=_AUTH)

_FONT, _FONT_B = "Helvetica", "Helvetica-Bold"
try:
    _reg, _bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if os.path.exists(_reg) and os.path.exists(_bold):
        pdfmetrics.registerFont(TTFont("DejaVuSans", _reg))
        pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", _bold))
        _FONT, _FONT_B = "DejaVuSans", "DejaVuSans-Bold"
except Exception:
    pass

_XL_HDR_FONT = Font(name="Arial", size=11, bold=True, color="FFFFFF")
_XL_HDR_FILL = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
_XL_TITLE_FONT = Font(name="Arial", size=14, bold=True, color="1E1B4B")
_XL_SIDE = Side(style="thin", color="E2E8F0")
_XL_BORDER = Border(left=_XL_SIDE, right=_XL_SIDE, top=_XL_SIDE, bottom=_XL_SIDE)

_PDF_STYLES = getSampleStyleSheet()
_PDF_TITLE = ParagraphStyle("MainTitle", parent=_PDF_STYLES["Heading1"], fontName=_FONT_B, fontSize=18, leading=22, textColor=colors.HexColor("#1E1B4B"), spaceAfter=6)
_PDF_SUB = ParagraphStyle("SubTitle", parent=_PDF_STYLES["Normal"], fontName=_FONT, fontSize=10, leading=14, textColor=colors.HexColor("#64748B"), spaceAfter=14)
_PDF_TBL_STYLE = TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), _FONT_B),
    ("FONTSIZE", (0, 0), (-1, 0), 9),
    ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
    ("TOPPADDING", (0, 0), (-1, 0), 6),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("ALIGN", (1, 1), (2, -1), "LEFT"),
    ("FONTNAME", (0, 1), (-1, -1), _FONT),
    ("FONTSIZE", (0, 1), (-1, -1), 8),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
])

@dashboard_router.get("")
def get_dashboard(db: Database = Depends(get_db)):
    return ReportModel(db).dashboard()

@reports_router.get("")
def get_reports(limit: Optional[int] = Query(10, ge=1, le=50), db: Database = Depends(get_db)):
    return ReportModel(db).summary(limit)

def _write_xl(wb, title, heading, headers, rows, center=(), right=()):
    ws = wb.active if "Sheet" in wb.sheetnames else wb.create_sheet(title=title)
    ws.title = title
    ws.append([heading]); ws["A1"].font = _XL_TITLE_FONT
    ws.append([f"Ngày xuất: {date.today().strftime('%d/%m/%Y')}"]); ws.append([]); ws.append(headers)
    for i in range(1, len(headers) + 1):
        c = ws.cell(row=ws.max_row, column=i)
        c.font, c.fill, c.alignment = _XL_HDR_FONT, _XL_HDR_FILL, Alignment(horizontal="center", vertical="center")
    for row in rows:
        ws.append(row)
        for i in range(1, len(row) + 1):
            c = ws.cell(row=ws.max_row, column=i); c.border = _XL_BORDER
            if i in center: c.alignment = Alignment(horizontal="center")
            elif i in right: c.alignment = Alignment(horizontal="right")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(max(len(str(c.value or "")) for c in col) + 3, 10)

_FINE_STATUS = {"unpaid": "Chưa thu", "paid": "Đã thu", "cancelled": "Đã hủy"}

@reports_router.get("/export/excel")
def export_excel(report_type: str = Query("all"), db: Database = Depends(get_db)):
    wb = openpyxl.Workbook()
    specs = {
        "books": ("Kho Sách", "BÁO CÁO KHO SÁCH — THƯ VIỆN LIBMASTER", ["ID", "Tên Sách", "Tác Giả", "Thể Loại", "Tổng Số", "Sẵn Có", "Đang Mượn"],
                  lambda: [[b["id"], b["title"], b["author"], b["category"], b["total"], b["available"], b["total"] - b["available"]] for b in BookModel(db).list()], (1, 5, 6, 7), ()),
        "borrows": ("Mượn Trả", "BÁO CÁO GIAO DỊCH MƯỢN TRẢ SÁCH", ["Mã Phiếu", "Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Ngày Trả", "Trạng Thái", "Gia Hạn", "Tiền Phạt (VND)"],
                    lambda: [[r["id"], r["member_name"], r["book_title"], r["borrow_date"], r["due_date"], r["return_date"] or "-", r["display_status"], r["renew_count"], r["fine_amount"]] for r in BorrowModel(db).list()], (1, 4, 5, 6, 7, 8), (9,)),
        "members": ("Độc Giả", "DANH SÁCH ĐỘC GIẢ THƯ VIỆN", ["Mã Độc Giả", "Họ Và Tên", "Email", "Số Điện Thoại"],
                    lambda: [[m["id"], m["name"], m["email"], m["phone"]] for m in MemberModel(db).list_raw()], (1, 4), ()),
        "fines": ("Phiếu Phạt", "BÁO CÁO PHIẾU PHẠT QUÁ HẠN", ["Mã Phiếu", "Độc Giả", "Tên Sách", "Hạn Trả", "Ngày Quá Hạn", "Tiền Phạt (VND)", "Trạng Thái", "Ngày Thu", "Người Thu", "Ghi Chú"],
                  lambda: [[f["id"], f["member_name"], f["book_title"], f["due_date"], f["overdue_days"], f["fine_amount"], _FINE_STATUS.get(f["status"], f["status"]), f["paid_at"] or "-", f["paid_by"] or "-", f["note"] or "-"] for f in FineModel(db).list()], (1, 4, 5, 7, 8), (6,)),
    }
    for key, (t, h, cols, fn, cen, rgt) in specs.items():
        if report_type in ("all", key):
            _write_xl(wb, t, h, cols, fn(), cen, rgt)
    stream = io.BytesIO(); wb.save(stream); stream.seek(0)
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename=LibMaster_Report_{date.today().strftime('%Y%m%d')}.xlsx"})

@reports_router.get("/export/pdf")
def export_pdf(report_type: str = Query("books"), db: Database = Depends(get_db)):
    specs = {
        "borrows": lambda: ("BÁO CÁO GIAO DỊCH MƯỢN TRẢ", [30, 95, 130, 65, 65, 65, 55],
                    [["Mã", "Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Trạng Thái", "Phạt"]] +
                    [[str(b["id"]), str(b["member_name"])[:16], str(b["book_title"])[:22], b["borrow_date"], b["due_date"],
                      b["display_status"], f"{b['fine_amount']:,}đ" if b["fine_amount"] else "-"]
                     for b in BorrowModel(db).list(limit=200)]),
        "members": lambda: ("DANH SÁCH ĐỘC GIẢ THƯ VIỆN", [40, 160, 180, 120],
                    [["ID", "Họ Và Tên", "Email", "Số Điện Thoại"]] +
                    [[str(m["id"]), str(m["name"])[:25], str(m["email"])[:30], str(m["phone"])] for m in MemberModel(db).list_raw(limit=200)]),
        "books": lambda: ("BÁO CÁO DANH MỤC KHO SÁCH", [35, 175, 125, 105, 35, 35],
                  [["ID", "Tên Sách", "Tác Giả", "Thể Loại", "Tổng", "Sẵn"]] +
                  [[str(b["id"]), str(b["title"])[:26], str(b["author"])[:18], str(b["category"])[:16], str(b["total"]), str(b["available"])]
                   for b in BookModel(db).list(limit=200)]),
        "fines": lambda: ("BÁO CÁO PHIẾU PHẠT QUÁ HẠN", [30, 95, 135, 65, 50, 70, 65],
                  [["Mã", "Độc Giả", "Tên Sách", "Hạn Trả", "Quá Hạn", "Tiền Phạt", "Trạng Thái"]] +
                  [[str(f["id"]), str(f["member_name"])[:16], str(f["book_title"])[:22], f["due_date"], f"{f['overdue_days']} ngày",
                    f"{f['fine_amount']:,}đ", _FINE_STATUS.get(f["status"], f["status"])]
                   for f in FineModel(db).list()[:200]]),
    }
    title, widths, data = specs.get(report_type, specs["books"])()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
    tbl = Table(data, colWidths=widths); tbl.setStyle(_PDF_TBL_STYLE)
    doc.build([Paragraph(f"<b>{title}</b>", _PDF_TITLE), Paragraph(f"Ngày xuất: {date.today().strftime('%d/%m/%Y')} | Đơn vị: Thư viện LibMaster", _PDF_SUB), tbl])
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=LibMaster_{report_type}_{date.today().strftime('%Y%m%d')}.pdf"})
