import { JourneyStage } from '../components/context/JourneyContext';

export interface SystemAlert {
  id: string;
  trigger_stage: JourneyStage;
  delay_ms: number;
  type: 'browser_notification' | 'neural_ping' | 'toast';
  title: string;
  content: string;
  action_label?: string;
}

export const ALERT_MATRIX: SystemAlert[] = [
  {
    id: 'founder_patent_secret',
    // FIX: Changed 'ANONYMOUS' to 'LANDING' to match JourneyStage type
    trigger_stage: 'LANDING',
    delay_ms: 8000,
    type: 'browser_notification',
    title: "A Message from the Architect",
    content: "The neural foundation is ready. Your trajectory awaits initialization.",
    action_label: "Initialize Link"
  },
  {
    id: 'velocity_warning',
    trigger_stage: 'STORY',
    delay_ms: 15000,
    type: 'neural_ping',
    title: "Velocity Shift Detected",
    content: "Agentic integration is accelerating faster than baseline projections."
  }
];