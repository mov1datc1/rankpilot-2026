import { sanitizeClientName } from '../audit/extraction-auditor';

/** v1.0.115: a bare company form ("C.A.", "S.A. de C.V.", "LLC") is never a
 * client identity. A confidential "Editores Ejemplo, C.A." registered "C.A." as
 * an alias, and the renderer then replaced the "C.A." of every publishable
 * client with "a confidential entity". */
const LEGAL_FORMS = new Set(['na','sa','ca','cv','sacv','cacv','sab','sabcv','sapi','sapicv','sas','sac','srl','srlcv','rl','rlcv','sl','slu','spa','sc','scs','eirl','ltda','cia','llc','llp','lp','inc','ltd','corp','co','gmbh','ag','plc','nv','bv','pty','pte']);
export function isLegalForm(value: string): boolean {
  const key = String(value || '').toLowerCase().replace(/\bde\b/g, '').replace(/[^a-z]/g, '');
  return key.length > 0 && LEGAL_FORMS.has(key);
}

/** v1.0.121 (real run 13a858bf): the client cell often carries a description
 * after the name ("… (IEG)- a school of management, business, and
 * graduate studies."). A dash with a space on at least one side ends the name;
 * a dash inside a word ("Pagos Spidi-Sur") does not. Same rule as clean_name() in
 * ai-engine/core/client_identity.py. */
export function nameOnly(value: string): string {
  const s = String(value || '').trim();
  const dash = s.search(/\s[-–—]\s*|[-–—]\s/);
  return (dash > 1 ? s.slice(0, dash) : s).trim().replace(/,$/, '').trim();
}

/** Conservative name variants derived from supplied identities, never an external client dictionary. */
export function clientAliases(names: string[]): string[] {
  const aliases = new Set<string>();
  const generic = /^(grupo|group|private|confidential|client|cliente|empresa|company|corporation|new|nueva|the|manufacturing|manufactura|services|servicios|industries|industria|logistics|logística|instituto|institute|sociedad|asociación|asociacion|fundación|fundacion|banco|bank|fondo|asociados|associates|transportes|semillas|familia|villas|jalisco|guadalajara|zapopan|tlajomulco|durango|m[eé]xico)$/i;
  for (const value of names) {
    const raw = String(value || '').trim();
    // Client fields can contain an entire company profile. Descriptive prose
    // and locations are not additional identities or aliases of that client.
    if (/^(?:it is (?:a|an)|a (?:global|leading|major) (?:company|leader))\b/i.test(raw)) continue;
    const name = nameOnly(sanitizeClientName(raw).cleanClient.replace(/\s*\(https?:\/\/[^)]*\)\s*/gi, ' ').trim());
    if (name.length < 2) continue;
    aliases.add(name);
    for (const match of name.matchAll(/\(([\p{L}\p{N}][\p{L}\p{N}. -]{1,60})\)/gu)) {
      const alias = match[1].trim();
      if (!/^(?:wealthy family|private owner|located|company|empresa|familia)\b/i.test(alias) && !isLegalForm(alias)) aliases.add(alias);
    }
    for (const entity of name.split(/\s+and\s+|\s+&\s+|,\s+(?!S\.?A\.?\b|S\.?\b)/i)) {
      const trimmedEntity = entity.trim();
      if (isLegalForm(trimmedEntity)) continue;
      // A client identity is a proper name: a lower-case word ("business") never is.
      if (!/^[\p{L}\p{N}]/u.test(trimmedEntity) || /^\p{Ll}/u.test(trimmedEntity)) continue;
      if (trimmedEntity.length >= 2 && !generic.test(trimmedEntity)) aliases.add(trimmedEntity);
      const first = trimmedEntity.match(/^[\p{L}\p{N}]+/u)?.[0];
      const tail = first ? trimmedEntity.slice(first.length).replace(/^[\s,.;:-]+/, '').trim() : '';
      const companyQualifier = /^(?:de\b|m[eé]xico\b|industrial\b|manufacturing\b|international\b|services\b|s\.?a\b|s\.?p\.?a\b)/i.test(tail);
      const acronym = Boolean(first && first.length >= 3 && /[A-Z].*[A-Z]/.test(first));
      if (first && !generic.test(first) && (acronym || (first.length >= 5 && companyQualifier))) aliases.add(first);
      const prefixedBrand = trimmedEntity.match(/^(?:empresa|grupo|corporativo|compañ[ií]a)\s+([\p{L}\p{N}]{4,})$/iu)?.[1];
      if (prefixedBrand && !generic.test(prefixedBrand)) aliases.add(prefixedBrand);
    }
  }
  return [...aliases].sort((a, b) => b.length - a.length);
}

/** v1.0.131: the same entity test as tokens()/same_entity() in ai-engine/core/client_identity.py.
 * A dotted company form ("C.A.", "S.A. de C.V.") arrives as single letters; "Clínica Ejemplo de
 * Norte" and the publishable "Clínica Ejemplo De Norte C.A." are one client (real runs, 24 Nov). */
const LEGAL_WORDS = new Set(['sa','de','cv','sab','sapi','s','rl','inc','llc','ltd','corp','gmbh','ag','plc','co','sc','spa','srl','bv','nv']);
export function entityTokens(value: string): string[] {
  let words: string[] = String(value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().match(/[a-z0-9]+/g) || [];
  while (words.length > 1) {
    let cut = 0;
    for (let k = Math.min(6, words.length - 1); k > 0; k--) {
      const tail = words.slice(-k).filter(w => w !== 'de');
      if (tail.length && (LEGAL_FORMS.has(tail.join('')) || (k === 1 && LEGAL_WORDS.has(words[words.length - 1])))) { cut = k; break; }
    }
    if (!cut) break;
    words = words.slice(0, -cut);
  }
  return words;
}
const oneEdit = (a: string, b: string): boolean => {
  if (a === b) return true;
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0; while (i < Math.min(a.length, b.length) && a[i] === b[i]) i++;
  const ra = a.slice(i + 1), rb = b.slice(i + 1);
  return ra === rb || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
};
export function sameEntity(name: string, registered: string): boolean {
  const mine = entityTokens(name);
  if (!mine.length || mine.join('').length < 2) return false;
  const variants = clientAliases([registered]);
  return (variants.length ? variants : [registered]).some(alias => {
    const theirs = entityTokens(alias);
    return theirs.length === mine.length && mine.every((x, i) => x === theirs[i] || (x.length >= 6 && theirs[i].length >= 6 && oneEdit(x, theirs[i])));
  });
}
