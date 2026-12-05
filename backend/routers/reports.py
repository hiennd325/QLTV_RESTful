import io
import os
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from backend.models.report import ReportModel
from backend.models.book import BookModel
from backend.models.borrow import BorrowModel
from backend.models.member import MemberModel
from backend.schemas import ReportResponse, ReportKPIs, TopBookItem, TopCategoryItem
from backend.dependencies import get_report_model, get_book_model, get_borrow_model, get_member_model, get_current_user

_FONT_FAMILY, _FONT_BOLD = "Helvetica", "Helvetica-Bold"
try:
    reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if os.path.exists(reg) and os.path.exists(bold):
        pdfmetrics.registerFont(TTFont("DejaVuSans", reg))
        pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", bold))
        _FONT_FAMILY, _FONT_BOLD = "DejaVuSans", "DejaVuSans-Bold"
except Exception:
    pass

router = APIRouter(prefix="/api/reports", tags=["Reports"])

_HEADER_FONT = Font(name="Arial", size=11, bold=True, color="FFFFFF")
_HEADER_FILL = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
_TITLE_FONT = Font(name="Arial", size=14, bold=True, color="1E1B4B")
_SIDE = Side(style="thin", color="E2E8F0")
_THIN_BORDER = Border(left=_SIDE, right=_SIDE, top=_SIDE, bottom=_SIDE)


def _write_excel_sheet(wb, title: str, heading: str, headers: list, rows: list, center_cols=(), right_cols=()):
    ws = wb.active if "Sheet" in wb.sheetnames else wb.create_sheet(title=title)
    ws.title = title
    ws.append([heading])
    ws["A1"].font = _TITLE_FONT
    ws.append([f"Ngày xuất: {date.today().strftime('%d/%m/%Y')}"])
    ws.append([])
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=ws.max_row, column=col_idx)
        cell.font, cell.fill = _HEADER_FONT, _HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for row in rows:
        ws.append(row)
        for c_idx in range(1, len(row) + 1):
            c = ws.cell(row=ws.max_row, column=c_idx)
            c.border = _THIN_BORDER
            if c_idx in center_cols:
                c.alignment = Alignment(horizontal="center")
            elif c_idx in right_cols:
                c.alignment = Alignment(horizontal="right")
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(max_len + 3, 10)


def _add_pdf_section(elements, title: str, data: list, col_widths: list, title_style, subtitle_style):
    elements.append(Paragraph(f"<b>{title}</b>", title_style))
    elements.append(Paragraph(f"Ngày xuất: {date.today().strftime('%d/%m/%Y')} | Đơn vị: Thư viện LibMaster", subtitle_style))
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), _FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (1, 1), (2, -1), "LEFT"),
        ("FONTNAME", (0, 1), (-1, -1), _FONT_FAMILY),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    elements.append(t)


@router.get("", response_model=ReportResponse)
def get_reports(
    limit: Optional[int] = Query(10, ge=1, le=50, description="Giới hạn top sách và thể loại"),
    report_model: ReportModel = Depends(get_report_model),
    _: dict = Depends(get_current_user),
):
    return ReportResponse(
        kpis=ReportKPIs(**report_model.get_kpis()),
        top_books=[TopBookItem(**b) for b in report_model.get_top_books(limit)],
        top_categories=[TopCategoryItem(**c) for c in report_model.get_top_categories(limit)],
    )


