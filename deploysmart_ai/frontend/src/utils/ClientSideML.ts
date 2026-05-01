interface PhysicsParams {
  entropy: number;
  gravity: number;
  friction: number;
}

interface ScoredTask {
  name: string;
  complexity: number; // 0-100: How hard is this to automate?
  category: 'ROUTINE' | 'COGNITIVE' | 'STRATEGIC';
}

const DICTIONARY = {
  high_entropy: ['strategy', 'lead', 'negotiate', 'empathy', 'complex', 'creative', 'architect', 'human', 'vision', 'management'],
  high_gravity: ['data', 'entry', 'report', 'schedule', 'copy', 'code', 'syntax', 'draft', 'calculate', 'analysis', 'research'],
  high_friction: ['compliance', 'legal', 'medical', 'safety', 'gdpr', 'audit', 'ethics', 'patient', 'confidential']
};

// 1. GLOBAL TEXT ANALYSIS
export const analyzeTextVector = (text: string): PhysicsParams => {
  const tokens = text.toLowerCase().split(/\\W+/);
  let e = 50, g = 50, f = 30;

  tokens.forEach(t => {
    if (DICTIONARY.high_entropy.includes(t)) e += 5;
    if (DICTIONARY.high_gravity.includes(t)) g += 5;
    if (DICTIONARY.high_friction.includes(t)) f += 8;
  });

  return {
    entropy: Math.min(95, Math.max(10, e)),
    gravity: Math.min(95, Math.max(10, g)),
    friction: Math.min(90, Math.max(10, f))
  };
};

// 2. INDIVIDUAL SKILL SCORING (For the Task List)
export const scoreSkills = (skills: string[]): ScoredTask[] => {
  return skills.map(skill => {
    const lower = skill.toLowerCase();
    let complexity = 50;
    let category: ScoredTask['category'] = 'COGNITIVE';

    // Heuristic Scoring
    if (DICTIONARY.high_gravity.some(k => lower.includes(k))) {
        complexity = 30; // Easy to automate
        category = 'ROUTINE';
    }
    if (DICTIONARY.high_entropy.some(k => lower.includes(k))) {
        complexity = 85; // Hard to automate
        category = 'STRATEGIC';
    }
    if (DICTIONARY.high_friction.some(k => lower.includes(k))) {
        complexity += 15; // Regulation adds drag
    }

    // Add random variance for demo visual interest if generic
    if (complexity === 50) complexity = 40 + Math.floor(Math.random() * 30);

    return { name: skill, complexity, category };
  }).sort((a, b) => a.complexity - b.complexity); // Sort easiest to hardest
};