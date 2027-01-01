export type FormulaVariable = {
  key: string;
  symbol: string;
  name: string;
  unit: string;
  dimension?: string;
};

export type Formula = {
  id: string;
  name: string;
  domain: string;
  equation: string;
  description: string;
  variables: FormulaVariable[];
  assumptions: string[];
  source: string;
  notes?: string;
};

export type AssistantResult = {
  status: "solved" | "needs-inputs" | "no-match" | "error";
  answer: string;
  formula: Formula | null;
  target?: { key: string; symbol: string; name: string; unit: string };
  result: { value: number; unit: string; display: string } | null;
  steps: string[];
  inputs: {
    key: string;
    symbol: string;
    name: string;
    given: number;
    given_unit: string;
    canonical: number;
    canonical_unit: string;
  }[];
  missing: { symbol: string; name: string; unit: string }[];
  assumptions: string[];
  source: string | null;
  confidence: number;
  unit_errors?: string[];
  candidates?: { id: string; name: string; score: number }[];
  suggestions?: { id: string; name: string; domain: string; equation: string }[];
};

export type DocumentRecord = {
  id: string;
  filename: string;
  project_id: string;
  pages: number;
  created_at: string;
  analysis: {
    pages?: number;
    words?: number;
    headings?: string[];
    heading_count?: number;
    standards?: string[];
    quantities?: string[];
    quantity_count?: number;
    equations?: string[];
    flags?: Record<string, number>;
    keywords?: string[];
    reading_minutes?: number;
    method?: string;
  };
};

export type KBHit = {
  document_id: string;
  title: string;
  page: number;
  chunk_id: string;
  score: number;
  matched_terms: string[];
  snippet: string;
};

export type KBResult = {
  query: string;
  method: string;
  corpus_size: number;
  confidence: number;
  confidence_note: string;
  hits: KBHit[];
};

export type Project = {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  documents?: number;
  notes?: number;
  calculations?: number;
};

export type ProjectMemory = {
  project: Project;
  notes: { id: string; title: string; body: string; tags: string; created_at: string }[];
  calculations: {
    id: string;
    formula_id: string;
    target: string;
    inputs: string;
    result: number;
    unit: string;
    created_at: string;
  }[];
  documents: { id: string; filename: string; pages: number; created_at: string }[];
  summary: { notes: number; calculations: number; documents: number };
};

export type Stats = {
  projects: number;
  documents: number;
  chunks: number;
  calculations: number;
  notes: number;
  words_indexed: number;
  formulas: number;
  domains: string[];
};
