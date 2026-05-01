import { AnalysisResult } from './ProfileAnalyzer';
import { getScenario } from '../data/IndustryMatrix';

export const personalizeTimeline = (defaultEvents: any[], user: AnalysisResult | null, manualRole?: string) => {
  // 1. Determine Role Source (Profile > Manual > Default)
  const targetRole = user?.currentRole || manualRole || 'Professional';
  
  // 2. Query the Matrix
  const scenario = getScenario(targetRole);

  return defaultEvents.map(event => {
    const newEvent = { ...event };

    // 3. Inject 2025 Content
    if (event.year === '2025') {
        newEvent.title = scenario.events.year_2025.title;
        newEvent.storyline = scenario.events.year_2025.desc;
        newEvent.reality_check = {
            source: "INDUSTRY SIGNAL",
            headline: scenario.events.year_2025.metric,
            date: "Q4 2024"
        };
    }

    // 4. Inject 2027 Content
    if (event.year === '2027') {
        newEvent.title = scenario.events.year_2027.title;
        newEvent.storyline = scenario.events.year_2027.desc;
        
        if (user) {
            newEvent.mechanical_context = `Your Risk Score: ${user.riskScore}%. ${scenario.events.year_2027.risk_msg}`;
        } else {
            newEvent.mechanical_context = scenario.events.year_2027.risk_msg;
        }
    }

    return newEvent;
  });
};