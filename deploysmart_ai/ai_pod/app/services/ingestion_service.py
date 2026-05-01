from sqlalchemy.orm import Session
from ..models import User, Company, Skill
import re

# List of generic email providers to ignore for B2B logic
GENERIC_DOMAINS = ['gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com', 'icloud.com']

def process_corporate_lead(db: Session, user: User, email: str):
    """
    Checks if the user email belongs to a company. If so, links/creates Company.
    """
    domain = email.split('@')[-1].lower()
    
    if domain in GENERIC_DOMAINS:
        return # Personal user, no B2B action
        
    # It's a corporate domain
    company = db.query(Company).filter(Company.domain == domain).first()
    
    if not company:
        # Create new Lead Company
        company = Company(name=domain.split('.')[0].capitalize(), domain=domain, lead_score=10)
        db.add(company)
        db.commit()
        db.refresh(company)
        
    # Link User
    user.company_id = company.id
    user.is_corporate_lead = True
    
    # Boost Lead Score
    company.lead_score += 10
    db.commit()

def parse_resume_text(text: str) -> list[str]:
    """
    Simple regex extraction for skills from raw resume text.
    In production, this would use an LLM or Named Entity Recognition.
    """
    detected_skills = []
    keywords = ['Python', 'React', 'AWS', 'Leadership', 'Management', 'SQL', 'Marketing', 'Sales', 'Strategy']
    
    for kw in keywords:
        if re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE):
            detected_skills.append(kw)
            
    return detected_skills

def process_resume_upload(db: Session, user: User, file_content: str):
    """
    Ingests resume text, extracts skills, and updates user profile.
    """
    # 1. Extract Skills
    new_skills = parse_resume_text(file_content)
    
    # 2. Save to DB
    count = 0
    for skill_name in new_skills:
        # Check duplicate
        exists = db.query(Skill).filter(Skill.user_id == user.id, Skill.name == skill_name).first()
        if not exists:
            db.add(Skill(user_id=user.id, name=skill_name, source="resume", proficiency="Intermediate"))
            count += 1
            
    db.commit()
    return count