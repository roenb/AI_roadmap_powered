export const TAXONOMY_DATA: Record<string, { industries: string[], roles: string[] }> = {
  en: {
    industries: [
      "Software Development", "Finance & Banking", "Healthcare", "Manufacturing", "Retail",
      "Government", "Education", "Media & Entertainment", "Legal Services", "Logistics"
    ],
    roles: [
      "Software Engineer", "Product Manager", "Data Scientist", "Sales Representative",
      "Project Manager", "Marketing Specialist", "HR Manager", "Accountant",
      "Business Analyst", "Operations Manager", "Executive / CEO", "Student"
    ]
  },
  // ... (Other languages retained implicitly or by fallback)
};

export const getTaxonomy = (lang: string) => {
  if (!lang) return TAXONOMY_DATA['en'];
  const code = lang.split('-')[0].toLowerCase();
  // [FIX] Stronger fallback logic
  return TAXONOMY_DATA[code] || TAXONOMY_DATA['en'];
};