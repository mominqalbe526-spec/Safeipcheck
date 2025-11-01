import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Flowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.graphics.shapes import Drawing, Rect

# --- Define Theme Colors (White Background) ---
COLOR_PRIMARY = colors.HexColor("#00A3FF")
COLOR_SUCCESS = colors.HexColor("#28a745")
COLOR_WARN = colors.HexColor("#ffc107")
COLOR_DANGER = colors.HexColor("#dc3545")

COLOR_BG = colors.HexColor("#ffffff") # White background
COLOR_CARD = colors.HexColor("#f8f9fa") # Light grey for cards/alt rows
COLOR_BORDER = colors.HexColor("#dee2e6") # Light border for tables
COLOR_TEXT = colors.HexColor("#212529") # Dark text
COLOR_TEXT_LIGHT = colors.HexColor("#6c757d") # Muted text for header/footer
COLOR_WHITE = colors.HexColor("#ffffff") # For text on primary blue background

# --- Custom Page Template (Header/Footer) ---
def header_footer(canvas, doc):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    
    # --- Draw Page Background ---
    canvas.setFillColor(COLOR_BG)
    canvas.rect(0, 0, doc.width + 2*doc.leftMargin, doc.height + 2*doc.topMargin, fill=1, stroke=0)

    # --- Header ---
    header_y = doc.height + doc.topMargin + 0.5*inch
    
    canvas.setFillColor(COLOR_PRIMARY)
    canvas.rect(0, header_y + 0.35*inch, doc.width + 2*doc.leftMargin, 0.15*inch, fill=1, stroke=0)

    canvas.setFillColor(COLOR_TEXT) 
    canvas.setFont('Helvetica-Bold', 18)
    
    # --- MODIFIED: Dynamic Title ---
    # Check if a custom title is set for the doc
    title = getattr(doc, 'report_title', "SafeIPCheck // Security Report")
    canvas.drawString(doc.leftMargin, header_y, title)
    # -----------------------------
    
    date_str = datetime.now().strftime("%B %d, %Y")
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(COLOR_TEXT_LIGHT)
    canvas.drawRightString(doc.width + doc.leftMargin, header_y, f"Generated: {date_str}")
    
    # Header Line below text
    canvas.setStrokeColor(COLOR_BORDER)
    canvas.setLineWidth(1)
    canvas.line(doc.leftMargin, header_y - 0.15*inch, doc.width + doc.leftMargin, header_y - 0.15*inch)

    # --- Footer ---
    if page_num > 1:
        footer_y = doc.bottomMargin / 2
        canvas.setFont('Helvetica', 9)
        canvas.setFillColor(COLOR_TEXT_LIGHT)
        canvas.drawRightString(doc.width + doc.leftMargin, footer_y, f"Page {page_num}")

    canvas.restoreState()


def _get_risk_color(level_text):
    if "Risk" in level_text: return COLOR_DANGER
    if "Moderate" in level_text: return COLOR_WARN
    return COLOR_SUCCESS

# --- HELPER: Get Styles ---
def _get_pdf_styles():
    """Returns a stylesheet object with all our custom styles."""
    styles = getSampleStyleSheet()
    
    styles['h1'].fontName = 'Helvetica-Bold'
    styles['h1'].fontSize = 18
    styles['h1'].textColor = COLOR_PRIMARY
    styles['h1'].spaceAfter = 14

    styles['h2'].fontName = 'Helvetica-Bold'
    styles['h2'].fontSize = 14
    styles['h2'].textColor = COLOR_TEXT 
    styles['h2'].spaceAfter = 8 

    styles['BodyText'].fontSize = 10
    styles['BodyText'].textColor = COLOR_TEXT
    styles['BodyText'].leading = 14

    # Add NEW styles (with unique names)
    styles.add(ParagraphStyle(name='BodyRight',
                              fontSize=10, leading=14, 
                              textColor=COLOR_TEXT, alignment=TA_RIGHT))
    styles.add(ParagraphStyle(name='TblHeader', 
                              fontName='Helvetica-Bold', fontSize=10,
                              textColor=COLOR_WHITE, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name='RecBullet', 
                              fontSize=10, leading=14,
                              textColor=COLOR_TEXT, leftIndent=10))
    return styles