@router.get("/export/excel")
def export_excel(
    report_type: str = Query("all", description="Loại báo cáo: books, borrows, members, all"),
    book_model: BookModel = Depends(get_book_model),
    borrow_model: BorrowModel = Depends(get_borrow_model),
    member_model: MemberModel = Depends(get_member_model),
    _: dict = Depends(get_current_user),
):
    wb = openpyxl.Workbook()
    today_str = date.today().strftime("%Y-%m-%d")

    if report_type in ("all", "books"):
        rows = [[b["id"], b["title"], b["author"], b["category"], b["total"], b["available"], b["total"] - b["available"]] for b in book_model.get_all()]
        _write_excel_sheet(wb, "Kho Sách", "BÁO CÁO KHO SÁCH — THƯ VIỆN LIBMASTER",
                           ["ID", "Tên Sách", "Tác Giả", "Thể Loại", "Tổng Số", "Sẵn Có", "Đang Mượn"], rows, center_cols=(1, 5, 6, 7))

    if report_type in ("all", "borrows"):
        rows = []
        for r in borrow_model.get_all():
            st = "Quá hạn" if r["status"] == "borrowed" and str(r["due_date"]) < today_str else ("Đang mượn" if r["status"] == "borrowed" else "Đã trả")
            rows.append([r["id"], r["member_name"], r["book_title"], str(r["borrow_date"]), str(r["due_date"]),
                         str(r["return_date"] or "-"), st, r.get("renew_count") or 0, r.get("fine_amount") or 0])
        _write_excel_sheet(wb, "Mượn Trả", "BÁO CÁO GIAO DỊCH MƯỢN TRẢ SÁCH",
                           ["Mã Phiếu", "Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Ngày Trả", "Trạng Thái", "Gia Hạn", "Tiền Phạt (VND)"],
                           rows, center_cols=(1, 4, 5, 6, 7, 8), right_cols=(9,))

    if report_type in ("all", "members"):
        rows = [[m["id"], m["name"], m["email"], m["phone"]] for m in member_model.get_all()]
        _write_excel_sheet(wb, "Độc Giả", "DANH SÁCH ĐỘC GIẢ THƯ VIỆN",
                           ["Mã Độc Giả", "Họ Và Tên", "Email", "Số Điện Thoại"], rows, center_cols=(1, 4))

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    filename = f"LibMaster_Report_{date.today().strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/export/pdf")
def export_pdf(
    report_type: str = Query("books", description="Loại báo cáo: books, borrows, members"),
    book_model: BookModel = Depends(get_book_model),
    borrow_model: BorrowModel = Depends(get_borrow_model),
    member_model: MemberModel = Depends(get_member_model),
    _: dict = Depends(get_current_user),
):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("MainTitle", parent=styles["Heading1"], fontName=_FONT_BOLD, fontSize=18, leading=22, textColor=colors.HexColor("#1E1B4B"), spaceAfter=6)
    subtitle_style = ParagraphStyle("SubTitle", parent=styles["Normal"], fontName=_FONT_FAMILY, fontSize=10, leading=14, textColor=colors.HexColor("#64748B"), spaceAfter=14)
    elements = []

    if report_type == "borrows":
        today = date.today().strftime("%Y-%m-%d")
        data = [["Mã", "Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Trạng Thái", "Phạt"]]
        for b in borrow_model.get_all()[:40]:
            st = "Quá hạn" if b["status"] == "borrowed" and str(b["due_date"]) < today else ("Đang mượn" if b["status"] == "borrowed" else "Đã trả")
            fine = f"{b.get('fine_amount', 0):,}đ" if b.get("fine_amount") else "-"
            data.append([str(b["id"]), str(b["member_name"])[:16], str(b["book_title"])[:22], str(b["borrow_date"]), str(b["due_date"]), st, fine])
        _add_pdf_section(elements, "BÁO CÁO GIAO DỊCH MƯỢN TRẢ", data, [30, 95, 130, 65, 65, 65, 55], title_style, subtitle_style)
    elif report_type == "members":
        data = [["ID", "Họ Và Tên", "Email", "Số Điện Thoại"]] + [
            [str(m["id"]), str(m["name"])[:25], str(m["email"])[:30], str(m["phone"])] for m in member_model.get_all()[:50]
        ]
        _add_pdf_section(elements, "DANH SÁCH ĐỘC GIẢ THƯ VIỆN", data, [40, 160, 180, 120], title_style, subtitle_style)
    else:
        data = [["ID", "Tên Sách", "Tác Giả", "Thể Loại", "Tổng", "Sẵn"]] + [
            [str(b["id"]), str(b["title"])[:26], str(b["author"])[:18], str(b["category"])[:16], str(b["total"]), str(b["available"])]
            for b in book_model.get_all()[:50]
        ]
        _add_pdf_section(elements, "BÁO CÁO DANH MỤC KHO SÁCH", data, [35, 175, 125, 105, 35, 35], title_style, subtitle_style)

    doc.build(elements)
    buffer.seek(0)
    filename = f"LibMaster_{report_type}_{date.today().strftime('%Y%m%d')}.pdf"
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
