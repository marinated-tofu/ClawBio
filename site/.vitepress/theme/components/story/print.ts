/** A SHA-256 checksum (64 hexadecimal digits) as an SVG path on a grid of 16 by 16: a pixel for each bit that is 1. */
export function bits(sha256: string): string {
  return sha256
    .split('')
    .map((digit) => Number.parseInt(digit, 16).toString(2).padStart(4, '0'))
    .join('')
    .split('')
    .map((bit, i) => (bit === '1' ? `M${String(i % 16)} ${String(Math.floor(i / 16))}h1v1h-1z` : ''))
    .join('')
}
