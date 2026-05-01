import { useRef } from "react";
import { SystemOrchestrator } from "@/orchestration/SystemOrchestrator";
import { PersonaSnapshot } from "@/orchestration/PersonaManager";
export function useSystemOrchestrator(initialPersona: PersonaSnapshot) {
  const orchestratorRef = useRef<SystemOrchestrator | null>(null);
  if (!orchestratorRef.current) {
    orchestratorRef.current = new SystemOrchestrator(initialPersona);
  }
  return orchestratorRef.current;
}
