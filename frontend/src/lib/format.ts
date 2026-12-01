const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })
export const formatINR = (n: number) => inr.format(n)
export const titleCase = (s: string) => s.replace(/[-_]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
export const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
export const MAX_UPLOAD_MB = 8
export function validateImageFile(f: File): string | null {
  if (!ACCEPTED_TYPES.includes(f.type)) return 'Please choose a JPG, JPEG, PNG or WEBP image.'
  if (f.size > MAX_UPLOAD_MB * 1024 * 1024) return `That image is larger than ${MAX_UPLOAD_MB} MB.`
  if (f.size === 0) return 'That file is empty.'
  return null
}
