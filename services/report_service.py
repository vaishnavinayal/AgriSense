"""
AgriSense - PDF Report Generation Service
Generates professional PDF reports using ReportLab (with pure-Python PDF fallback
if ReportLab is not installed in the active Python environment).
NO LLM APIs. All content is from actual analysis data.
"""
import os
import io
import textwrap
from datetime import datetime
from xml.sax.saxutils import escape as _xml_escape

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm, mm
    from reportlab.lib.colors import HexColor, white, black
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, PageBreak
    )
    HAS_REPORTLAB = True
    AGRI_GREEN = HexColor('#1A6B3C')
    AGRI_DARK = HexColor('#0F1D15')
    AGRI_LIGHT = HexColor('#D1FAE5')
    AGRI_BORDER = HexColor('#E2E8E5')
    GREY = HexColor('#5B6B62')
except ImportError:
    HAS_REPORTLAB = False


def _get_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        'AgriTitle', parent=styles['Title'], fontSize=22,
        textColor=AGRI_GREEN, spaceAfter=6, alignment=TA_CENTER
    ))
    styles.add(ParagraphStyle(
        'AgriSubtitle', parent=styles['Normal'], fontSize=11,
        textColor=GREY, alignment=TA_CENTER, spaceAfter=20
    ))
    styles.add(ParagraphStyle(
        'SectionHead', parent=styles['Heading2'], fontSize=14,
        textColor=AGRI_GREEN, spaceBefore=16, spaceAfter=8,
        borderWidth=0, leftIndent=0
    ))
    styles.add(ParagraphStyle(
        'BodyText2', parent=styles['Normal'], fontSize=10,
        textColor=AGRI_DARK, spaceAfter=6, alignment=TA_JUSTIFY,
        leading=14
    ))
    styles.add(ParagraphStyle(
        'SmallGrey', parent=styles['Normal'], fontSize=8,
        textColor=GREY, spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        'Disclaimer', parent=styles['Normal'], fontSize=8,
        textColor=GREY, spaceAfter=4, alignment=TA_JUSTIFY,
        leading=11, backColor=HexColor('#F9FAFB'),
    ))
    return styles


def _esc(val):
    return _xml_escape(str(val if val is not None else ''))


