export type UserPersona = 'CURIOUS' | 'SKEPTIC' | 'ENGAGED' | 'SKIMMER' | 'DEFAULT';

export interface AtomicContent {
  hero: {
    badge: string;
    title: string;
    subtitle: string;
  };
  hud: {
    badge: string;
    placeholder: string;
    button: string;
  };
  story: {
    title_prefix: string;
    subtitle: string;
  };
  gateway: {
    title: string;
    blue_pill_desc: string;
    red_pill_desc: string;
  };
}

export const STORY_MATRIX: Record<string, Record<string, Record<UserPersona, AtomicContent>>> = {
  // DEFAULT FALLBACK
  "General": {
    "General": {
      "DEFAULT": {
        hero: {
          badge: "IAIso FORECAST PROTOCOL v5.0",
          title: "THE TRAJECTORY OF<br/>AUTOMATION",
          subtitle: "Mapping the inevitable shift from human labor to agentic workflows. Understand your position on the curve."
        },
        hud: {
          badge: "JOB_ROADMAP_GENERATOR_V5",
          placeholder: "e.g. Graphic Designer, Data Analyst...",
          button: "INITIATE ANALYSIS"
        },
        story: {
          title_prefix: "THE EVOLUTION OF A",
          subtitle: "A probabilistic timeline of your role's agentic integration."
        },
        gateway: {
          title: "WHAT WILL YOU DO NEXT?",
          blue_pill_desc: "Stay comfortable. Receive weekly digests. Watch the wave from the shore.",
          red_pill_desc: "Audit the simulation. See exactly which of your specific skills are being deprecated."
        }
      },
      "SKEPTIC": {
        hero: {
          badge: "VERIFIABLE FORECAST DATA",
          title: "DATA DOES NOT<br/>LIE",
          subtitle: "Ignore the hype. Look at the efficiency metrics. The shift is mathematical, not magical."
        },
        hud: {
          badge: "PROBABILITY ENGINE",
          placeholder: "Test your role against the model...",
          button: "RUN SIMULATION"
        },
        story: {
          title_prefix: "THE CALCULATED PATH FOR A",
          subtitle: "Based on current adoption rates and compute cost deflation."
        },
        gateway: {
          title: "SEE THE EVIDENCE",
          blue_pill_desc: "Get the raw data reports. No narrative, just numbers.",
          red_pill_desc: "Verify your own profile against the global dataset."
        }
      },
      "ENGAGED": {
        hero: {
          badge: "AGENTIC STRATEGY NETWORK",
          title: "DESIGN YOUR<br/>FUTURE ROLE",
          subtitle: "The automation wave is an opportunity for those who learn to surf. Pivot from operator to architect."
        },
        hud: {
          badge: "CAREER ARCHITECT",
          placeholder: "Define your target vector...",
          button: "BUILD ROADMAP"
        },
        story: {
          title_prefix: "THE UPGRADE PATH FOR A",
          subtitle: "How to leverage agents to multiply your output by 10x."
        },
        gateway: {
          title: "JOIN THE VANGUARD",
          blue_pill_desc: "Join a community of forward-thinking adaptors.",
          red_pill_desc: "Connect your profile to receive a personalized upgrade plan."
        }
      },
      "CURIOUS": {
        hero: {
          badge: "FUTURE OF WORK SIMULATOR",
          title: "WHAT IF AI<br/>TOOK OVER?",
          subtitle: "Explore the 'what-if' scenarios of a fully autonomous workforce. See where you fit in."
        },
        hud: {
          badge: "SCENARIO EXPLORER",
          placeholder: "Pick a role to explore...",
          button: "START EXPLORATION"
        },
        story: {
          title_prefix: "A POSSIBLE FUTURE FOR A",
          subtitle: "One of many potential timelines. Explore the implications."
        },
        gateway: {
          title: "DIVE DEEPER",
          blue_pill_desc: "Get weekly insights into emerging trends.",
          red_pill_desc: "See how your unique background maps to these future scenarios."
        }
      },
      "SKIMMER": {
        hero: {
          badge: "TL;DR: AI IS HERE",
          title: "AUTOMATION<br/>IS FAST",
          subtitle: "Don't blink. Roles are changing now. Check your status instantly."
        },
        hud: {
          badge: "QUICK CHECK",
          placeholder: "Your Job Title...",
          button: "CHECK NOW"
        },
        story: {
          title_prefix: "YOUR ROLE:",
          subtitle: "Key milestones you need to know."
        },
        gateway: {
          title: "GET THE SUMMARY",
          blue_pill_desc: "Weekly bullet points. 30-second read.",
          red_pill_desc: "Instant profile scan. One-click analysis."
        }
      }
    }
  }
  // Add specific industries/roles here (e.g., "Technology", "Finance") overriding the General structure
};

export const getContentForUser = (role: string, industry: string, persona: UserPersona): AtomicContent => {
  // 1. Try Specific Industry Match
  if (STORY_MATRIX[industry]) {
     // 2. Try Specific Role Match within Industry
     if (STORY_MATRIX[industry][role] && STORY_MATRIX[industry][role][persona]) {
         return STORY_MATRIX[industry][role][persona];
     }
     // 3. Fallback to Industry Default with Persona
     if (STORY_MATRIX[industry]["General"] && STORY_MATRIX[industry]["General"][persona]) {
         return STORY_MATRIX[industry]["General"][persona];
     }
  }

  // 4. Fallback to General/General with Persona
  if (STORY_MATRIX["General"]["General"][persona]) {
      return STORY_MATRIX["General"]["General"][persona];
  }

  // 5. Ultimate Fallback
  return STORY_MATRIX["General"]["General"]["DEFAULT"];
};