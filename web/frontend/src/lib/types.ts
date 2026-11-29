export interface FarmContext {
  planning_month?: string;
  province: string; zone: string; district: string; date: string; crop: string;
  variety: string; irrigation: string; stage: string; plant_part: string;
  case_id?: string; field_name?: string; language?: 'en'|'ur-Latn'|'ur'; onset?: string; crop_age?: string;
  spread?: string; severity?: string; absent_symptoms?: string[]; uncertain_symptoms?: string[];
  symptoms: string[]; problem: string; resistance_target: string; soil_test: boolean; units: string;
}
export interface Evidence {
  id: string; statement: string; kind: string; source: string; source_uri: string;
  locator: string; url?: string; edition?: string; checked_on?: string;
  triples: unknown[]; rule?: string;
}
export interface Candidate {
  display_reason?: string; match_score?: number; supporting?: string[]; contradicting?: string[]; missing?: string[];
  name: string; state: string; reason: string; evidence_ids?: string[]; rule?: string;
  criteria?: { name: string; state: string; value?: string }[]; limitations?: string[];
}
export interface Decision {
  conversation?: {status:string;text:string;model:string;mode:string;notice?:string;detail?:string};
  language?: string; localized_summary?: string;
  follow_up_action?: {kind:string;target:string;question:string;options:string[]}|null;
  next_steps?: {for_problem:string;text:string;evidence_ids:string[];scope:string;conditional:boolean}[];
  referral?: {level:string;reason:string}; image_assessment?: ImageAssessment; sparql_queries?: string[];
  diagnostic_case?: {id:string;field:string;crop:string;onset:string;spread:string;severity:string;observations:{symptom:string;state:string;origin:string}[]};
  question: string; answer: string; intent: string; status: string; knowledge_state: string;
  context: FarmContext; candidates: Candidate[]; excluded: Candidate[]; unknown: Candidate[]; conflicts: Candidate[];
  evidence: Evidence[]; follow_up: string[]; gaps: string[];
  rules: { id: string; description: string; kind: string }[];
  session_id: string; turn_id: number; trace_ttl: string;
  explanation: { status: string; text: string; validation?: string; detail?: string; raw_model_output?: string };
}
export interface Turn { turn_id: number; question: string; result: Decision; created_at: string }
export interface ImageAssessment {status:string;crop:string;selected_crop?:string;problem?:string|null;label:string;score:number;message:string;revision:string;top_predictions?:{label:string;score:number}[]}
export interface Options { health_crops?:string[]; image_assistance?:{ready:boolean;message:string}; core_provinces: string[]; core_crops: string[]; today: string; zones: {name: string; provinces: string[]}[] }
export const emptyContext: FarmContext = { field_name:'',language:'en',onset:'',crop_age:'',spread:'unknown',severity:'unknown',absent_symptoms:[],uncertain_symptoms:[],province:'', zone:'', district:'', date:'', crop:'', variety:'', irrigation:'unknown', stage:'', plant_part:'', symptoms:[], problem:'', resistance_target:'', soil_test:false, units:'source' };