# --- HELPER: Create Card Table ---
def _create_card_table(title, data, col_widths, styles):
    """Helper function to create our standard styled table."""
    # Create Paragraph objects for the header
    header_row = [Paragraph(cell, styles['TblHeader']) for cell in data[0]]
    
    # Create Paragraph objects for the body rows
    body_rows = []
    for i, row in enumerate(data[1:]):
        processed_row = []
        for j, cell_content in enumerate(row):
            if isinstance(cell_content, Paragraph):
                processed_row.append(cell_content)
            else:
                style_name = 'BodyRight' if j > 0 else 'BodyText'
                processed_row.append(Paragraph(str(cell_content), styles[style_name]))
        body_rows.append(processed_row)

    table_data = [header_row] + body_rows
    
    table = Table(table_data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 1, COLOR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), COLOR_PRIMARY), 
        ('BOTTOMPADDING', (0,0), (-1,0), 10),
        ('TOPPADDING', (0,0), (-1,0), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [COLOR_CARD, COLOR_BG]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,1), (-1,-1), 8),
        ('TOPPADDING', (0,1), (-1,-1), 8),
    ]))
    
    return [Paragraph(title, styles['h2']), Spacer(1, 0.1*inch), table, Spacer(1, 0.2*inch)]

# --- ================================== ---
# ---     MAIN PDF REPORT GENERATOR      ---
# --- ================================== ---
def generate_pdf_report(data):
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=inch, leftMargin=inch,
                            topMargin=1.2*inch, bottomMargin=inch)
    
    # Set the title for the header
    doc.report_title = "SafeIPCheck // Security Report"
    
    styles = _get_pdf_styles()
    story = []
    
    # --- Get Data ---
    risk_data = data.get('risk', {})
    ip_info = data.get('ip_info', {})
    speed_data = data.get('speed', {})
    security_data = data.get('vpn_proxy', {})
    reputation_data = data.get('reputation', {})
    
    risk_score = risk_data.get('score', 0)
    risk_level = risk_data.get('level', 'N/A')
    risk_color = _get_risk_color(risk_level)

    # === AT-A-GLANCE SECTION (2-Column) ===
    
    risk_level_style = ParagraphStyle(name='RiskLevel', 
                                      fontName='Helvetica-Bold', 
                                      fontSize=18, textColor=risk_color)
    risk_score_style = ParagraphStyle(name='RiskScore', 
                                      fontName='Helvetica-Bold', fontSize=32,
                                      textColor=COLOR_TEXT) 
    
    risk_content = [
        Paragraph("Overall Risk Score", styles['h2']),
        Spacer(1, 0.1*inch),
        Paragraph(risk_level, risk_level_style),
        Paragraph(f"{risk_score} <font size=18>/ 100</font>", risk_score_style),
    ]
    
    location_parts = [ip_info.get('city'), ip_info.get('region'), ip_info.get('country')]
    location = ", ".join([part for part in location_parts if part]) or 'N/A'
    
    conn_table_data = [
        [Paragraph("Public IP:", styles['BodyText']), Paragraph(ip_info.get('ip', 'N/A'), styles['BodyRight'])],
        [Paragraph("ISP:", styles['BodyText']), Paragraph(ip_info.get('isp', 'N/A'), styles['BodyRight'])],
        [Paragraph("Organization:", styles['BodyText']), Paragraph(ip_info.get('org', 'N/A'), styles['BodyRight'])],
        [Paragraph("Location:", styles['BodyText']), Paragraph(location, styles['BodyRight'])],
    ]
    conn_table = Table(conn_table_data, colWidths=[1.1*inch, 2.7*inch])
    conn_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    
    conn_content = [
        Paragraph("Connection Details", styles['h2']),
        Spacer(1, 0.1*inch),
        conn_table
    ]
    
    at_a_glance_table = Table([[risk_content, conn_content]], 
                              colWidths=[3.2*inch, 4*inch],
                              rowHeights=[1.5*inch]) 
    at_a_glance_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (1,0), (1,0), 0.2*inch),
    ]))
    
    story.append(at_a_glance_table)
    story.append(Spacer(1, 0.2 * inch)) 

    # === SECURITY & ANONYMITY ===
    abuse_score = reputation_data.get('abuseConfidenceScore', 0)
    
    def status_para(text, is_bad):
        color = COLOR_DANGER if is_bad else COLOR_SUCCESS
        style = ParagraphStyle(name=f'Status_{text}_{is_bad}', fontSize=10, textColor=color, alignment=TA_RIGHT)
        return Paragraph(text, style)

    security_data_list = [
        ["Check", "Status"],
        ["VPN Detected", status_para("Detected" if security_data.get('vpn') else "Not Detected", security_data.get('vpn'))],
        ["Proxy Detected", status_para("Detected" if security_data.get('proxy') else "Not Detected", security_data.get('proxy'))],
        ["Tor Node", status_para("Detected" if security_data.get('tor') else "Not Detected", security_data.get('tor'))],
        ["Abuse Score (> 20)", status_para(f"{abuse_score}/100", abuse_score > 20)],
    ]
    
    story.extend(_create_card_table("Security & Anonymity", security_data_list, [5*inch, 2*inch], styles))

    # === NETWORK PERFORMANCE ===
    perf_data_list = [
        ["Metric", "Result"],
        ["Download Speed", Paragraph(f"{speed_data.get('download', 0):.2f} Mbps", styles['BodyRight'])],
        ["Upload Speed", Paragraph(f"{speed_data.get('upload', 0):.2f} Mbps", styles['BodyRight'])],
        ["Ping / Latency", Paragraph(f"{speed_data.get('ping', 0):.0f} ms", styles['BodyRight'])],
    ]
    story.extend(_create_card_table("Network Performance", perf_data_list, [3.5*inch, 3.5*inch], styles))
    
    # === RECOMMENDATIONS ===
    story.append(Paragraph("Recommendations", styles['h2']))
    story.append(Spacer(1, 0.1*inch))
    
    recs = risk_data.get('recommendations', [])
    if recs:
        for rec in recs:
            p = Paragraph(f"<font color='{COLOR_PRIMARY}'>•</font> {rec}", styles['RecBullet'])
            story.append(p)
    else:
        story.append(Paragraph("No specific recommendations.", styles['BodyText']))
    
    # --- Build the PDF ---
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    
    buffer.seek(0)
    return buffer


