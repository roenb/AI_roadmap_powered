import { ExtractedData } from './ArchiveProcessor';

export interface AnalysisResult {
  fullName: string;
  currentRole: string;
  yearsExperience: number;
  track: 'IC' | 'MANAGER';
  riskScore: number; // 0-100
  topSkills: string[];
}

export const analyzeProfile = (data: ExtractedData): AnalysisResult => {
  const positions = data.positions || [];
  const skills = data.skills || [];
  const profile = data.profile || {};

  // 1. Identity
  const fullName = `${profile['First Name'] || 'User'} ${profile['Last Name'] || ''}`.trim();

  // 2. Current Role
  const currentPos = positions[0] || { Title: 'Unknown Role' };
  const currentRole = currentPos.Title || 'Professional';

  // 3. Track Detection (Heuristic)
  const managerKeywords = ['Manager', 'Director', 'Head', 'VP', 'Chief', 'Lead', 'Principal'];
  const isManager = managerKeywords.some(kw => currentRole.includes(kw));
  const track = isManager ? 'MANAGER' : 'IC';

  // 4. Experience Calc (Rough)
  const yearsExperience = positions.length * 1.5; // Avg 1.5 years per role approximation

  // 5. Risk Score Calculation (The "Mechanics")
  // Admin/Manual keywords increase risk. Strategic/Technical keywords decrease it.
  let risk = 50;
  const highRiskKeywords = ['Coordinator', 'Assistant', 'Specialist', 'Analyst', 'Entry'];
  const lowRiskKeywords = ['Architect', 'Strategy', 'Director', 'Principal'];

  if (highRiskKeywords.some(kw => currentRole.includes(kw))) risk += 20;
  if (lowRiskKeywords.some(kw => currentRole.includes(kw))) risk -= 15;
  
  // Skill buffer
  if (skills.length > 20) risk -= 10;

  return {
    fullName,
    currentRole,
    yearsExperience,
    track,
    riskScore: Math.max(10, Math.min(90, risk)),
    topSkills: skills.slice(0, 5).map((s: any) => s.Name)
  };
};