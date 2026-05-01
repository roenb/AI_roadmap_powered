import pandas as pd
import io
import zipfile
import json
from typing import Dict, Any, List

class DataIngestionService:
    """Ingests LinkedIn ZIP data and maps to IAIso Identity Matrix."""
    @staticmethod
    def process_linkedin_zip(zip_content: bytes) -> Dict[str, Any]:
        results = {
            "email": "ANON_NODE",
            "current_title": "Strategic Architect",
            "skills": [],
            "persona_metadata": {},
            "experience_history": []
        }
        
        with zipfile.ZipFile(io.BytesIO(zip_content)) as z:
            files = z.namelist()
            
            # 1. Identity Linking (Emails.csv)
            if 'Emails.csv' in files:
                df = pd.read_csv(z.open('Emails.csv'))
                if not df.empty:
                    results["email"] = df.iloc[0]['Email Address']

            # 2. Skill Token Extraction (Skills.csv)
            if 'Skills.csv' in files:
                df = pd.read_csv(z.open('Skills.csv'))
                results["skills"] = df['Name'].dropna().tolist() if 'Name' in df.columns else []

            # 3. Persona & History (Positions.csv)
            if 'Positions.csv' in files:
                df = pd.read_csv(z.open('Positions.csv'))
                if not df.empty:
                    results["current_title"] = df.iloc[0]['Title']
                    results["experience_history"] = df.to_dict('records')

            # 4. Ad Targeting Persona Mirroring
            if 'Ad_Targeting.csv' in files:
                df = pd.read_csv(z.open('Ad_Targeting.csv'))
                results["persona_metadata"] = {"segments": df.iloc[:,0].tolist() if not df.empty else []}

        return results