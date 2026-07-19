import csv
import io
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from typing import List, Dict, Any

def generate_csv_report(data: List[Dict[str, Any]], headers: List[str]) -> bytes:
    """
    Assembles input dataset to standard CSV bytes stream.
    """
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    for row in data:
        # Filter row keys
        writer.writerow({h: row.get(h, "") for h in headers})
    return output.getvalue().encode('utf-8')

def generate_excel_report(data: List[Dict[str, Any]], headers: List[str], sheet_name: str = "Sheet1") -> bytes:
    """
    Compiles input dataset to Openpyxl Excel sheet workbook binary stream.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    
    # Headers
    ws.append(headers)
    
    # Rows
    for row in data:
        ws.append([row.get(h, "") for h in headers])
        
    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()

def generate_pdf_report(title: str, paragraphs: List[str]) -> bytes:
    """
    Draws structural text paragraphs to ReportLab PDF canvas.
    """
    output = io.BytesIO()
    p = canvas.Canvas(output, pagesize=letter)
    width, height = letter
    
    # Draw Title Header
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, height - 50, title)
    
    # Draw Horizontal Divider
    p.setStrokeColorRGB(0.1, 0.6, 0.5)
    p.setLineWidth(2)
    p.line(50, height - 60, width - 50, height - 60)
    
    # Draw Text Paragraphs
    p.setFont("Helvetica", 10)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    y = height - 100
    for text in paragraphs:
        if y < 50:
            p.showPage()
            p.setFont("Helvetica", 10)
            y = height - 50
        p.drawString(50, y, text)
        y -= 25
        
    p.showPage()
    p.save()
    return output.getvalue()
