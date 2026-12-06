export interface ProjectCard {
  id: string; name: string; highway: string; package: string; revision: number; role: string; demo: boolean; created_at: string; banner?: string
}
export interface Source {
  page_batches?: { first: number; last: number; blocks: number }[];
  id: string; name: string; role: string; sha256: string; bytes: number; mime: string; at: string; status: string;
  coverage?: { pages?: number; inspected?: number; table_rows?: number; unresolved_regions?: number; unresolved: number }; adapter: string; diagnostics: string[]; parent: string | null; evidence_count: number; supersedes?: string
}
export interface Fact {
  id: string; key: string; raw: string | null; value: string | null; unit: string | null; asset: string | null;
  role: string; source: string; source_name: string; locator: string; status: string; usable: boolean; formula?: string
}
export interface Asset { id: string; label: string; type: string; system: string; chainage: number | null; point: [number, number] | null }
export interface Check {
  id: string; key: string; title: string; rule: string; rule_version: number; asset: string | null; revision: number;
  category: string; outcome: string; severity: string; trace: string; inputs: Fact[]; changed: boolean; clause: string | null
}
export interface Observation {
  id: string; check: Check; state: string; current: boolean; severity_override: string | null; version: number; at: string;
  result_key?: string; revalidation?: string; history: { action: string; reason: string; actor: string; at: string }[]
}
export interface Revision { id: number; at: string; changed_sources: string[]; snapshot: string[]; changed_checks: number; checks?: Check[] }
export interface Rule { id: string; title: string; operator: string; field: string; state: string; version: number; tolerance: string; basis: string; severity: string }
export interface Clause { id: string; title: string; edition: string; locator: string; text: string }
export interface Task {
  id: string; title: string; crossing?: string | null; observation?: string | null; asset: string | null; assignee: string; target: [number, number] | null;
  radius: number; accuracy: number; notes: string; state: string; at: string
}
export interface Photo { id: string; task: string; mime: string; location: string; distance: number | null; accuracy: number | null; state: string; notes: string; received: string; review_reason?: string }
export interface Event { id: string; at: string; actor: string; action: string; detail: Record<string, unknown>; revision: number }
export interface Geometry { type: string; coordinates: unknown }
export interface GeoFeature { type: 'Feature'; geometry: Geometry | null; properties: Record<string, unknown> | null }
export interface Project extends ProjectCard {
  viewer?: string; tasks: Task[]; photos: Photo[]; manifest?: string[]; assets?: Asset[]; checks?: Check[]; sources?: Source[]; active?: string[];
  observations?: Observation[]; revisions?: Revision[]; geojson?: {type: 'FeatureCollection'; features: GeoFeature[]};
  audit_summary?: { checks: number; completed: number; current: number; awaiting: number; affected_assets: string[] }
  boq_coverage?: { received: number; evaluated: number; passed: number; failed: number; insufficient: number; active: boolean }
  crossing_reviews?: number; rules?: Rule[]; fact_count?: number; members?: Record<string, string>
}
