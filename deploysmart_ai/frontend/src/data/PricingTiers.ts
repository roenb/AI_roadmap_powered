export const PRICING_TIERS = [
  {
    id: 'observer',
    title: 'THE OBSERVER',
    price: '$0',
    period: 'Forever',
    description: 'Watch the timeline unfold. Passive access to global industry data.',
    features: [
      { name: 'Global Industry Alerts', included: true },
      { name: 'Generic Timeline Access', included: true },
      { name: 'Personalized Risk Score', included: false },
      { name: 'Daily "Entropy" Brief', included: false },
      { name: 'Sovereign Browser Extension', included: false }
    ],
    cta: 'Current Status',
    variant: 'gray'
  },
  {
    id: 'participant',
    title: 'THE PARTICIPANT',
    price: 'Data Exchange',
    period: 'One-Time',
    description: 'Trade your LinkedIn data for a forensic career autopsy.',
    features: [
      { name: 'Global Industry Alerts', included: true },
      { name: 'Generic Timeline Access', included: true },
      { name: 'Personalized Risk Score', included: true },
      { name: 'Daily "Entropy" Brief', included: false },
      { name: 'Sovereign Browser Extension', included: false }
    ],
    cta: 'Upload Data',
    variant: 'cyan'
  },
  {
    id: 'sovereign',
    title: 'THE SOVEREIGN',
    price: '$4.99',
    period: 'Per Month',
    description: 'Active career defense. We run daily AI simulations on your specific role.',
    features: [
      { name: 'Global Industry Alerts', included: true },
      { name: 'Live Physics Dashboard', included: true },
      { name: 'Real-Time "Gravity" Updates', included: true, tooltip: "We scan 10,000+ news sources daily to see if YOUR specific skills are being automated." },
      { name: 'Daily "Entropy" Brief', included: true, tooltip: "A non-annoying morning email summarizing only the AI news that threatens OR helps your specific job." },
      { name: 'Sovereign Browser Extension', included: true, tooltip: "A toolbar that analyzes job posts and articles in real-time as you browse." },
      { name: 'Corporate Influence Scripts', included: true, tooltip: "AI-generated talking points to help you guide your company's AI strategy." }
    ],
    cta: 'Activate Sovereignty',
    variant: 'purple',
    highlight: true
  }
];