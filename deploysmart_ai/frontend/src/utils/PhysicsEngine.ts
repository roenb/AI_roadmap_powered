import { AnalysisResult } from './ProfileAnalyzer';

// [SYSTEM] PHYSICS ENGINE
// Calculates the 'Newtonian' forces acting on a career vector.

export interface PhysicsState {
  entropy: number;      // 0-100 (Complexity/Unpredictability of tasks)
  gravity: number;      // 0-100 (Pull of Automation/LLM capability)
  friction: number;     // 0-100 (Regulatory/Social resistance to AI)
  velocity: number;     // Speed of displacement
  verdict: 'STABLE' | 'DECAYING' | 'CRITICAL_FAILURE';
}

// Keyword mapping to physics properties
const LOW_ENTROPY_KEYWORDS = ['entry', 'scheduling', 'reporting', 'excel', 'copy', 'admin', 'coordination', 'data'];
const HIGH_ENTROPY_KEYWORDS = ['strategy', 'empathy', 'negotiation', 'architecture', 'crisis', 'complex', 'creative', 'leadership'];

export const calculatePhysics = (profile: AnalysisResult | null): PhysicsState => {
  if (!profile) return { entropy: 50, gravity: 50, friction: 50, velocity: 0, verdict: 'STABLE' };

  const skills = profile.topSkills || [];
  const role = profile.currentRole.toLowerCase();

  // 1. CALCULATE ENTROPY (Chaos/Humanity)
  let entropy = 50;
  skills.forEach(s => {
    if (HIGH_ENTROPY_KEYWORDS.some(k => s.toLowerCase().includes(k))) entropy += 10;
    if (LOW_ENTROPY_KEYWORDS.some(k => s.toLowerCase().includes(k))) entropy -= 10;
  });
  // Seniority adds entropy (harder to automate leaders)
  if (role.includes('senior') || role.includes('lead')) entropy += 10;
  if (role.includes('director') || role.includes('vp') || role.includes('head') || role.includes('chief')) entropy += 20;
  
  // Clamp
  entropy = Math.min(Math.max(entropy, 10), 95);

  // 2. CALCULATE GRAVITY (AI Pressure)
  // Tech and Finance have high gravity (easy to digitize data)
  let gravity = 60;
  if (role.includes('engineer') || role.includes('dev') || role.includes('analyst') || role.includes('programmer')) gravity += 20;
  if (role.includes('manager') || role.includes('admin') || role.includes('clerk')) gravity += 15;
  
  // 3. CALCULATE FRICTION (Resistance)
  // Healthcare/Law have high friction (regulation)
  let friction = 30;
  if (role.includes('health') || role.includes('legal') || role.includes('compliance') || role.includes('doctor') || role.includes('nurse')) friction += 40;

  // 4. RESULTANT VELOCITY
  // Velocity = (Gravity - Friction) / Entropy
  // High Gravity + Low Friction / Low Entropy = High Displacement Speed
  const velocityRaw = (gravity - (friction * 0.5)) / (entropy * 0.05);
  const velocity = Math.min(Math.max(velocityRaw, 0), 100);

  let verdict: PhysicsState['verdict'] = 'STABLE';
  if (velocity > 40) verdict = 'DECAYING';
  if (velocity > 75) verdict = 'CRITICAL_FAILURE';

  return { entropy, gravity, friction, velocity, verdict };
};