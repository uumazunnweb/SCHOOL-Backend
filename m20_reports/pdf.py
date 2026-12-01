"""Minimal, dependency-light PDF rendering (reportlab) for report cards, transcripts, certificates, payslips."""
import io


def render_table_pdf(title, school_name, header_lines, columns, rows, footer_lines=(), qr_text=None):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=title)
    st = getSampleStyleSheet()
    el = [Paragraph(f"<b>{school_name}</b>", st["Title"]), Paragraph(title, st["Heading2"])]
    for h in header_lines:
        el.append(Paragraph(h, st["Normal"]))
    el.append(Spacer(1, 10))
    if rows:
        t = Table([columns] + rows, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
        el.append(t)
    el.append(Spacer(1, 10))
    for f in footer_lines:
        el.append(Paragraph(f, st["Normal"]))
    if qr_text:
        el.append(Spacer(1, 12))
        el.append(Paragraph(f"Verify: {qr_text}", st["Italic"]))
    doc.build(el)
    return buf.getvalue()
