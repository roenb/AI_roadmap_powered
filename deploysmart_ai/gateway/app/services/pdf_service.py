# gateway/app/services/pdf_service.py
from datetime import datetime
from weasyprint import HTML


def generate_pdf(report: dict) -> bytes:
    html = f"""
    <!DOCTYPE html>
    <html>
      <head>
        <meta charset="utf-8">
        <style>
          body {{
            font-family: Helvetica, Arial, sans-serif;
            margin: 40px;
            background: #f8f9fa;
          }}
          .logo {{
            height: 80px;
          }}
          .score {{
            font-size: 120px;
            color: #10b981;
            text-align: center;
          }}
          .ranking {{
            font-size: 32px;
            color: #6366f1;
            text-align: center;
          }}
        </style>
      </head>
      <body>
        <img src="file:///app/gateway/static/logo.png" class="logo">
        <h1>AI Readiness Report</h1>
        <div class="score">{report.get("score", 0)}%</div>
        <div class="ranking">{report.get("ranking", "")}</div>
        <hr>
        <p>Generated {datetime.utcnow().strftime("%B %d, %Y")}</p>
        <p>Powered by SmartTasks — a geshu.com, Inc. company</p>
      </body>
    </html>
    """
    return HTML(string=html).write_pdf()


def generate_pdf_report(report_data: dict) -> bytes:
    """
    Compatibility wrapper used by the /api/pdf route.

    The router imports `generate_pdf_report`, so we keep this name
    and delegate to `generate_pdf` to avoid breaking anything.
    """
    return generate_pdf(report_data)