def _pdf_escape(text):
    """Escape ASCII text for a literal PDF string in content streams."""
    safe = str(text or '').encode('latin-1', 'replace').decode('latin-1')
    return safe.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def _generate_minimal_pdf(analysis_data):
    """Zero-dependency pure-Python valid PDF-1.4 fallback when ReportLab is absent."""
    lines = [
        ("AgriSense Analysis Report", True),
        (f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", False),
        ("-" * 78, False),
    ]
    inputs = analysis_data.get('input_values', {})
    if inputs:
        lines.append(("INPUT PARAMETERS", True))
        for k, v in inputs.items():
            val_str = f"{round(v, 2)}" if isinstance(v, (int, float)) else str(v)
            lines.append((f"  {k}: {val_str}", False))
        lines.append(("", False))

    pred = analysis_data.get('prediction', {})
    if pred:
        lines.append(("CROP SUITABILITY PREDICTION", True))
        lines.append((f"  Recommended Crop: {str(pred.get('crop', 'N/A')).title()}", False))
        lines.append((f"  Confidence: {float(pred.get('confidence', 0)):.1f}%", False))
        lines.append(("", False))

    soil = analysis_data.get('soil_analysis', {})
    if soil:
        lines.append(("SOIL ANALYSIS (Rule-Based ICAR)", True))
        lines.append((f"  Overall Health: {soil.get('overall_health', 'N/A')}", False))
        for nk in ('N', 'P', 'K'):
            ni = soil.get('nutrients', {}).get(nk, {})
            if ni:
                lines.append((f"  {ni.get('label', nk)}: {ni.get('value', 'N/A')} {ni.get('unit', '')} ({ni.get('status', 'N/A')})", False))
        for r in soil.get('recommendations', []):
            for w in textwrap.wrap(f"  * {r}", width=85):
                lines.append((w, False))
        lines.append(("", False))

    fert = analysis_data.get('fertilizer_guidance', {})
    if fert:
        lines.append(("FERTILIZER GUIDANCE", True))
        lines.append((f"  Status: {str(fert.get('overall_status', 'N/A')).title()}", False))
        if fert.get('summary'):
            for w in textwrap.wrap(f"  {fert['summary']}", width=85):
                lines.append((w, False))
        for rec in fert.get('recommendations', []):
            for w in textwrap.wrap(f"  * {rec.get('nutrient', '')} ({rec.get('status', '')}): {rec.get('explanation', '')}", width=85):
                lines.append((w, False))
        lines.append(("", False))

    disease = analysis_data.get('disease_result', {})
    if disease and disease.get('predicted_class'):
        lines.append(("DISEASE SCREENING SUMMARY", True))
        lines.append((f"  Predicted Class: {disease.get('predicted_class')}", False))
        lines.append((f"  Confidence: {float(disease.get('confidence', 0)):.1f}%", False))
        desc = disease.get('disease_info', {}).get('description', '')
        if desc:
            for w in textwrap.wrap(f"  {desc}", width=85):
                lines.append((w, False))
        lines.append(("", False))

    weather = analysis_data.get('weather', {})
    if weather and weather.get('current'):
        cur = weather['current']
        lines.append(("WEATHER SUMMARY (Open-Meteo)", True))
        lines.append((f"  Temp: {cur.get('temperature', 'N/A')} C | Humidity: {cur.get('humidity', 'N/A')}% | Rain: {cur.get('precipitation', 0)} mm", False))
        for adv in weather.get('advisories', []):
            for w in textwrap.wrap(f"  * [{adv.get('type', '')}] {adv.get('message', '')}", width=85):
                lines.append((w, False))
        lines.append(("", False))

    lines.append(("DISCLAIMER: Agricultural decision support report. Consult agronomists before acting.", False))

    # Split into A4 pages (max ~48 lines per page)
    pages_lines = [lines[i:i + 48] for i in range(0, len(lines), 48)] or [[]]
    objects = []  # index 0 -> obj 1

    # Obj 1: Catalog, Obj 2: Pages placeholder, Obj 3: F1 regular, Obj 4: F2 bold
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"")  # placeholder
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_obj_nums = []
    for pg_lines in pages_lines:
        stream_cmds = ["BT", "/F2 13 Tf", "50 790 Td"]
        y = 790
        first = True
        for text, is_bold in pg_lines:
            font = "/F2 10.5 Tf" if is_bold else "/F1 9.5 Tf"
            stream_cmds.append(font)
            if not first:
                stream_cmds.append("0 -14 Td")
                y -= 14
            first = False
            stream_cmds.append(f"({_pdf_escape(text)}) Tj")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode('latin-1', 'replace')
        content_obj_num = len(objects) + 1
        objects.append(f"<< /Length {len(stream_bytes)} >>\nstream\n".encode('latin-1') + stream_bytes + b"\nendstream")
        page_obj_num = len(objects) + 1
        page_obj_nums.append(page_obj_num)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {content_obj_num} 0 R >>".encode('latin-1')
        )

    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects[1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>".encode('latin-1')

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj_bytes in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode('latin-1'))
        out.extend(obj_bytes)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode('latin-1'))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode('latin-1'))
    out.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode('latin-1'))
    return bytes(out)


