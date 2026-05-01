/**
 * AI-Ready Taxonomy
 * Organized by sector to support magnified backpropagation calculations.
 */
export const INDUSTRIES = [
  "Healthcare & Biotech", "Finance & Fintech", "Manufacturing & Logistics",
  "Education & EdTech", "Retail & E-commerce", "Government & Defense",
  "Creative Arts & Media", "Software & Technology", "Legal & Compliance"
];

export const JOBS: Record<string, string[]> = {
  "Healthcare & Biotech": ["Radiologist", "Medical Researcher", "Lab Tech", "Surgical Assistant"],
  "Finance & Fintech": ["Quantitative Analyst", "Compliance Officer", "Accountant", "Loan Underwriter"],
  "Software & Technology": ["Full-stack Engineer", "Data Scientist", "DevOps Lead", "Security Architect"],
  "Legal & Compliance": ["Paralegal", "Contract Analyst", "Risk Manager", "Corporate Counsel"],
  "General": ["Project Manager", "Operations Lead", "Executive Assistant", "Business Analyst"]
};