# --- ======================================== ---
# ---     NEW STABILITY PDF REPORT GENERATOR     ---
# --- ======================================== ---
def generate_stability_pdf_report(data):
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=inch, leftMargin=inch,
                            topMargin=1.2*inch, bottomMargin=inch)
    
    # Set the title for the header
    doc.report_title = "SafeIPCheck // Live Stability Report"
                            
    styles = _get_pdf_styles()
    story = []
    
    # --- Get Data ---
    perf_data = data.get('performance', {})
    advisor_data = data.get('advisor', {})
    ip_info = data.get('ip_info', {}) # Get IP info we saved
    
    # === CONNECTION INFO ===
    story.append(Paragraph("Connection Details", styles['h2']))
    story.append(Spacer(1, 0.1*inch))
    
    conn_table_data = [
        [Paragraph("Public IP:", styles['BodyText']), Paragraph(ip_info.get('ip', 'N/A'), styles['BodyRight'])],
        [Paragraph("ISP:", styles['BodyText']), Paragraph(ip_info.get('isp', 'N/A'), styles['BodyRight'])],
    ]
    conn_table = Table(conn_table_data, colWidths=[1.1*inch, 5.9*inch])
    # Simple style for this small table
    conn_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LINEBELOW', (0, -1), (-1, -1), 1, COLOR_BORDER), # Add lines between rows
        ('LINEBELOW', (0, 0), (-1, 0), 1, COLOR_BORDER),
    ]))
    story.append(conn_table)
    story.append(Spacer(1, 0.2*inch))
    
    # === STABILITY TEST RESULTS ===
    stability_data_list = [
        ["Metric", "Average Result"],
        ["Download", Paragraph(f"{perf_data.get('download', 0):.2f} Mbps", styles['BodyRight'])],
        ["Upload", Paragraph(f"{perf_data.get('upload', 0):.2f} Mbps", styles['BodyRight'])],
        ["Ping / Latency", Paragraph(f"{perf_data.get('ping', 0):.0f} ms", styles['BodyRight'])],
    ]
    story.extend(_create_card_table("Live Test Results", stability_data_list, [3.5*inch, 3.5*inch], styles))

    # === SMART APP ADVISOR ===
    
    # Helper to create styled paragraphs for advisor
    def advisor_status_para(text):
        if "✅" in text: color = COLOR_SUCCESS
        elif "⚠️" in text: color = COLOR_WARN
        else: color = COLOR_DANGER
        style = ParagraphStyle(name=f'Advisor_{text}', fontSize=10, textColor=color, alignment=TA_RIGHT)
        return Paragraph(text, style)
        
    def advisor_comment_para(text):
        style = ParagraphStyle(name=f'Comment_{text[:10]}', fontSize=9, textColor=COLOR_TEXT_LIGHT, leading=12)
        return Paragraph(text, style)

    # Build the table data
    advisor_table_data = [
        ["Application", "Status", "Comment"]
    ]
    for app_name, details in advisor_data.items():
        advisor_table_data.append([
            Paragraph(app_name, styles['BodyText']),
            advisor_status_para(details.get('status', 'N/A')),
            advisor_comment_para(details.get('comment', 'N/A'))
        ])

    story.extend(_create_card_table("Smart App Advisor", advisor_table_data, [2.5*inch, 1.5*inch, 3*inch], styles))
    
    # --- Build the PDF ---
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    
    # --- THIS IS THE FIX ---
    # I was missing these two lines in the new function
    buffer.seek(0)
    return buffer
    # ----------------------