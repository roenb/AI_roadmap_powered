/**
 * ORGANIZATIONAL PROFILES DATA
 * ------------------------------------------------------------------
 * This file acts as the "Brain" for the Guided Tour logic.
 * * 1. ORG_PROFILES: Defines the available buttons in the Selector.
 * 2. ORG_LAYERS: Defines which layers light up (Priority) and what
 * specific data is injected into the Modal (Invariants).
 */

// 1. UI METADATA (For the Organization Selector Buttons)
export const ORG_PROFILES = {
    startup: {
      id: 'startup',
      icon: 'rocket',
      translationKey: 'org.startup', // Maps to "Startup"
      tooltipKey: 'org.startup_tooltip'
    },
    sme: {
      id: 'sme',
      icon: 'store',
      translationKey: 'org.sme', // Maps to "SME / Mid-Market"
      tooltipKey: 'org.sme_tooltip'
    },
    enterprise: {
      id: 'enterprise',
      icon: 'building',
      translationKey: 'org.enterprise', // Maps to "Enterprise"
      tooltipKey: 'org.enterprise_tooltip'
    },
    government: {
      id: 'government',
      icon: 'landmark',
      translationKey: 'org.government', // Maps to "Government"
      tooltipKey: 'org.government_tooltip'
    },
    kritis: {
      id: 'kritis',
      icon: 'bolt',
      translationKey: 'org.kritis', // Maps to "Critical Infrastructure"
      tooltipKey: 'org.kritis_tooltip'
    },
    nato: {
      id: 'nato',
      icon: 'globe',
      translationKey: 'org.nato', // Maps to "NATO / Intl Bodies"
      tooltipKey: 'org.nato_tooltip'
    }
  };
  
  // 2. LOGIC DATA (For the Grid Highlighting & Modal Content)
  export const ORG_LAYERS: Record<string, { priority: number[]; invariants: Record<number, string[]> }> = {
    
    // --- STARTUP ---
    // Focus: Speed, Cashflow, Iteration
    startup: {
      priority: [1, 2, 5, 8, 12], // Highlighted Layers
      invariants: {
        1: ["inv.startup.1.a", "inv.startup.1.b"],
        2: ["inv.startup.2.a", "inv.startup.2.b"],
        5: ["inv.startup.5.a", "inv.startup.5.b"],
        8: ["inv.startup.8.a", "inv.startup.8.b"]
      }
    },
  
    // --- SME (Small/Medium Enterprise) ---
    // Focus: Stability, Retention, Local Compliance
    sme: {
      priority: [1, 2, 3, 7, 9, 11],
      invariants: {
        1: ["inv.sme.1.a", "inv.sme.1.b"],
        3: ["inv.sme.3.a", "inv.sme.3.b"],
        7: ["inv.sme.7.a", "inv.sme.7.b"]
      }
    },
  
    // --- ENTERPRISE ---
    // Focus: Shareholder Value, Brand, Data Sovereignty
    enterprise: {
      priority: [1, 3, 4, 6, 9, 10, 11, 14],
      invariants: {
        1: ["inv.enterprise.1.a", "inv.enterprise.1.b"],
        4: ["inv.enterprise.4.a", "inv.enterprise.4.b"],
        6: ["inv.enterprise.6.a", "inv.enterprise.6.b"],
        14: ["inv.enterprise.14.a", "inv.enterprise.14.b"]
      }
    },
  
    // --- GOVERNMENT ---
    // Focus: Public Trust, Budget, Procurement
    government: {
      priority: [1, 4, 7, 10, 11, 13, 14],
      invariants: {
        1: ["inv.government.1.a", "inv.government.1.b"],
        4: ["inv.government.4.a", "inv.government.4.b"],
        7: ["inv.government.7.a", "inv.government.7.b"],
        13: ["inv.government.13.a", "inv.government.13.b"]
      }
    },
  
    // --- KRITIS (Critical Infrastructure) ---
    // Focus: Uptime, Physical Security, Disaster Recovery
    kritis: {
      priority: [1, 2, 4, 6, 12, 13, 14], 
      invariants: {
        1: ["inv.kritis.1.a", "inv.kritis.1.b"],
        2: ["inv.kritis.2.a", "inv.kritis.2.b"],
        6: ["inv.kritis.6.a", "inv.kritis.6.b"],
        12: ["inv.kritis.12.a", "inv.kritis.12.b"]
      }
    },
  
    // --- NATO / INTERNATIONAL BODIES ---
    // Focus: Interoperability, Defense, State-Level Security
    nato: {
      priority: [1, 4, 5, 9, 10, 13, 14], 
      invariants: {
        1: ["inv.nato.1.a", "inv.nato.1.b"],
        4: ["inv.nato.4.a", "inv.nato.4.b"],
        9: ["inv.nato.9.a", "inv.nato.9.b"],
        14: ["inv.nato.14.a", "inv.nato.14.b"]
      }
    }
  };