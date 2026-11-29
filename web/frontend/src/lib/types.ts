export interface FarmContext {
  province: string; zone: string; district: string; date: string; crop: string;
  variety: string; irrigation: string; stage: string; plant_part: string;
  symptoms: string[]; problem: string; resistance_target: string; soil_test: boolean; units: string;
}
export interface Evidence {
  id: string; statement: string; kind: string; source: string; source_uri: string;
  locator: string; url?: string; edition?: string; checked_on?: string;
  triples: unknown[]; rule?: string;
}
export interface Candidate {
  name: string; state: string; reason: string; evidence_ids?: string[]; rule?: string;
  criteria?: { name: string; state: string; value?: string }[]; limitations?: string[];
}
export interface Decision {
  question: string; answer: string; intent: string; status: string; knowledge_state: string;
  context: FarmContext; candidates: Candidate[]; excluded: Candidate[]; unknown: Candidate[]; conflicts: Candidate[];
  evidence: Evidence[]; follow_up: string[]; gaps: string[];
  rules: { id: string; description: string; kind: string }[];
  session_id: string; turn_id: number; trace_ttl: string;
  explanation: { status: string; text: string; validation?: string; detail?: string; raw_model_output?: string };
}
export interface Turn { turn_id: number; question: string; result: Decision; created_at: string }
export interface Options { core_provinces: string[]; core_crops: string[]; today: string; zones: {name: string; provinces: string[]}[] }
export const emptyContext: FarmContext = { province:'', zone:'', district:'', date:'', crop:'', variety:'', irrigation:'unknown', stage:'', plant_part:'', symptoms:[], problem:'', resistance_target:'', soil_test:false, units:'source' };
