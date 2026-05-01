from typing import Optional
from weasyprint import HTML


def generate_pdf_bytes(title: str, body: Optional[str] = None) -> bytes:
    """Generate PDF bytes from title and body using WeasyPrint."""
    safe_title = title or "AI Roadmap"
    safe_body = body or "This is an automatically generated AI roadmap report."
    html = f"""
    <html>
      <head>
        <meta charset='utf-8'/>
        <title>{safe_title}</title>
        <style> body {{ font-family: DejaVu Sans, Arial, sans-serif; }} h1 {{ font-size: 20pt; }} p {{ font-size: 12pt; }} </style>
      </head>
      <body>
        <h1>{safe_title}</h1>
        <p>{safe_body}</p>
      </body>
    </html>
    """
    try:
        return HTML(string=html).write_pdf()
    except Exception as e:
        raise RuntimeError(f"PDF generation failed: {str(e)}")