def generate_pdf_report(analysis_data):
    """
    Generate a PDF report from analysis data.

    Args:
        analysis_data: dict containing crop prediction, soil analysis,
                       fertilizer guidance, disease results, weather data, etc.

    Returns:
        bytes of the generated PDF
    """
    if not HAS_REPORTLAB:
        return _generate_minimal_pdf(analysis_data)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=2*cm, bottomMargin=2*cm,
        leftMargin=2*cm, rightMargin=2*cm
    )
    styles = _get_styles()
    elements = []

    # Header
    elements.append(Paragraph("AgriSense Analysis Report", styles['AgriTitle']))
    elements.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        styles['AgriSubtitle']
    ))
    elements.append(HRFlowable(width="100%", thickness=1, color=AGRI_GREEN))
    elements.append(Spacer(1, 12))

    # Input Parameters
    inputs = analysis_data.get('input_values', {})
    if inputs:
        elements.append(Paragraph("Input Parameters", styles['SectionHead']))
        input_table_data = [['Parameter', 'Value']]
        param_labels = {
            'N': 'Nitrogen (kg/ha)', 'P': 'Phosphorus (kg/ha)',
            'K': 'Potassium (kg/ha)', 'temperature': 'Temperature (°C)',
            'humidity': 'Humidity (%)', 'ph': 'pH', 'rainfall': 'Rainfall (mm)'
        }
        for key, val in inputs.items():
            label = param_labels.get(key, key)
            val_fmt = str(round(val, 2)) if isinstance(val, (int, float)) else str(val)
            input_table_data.append([label, val_fmt])

        t = Table(input_table_data, colWidths=[9*cm, 7*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), AGRI_GREEN),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, AGRI_BORDER),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, AGRI_LIGHT]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 12))

    # Crop Prediction
    pred = analysis_data.get('prediction', {})
    if pred:
        elements.append(Paragraph("Crop Recommendation", styles['SectionHead']))
        elements.append(Paragraph(
            f"<b>Source:</b> AgriSense Crop Suitability Model", styles['SmallGrey']
        ))
        crop = pred.get('crop', 'N/A')
        conf = pred.get('confidence', 0)
        elements.append(Paragraph(
            f"<b>Recommended Crop:</b> {crop.title()}", styles['BodyText2']
        ))
        elements.append(Paragraph(
            f"<b>Model Confidence:</b> {conf:.1f}%", styles['BodyText2']
        ))
        model_info = pred.get('model_info', {})
        if model_info:
            elements.append(Paragraph(
                f"<b>Model:</b> {model_info.get('model_name', 'N/A')} | "
                f"Test Accuracy: {(model_info.get('model_accuracy', 0) * 100):.1f}%",
                styles['SmallGrey']
            ))

        # Top predictions table
        top = pred.get('top_predictions', [])
        if top:
            tp_data = [['Crop', 'Probability']]
            for t_item in top[:5]:
                tp_data.append([t_item['crop'].title(), f"{t_item['probability']:.1f}%"])
            tp_table = Table(tp_data, colWidths=[9*cm, 7*cm])
            tp_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), AGRI_GREEN),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, AGRI_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, AGRI_LIGHT]),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(Spacer(1, 6))
            elements.append(tp_table)
        elements.append(Spacer(1, 12))

    # Soil Analysis
    soil = analysis_data.get('soil_analysis', {})
    if soil:
        elements.append(Paragraph("Soil Analysis", styles['SectionHead']))
        elements.append(Paragraph(
            "<b>Source:</b> Rule-based interpretation (ICAR guidelines)", styles['SmallGrey']
        ))
        elements.append(Paragraph(
            f"<b>Overall Soil Health:</b> {soil.get('overall_health', 'N/A')}", styles['BodyText2']
        ))
        nutrients = soil.get('nutrients', {})
        if nutrients:
            n_data = [['Nutrient', 'Value', 'Status']]
            for nut_key in ['N', 'P', 'K']:
                n_info = nutrients.get(nut_key, {})
                n_data.append([
                    n_info.get('label', nut_key),
                    f"{n_info.get('value', 'N/A')} {n_info.get('unit', '')}",
                    n_info.get('status', 'N/A')
                ])
            ph_info = soil.get('ph', {})
            n_data.append(['pH', str(ph_info.get('value', 'N/A')), ph_info.get('category', 'N/A')])

            n_table = Table(n_data, colWidths=[5*cm, 5.5*cm, 5.5*cm])
            n_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), AGRI_GREEN),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, AGRI_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, AGRI_LIGHT]),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(n_table)

        recs = soil.get('recommendations', [])
        if recs:
            elements.append(Spacer(1, 6))
            for r in recs:
                elements.append(Paragraph(f"• {_esc(r)}", styles['BodyText2']))
        elements.append(Spacer(1, 12))

    # Fertilizer Guidance
    fert = analysis_data.get('fertilizer_guidance', {})
    if fert:
        elements.append(Paragraph("Fertilizer Guidance", styles['SectionHead']))
        elements.append(Paragraph(
            "<b>Source:</b> Rule-based (agricultural nutrient thresholds)", styles['SmallGrey']
        ))
        elements.append(Paragraph(
            f"<b>Status:</b> {_esc(str(fert.get('overall_status', 'N/A')).title())}", styles['BodyText2']
        ))
        if fert.get('summary'):
            elements.append(Paragraph(_esc(fert.get('summary', '')), styles['BodyText2']))
        for rec in fert.get('recommendations', []):
            elements.append(Paragraph(
                f"<b>{_esc(rec.get('nutrient', ''))} — {_esc(rec.get('status', ''))}:</b> {_esc(rec.get('explanation', ''))}",
                styles['BodyText2']
            ))
        elements.append(Spacer(1, 12))

    # Disease Detection
    disease = analysis_data.get('disease_result', {})
    if disease and disease.get('predicted_class'):
        elements.append(Paragraph("Disease Detection", styles['SectionHead']))
        elements.append(Paragraph(
            "<b>Source:</b> Automated Leaf Disease Screening", styles['SmallGrey']
        ))
        elements.append(Paragraph(
            f"<b>Predicted Class:</b> {_esc(disease.get('predicted_class', 'N/A'))}",
            styles['BodyText2']
        ))
        elements.append(Paragraph(
            f"<b>Confidence:</b> {float(disease.get('confidence', 0)):.1f}%",
            styles['BodyText2']
        ))
        if disease.get('disease_info', {}).get('description'):
            elements.append(Paragraph(
                _esc(disease['disease_info']['description']), styles['BodyText2']
            ))
        elements.append(Spacer(1, 12))

    # Weather
    weather = analysis_data.get('weather', {})
    if weather and weather.get('current'):
        elements.append(Paragraph("Weather Summary", styles['SectionHead']))
        elements.append(Paragraph(
            "<b>Source:</b> Open-Meteo API (external weather data)", styles['SmallGrey']
        ))
        cur = weather['current']
        elements.append(Paragraph(
            f"Temperature: {_esc(cur.get('temperature', 'N/A'))}°C | "
            f"Humidity: {_esc(cur.get('humidity', 'N/A'))}% | "
            f"Precipitation: {_esc(cur.get('precipitation', 0))} mm | "
            f"Wind: {_esc(cur.get('wind_speed', 'N/A'))} km/h",
            styles['BodyText2']
        ))
        advisories = weather.get('advisories', [])
        if advisories:
            elements.append(Paragraph("<b>Advisories:</b>", styles['BodyText2']))
            for adv in advisories:
                elements.append(Paragraph(
                    f"• [{_esc(adv.get('type', ''))}] {_esc(adv.get('message', ''))}",
                    styles['BodyText2']
                ))
        elements.append(Spacer(1, 12))

    # Disclaimer
    elements.append(HRFlowable(width="100%", thickness=0.5, color=AGRI_BORDER))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph("Limitations and Disclaimer", styles['SectionHead']))
    disclaimer_text = (
        "This report is generated by the AgriSense agricultural decision support platform. "
        "Crop recommendations are based on machine learning models trained on historical agricultural "
        "data and should be treated as suggestions, not guarantees. Soil analysis and fertilizer "
        "guidance use rule-based interpretation of standard agricultural guidelines. Disease detection "
        "uses deep learning image classification and results are preliminary — field confirmation by a "
        "qualified agronomist is recommended. Weather data is sourced from external APIs and may not "
        "reflect exact local conditions. Market price data shown may be sample/historical data for "
        "demonstration purposes. Government scheme eligibility is indicative only. Always consult "
        "local agricultural extension services, certified soil testing laboratories, and official "
        "government sources before making farming decisions."
    )
    elements.append(Paragraph(disclaimer_text, styles['Disclaimer']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(
        f"© {datetime.now().year} AgriSense — Data-driven decisions for smarter farming",
        styles['SmallGrey']
    ))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
