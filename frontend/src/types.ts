export interface Product {
  id: string; title: string; brand?: string | null; store?: string | null
  category: string; group: string; price: number; original_price?: number | null; currency: string
  image_url: string; product_url: string; colours: string[]
  pattern?: string | null; fabric?: string | null; style?: string | null; silhouette?: string | null
  occasion: string[]; gender?: string | null; tags: string[]; discount_percent?: number | null
  has_embedding: boolean; score?: number | null; score_method?: string | null; matched?: string[]
}
export interface Page<T> { total: number; page: number; page_size: number; has_more: boolean; items: T[]; score_note?: string }
export interface Facets {
  total: number
  categories: { slug: string; label: string; group: string; count: number }[]
  all_categories: { slug: string; label: string; group: string }[]
  all_occasions: string[]
  colours: { name: string; count: number }[]
  price_range: { min: number; max: number } | null
}
export interface Health {
  status: string
  catalogue: { products: number; skipped_records: number; skipped_sample: { id: string | null; reason: string }[] }
  capabilities: { colour_analysis: boolean; garment_recognition: boolean; clip: { enabled: boolean; loaded: boolean; model: string | null; error: string | null } }
}
export interface Colour { name: string; hex: string; share: number }
export interface Attr { label: string; confidence: number }
export interface DetectedItem {
  id: string; category: string | null; category_label: string | null; group: string | null
  confidence: number | null; confidence_basis: string | null; region: string
  colours: Colour[]; attributes: Record<string, Attr>
}
export interface Analysis {
  mode: 'clip' | 'colour_only'; image: { width: number; height: number }; colours: Colour[]
  background_removed: boolean; pattern_heuristic: { label: string; method: string }
  items: DetectedItem[]; notes: string[]
}
export interface ImageSearchResponse { analysis: Analysis; results: Record<string, Page<Product>>; catalogue_size: number }
export interface Filters { category?: string; min_price?: number; max_price?: number; sort: string; q?: string }
export interface ChatGroup { label: string; items: Product[] }
export interface AssistantReply { reply: string; state: 'ok' | 'no_results' | 'catalogue_empty'; groups: ChatGroup[]; filters: Record<string, unknown> }
export interface LookGroup { group: string; label: string; items: Product[] }
