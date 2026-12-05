/**
 * Search tokenizer shared by the VitePress config and scripts/check-site.mjs.
 *
 * Chinese has no spaces between words, so the default MiniSearch tokenizer
 * would index whole sentences as one term. CJK runs become overlapping
 * character bigrams (a lone character stays as-is); Latin/number runs become
 * words, so `item_add` and `dry-run` remain searchable.
 *
 * VitePress serializes this function into the client bundle with
 * Function.prototype.toString, so it must stay self-contained.
 */
export const tokenize = (text) => {
  const tokens = []
  const pattern = /[㐀-䶿一-鿿豈-﫿]+|[A-Za-z0-9_À-ɏ]+/g
  for (const match of text.matchAll(pattern)) {
    const word = match[0]
    if (/^[A-Za-z0-9_À-ɏ]/.test(word)) {
      tokens.push(word)
    } else if (word.length === 1) {
      tokens.push(word)
    } else {
      for (let i = 0; i < word.length - 1; i++) tokens.push(word.slice(i, i + 2))
    }
  }
  return tokens
}

export const searchOptions = { combineWith: 'AND', fuzzy: 0.2, prefix: true }
