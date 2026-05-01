export interface IndustryScenario {
  id: string;
  role_match: string[];
  events: {
    year_2025: { title: string; desc: string; metric: string };
    year_2027: { title: string; desc: string; risk_msg: string };
  };
  pivot_roles: string[];
  skills: {
    legacy: string[]; // Skills that increase risk
    future: string[]; // Skills that decrease risk
  };
}

export const INDUSTRY_MATRIX: IndustryScenario[] = [
  {
    id: 'tech_dev',
    role_match: ['engineer', 'developer', 'programmer', 'architect', 'software', 'data scientist'],
    events: {
      year_2025: {
        title: "The Syntax Collapse",
        desc: "AI writes 60% of boilerplate. Your value shifts entirely to System Design and Code Review.",
        metric: "Github Copilot adoption: 85%"
      },
      year_2027: {
        title: "Orchestration Era",
        desc: "You no longer write functions. You prompt agents to build modules. One engineer does the work of an old 10-person scrum team.",
        risk_msg: "Junior Dev roles face 90% displacement."
      }
    },
    pivot_roles: ['Synthetic Data Architect', 'System Prompter', 'Legacy Code Archaeologist'],
    skills: {
        legacy: ['Manual Testing', 'CSS', 'Boilerplate Coding', 'Documentation', 'Scripting'],
        future: ['System Architecture', 'LLM Fine-Tuning', 'Agent Orchestration', 'Security Auditing']
    }
  },
  {
    id: 'finance_analyst',
    role_match: ['analyst', 'accountant', 'finance', 'audit', 'controller', 'cfo', 'banking'],
    events: {
      year_2025: {
        title: "Algorithmic Auditing",
        desc: "Excel is dead. AI agents run continuous, real-time audits on all transactions. End-of-month closing happens instantly.",
        metric: "Manual entry reduced by 95%"
      },
      year_2027: {
        title: "Capital Autonomy",
        desc: "AI models predict cash flow and execute hedges automatically. Your role is now 'Risk Parameter Governance'.",
        risk_msg: "Traditional bookkeeping is obsolete."
      }
    },
    pivot_roles: ['Risk Model Validator', 'Capital Allocation Strategist', 'Compliance Engineer'],
    skills: {
        legacy: ['Excel', 'Data Entry', 'Bookkeeping', 'Reconciliation', 'Reporting'],
        future: ['Python', 'SQL', 'Algorithmic Trading', 'Risk Modeling', 'Strategic Forecasting']
    }
  },
  {
    id: 'sales_marketing',
    role_match: ['sales', 'marketing', 'growth', 'account', 'creative', 'writer', 'design'],
    events: {
      year_2025: {
        title: "Campaign Generation",
        desc: "You don't write copy. You tune the model that writes 1,000 variations of copy. Sales outreach is fully autonomous.",
        metric: "Content output +500%"
      },
      year_2027: {
        title: "The Trust Broker",
        desc: "With the web flooded with AI content, human connection becomes the premium product. You sell 'Authenticity'.",
        risk_msg: "Mid-level copywriters displaced."
      }
    },
    pivot_roles: ['Brand Authenticity Auditor', 'Human Connection Lead', 'Prompt Creative'],
    skills: {
        legacy: ['Copywriting', 'Cold Calling', 'Scheduling', 'Content Writing', 'SEO'],
        future: ['Community Building', 'Event Strategy', 'Trust Engineering', 'Partnership Mgmt']
    }
  },
  // FALLBACK
  {
    id: 'generic_white_collar',
    role_match: ['manager', 'director', 'lead', 'vp', 'executive', 'ceo', 'founder'],
    events: {
      year_2025: {
        title: "The Meeting Singularity",
        desc: "AI attends your meetings, takes notes, and assigns tasks. You only join for the 'Decision Moment'.",
        metric: "Meeting volume drops 30%"
      },
      year_2027: {
        title: "Strategic Compression",
        desc: "Middle management layers collapse. You now direct swarms of AI agents instead of human teams.",
        risk_msg: "Coordination roles face 50% reduction."
      }
    },
    pivot_roles: ['Sovereign Validator', 'Context Engineer', 'Culture Architect'],
    skills: {
        legacy: ['Scheduling', 'Reporting', 'Note Taking', 'Task Assignment'],
        future: ['Strategic Vision', 'Ethical Governance', 'Human Psychology', 'Crisis Management']
    }
  }
];

export const getScenario = (role: string) => {
  const normalized = role.toLowerCase();
  return INDUSTRY_MATRIX.find(s => s.role_match.some(kw => normalized.includes(kw))) || INDUSTRY_MATRIX[INDUSTRY_MATRIX.length - 1];
};