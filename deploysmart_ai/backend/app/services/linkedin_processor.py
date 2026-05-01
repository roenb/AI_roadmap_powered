import pandas as pd
import io
import zipfile
from typing import Dict, Any, List

class LinkedInProcessor:
    """Processes Robust and Basic LinkedIn ZIP exports into IAIso Data Nodes."""
    @staticmethod
    def process_zip(zip_bytes: bytes) -> Dict[str, Any]:
        extracted_data = {"email": None, "title": None, "skills": [], "persona_tags": []}
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
            # 1. Identity Extraction (Emails.csv)
            if 'Emails.csv' in z.namelist():
                df = pd.read_csv(z.open('Emails.csv'))
                extracted_data["email"] = df.iloc[0]['Email Address'] if not df.empty else None

            # 2. Career Path Extraction (Positions.csv)
            if 'Positions.csv' in z.namelist():
                df = pd.read_csv(z.open('Positions.csv'))
                if not df.empty:
                    extracted_data["title"] = df.iloc[0]['Title']
                    extracted_data["experience"] = df.to_dict('records')

            # 3. Skill Token Extraction (Skills.csv)
            if 'Skills.csv' in z.namelist():
                df = pd.read_csv(z.open('Skills.csv'))
                extracted_data["skills"] = df['Name'].tolist() if 'Name' in df.columns else []

            # 4. Persona Mirroring (Ad_Targeting.csv)
            if 'Ad_Targeting.csv' in z.namelist():
                df = pd.read_csv(z.open('Ad_Targeting.csv'))
                extracted_data["persona_tags"] = df.iloc[:, 0].tolist() if not df.empty else []

        return extracted_data