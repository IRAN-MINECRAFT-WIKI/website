#!/usr/bin/env node
/**
 * Fast mod URL validation — checks HTTP status + ZIP magic bytes (PK\x03\x04)
 * without downloading the full file. Reports which mods are broken.
 *
 * Usage: node scripts/validate-mods.mjs
 */
import fs from 'node:fs';
import https from 'node:https';
import http from 'node:http';

const mods = JSON.parse(fs.readFileSync('src/data/mods.json', 'utf8')).mods;

function checkUrl(url) {
  return new Promise((resolve) => {
    const lib = url.startsWith('https') ? https : http;
    const req = lib.get(url, { headers: { 'User-Agent': 'Mozilla/5.0', Range: 'bytes=0-2048' } }, (res) => {
      // follow redirect
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
        const newUrl = res.headers.location.startsWith('http') ? res.headers.location : new URL(res.headers.location, url).href;
        checkUrl(newUrl).then(resolve);
        return;
      }
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => {
        const buf = Buffer.concat(chunks);
        const isZip = buf.length > 4 && buf[0] === 0x50 && buf[1] === 0x4b; // PK
        resolve({ status: res.statusCode, isZip, size: buf.length, contentType: res.headers['content-type'] || '' });
      });
    });
    req.on('error', (e) => resolve({ status: 0, error: e.message.substring(0, 50) }));
    req.setTimeout(15000, () => { req.destroy(); resolve({ status: 0, error: 'timeout' }); });
  });
}

console.log(`Validating ${mods.length} mods...\n`);
const results = [];

for (const m of mods) {
  const url = m.downloadUrl;
  const ext = url.split('.').pop().split('?')[0];
  let host = '?';
  try { host = new URL(url).hostname; } catch {}

  const r = await checkUrl(url);
  let status, note = '';
  if (r.status === 0) { status = 'BROKEN'; note = r.error || 'connection failed'; }
  else if (r.status >= 400) { status = 'BROKEN'; note = `HTTP ${r.status}`; }
  else if (!r.isZip && r.contentType.includes('text/html')) { status = 'BROKEN'; note = 'returns HTML (not a file)'; }
  else if (!r.isZip) { status = 'CHECK'; note = `status ${r.status}, not ZIP (${r.contentType.substring(0,30)})`; }
  else { status = 'OK'; note = `.${ext}, ZIP valid`; }

  console.log(`[${status.padEnd(6)}] ${m.id.padEnd(35)} ${note}`);
  results.push({ id: m.id, status, note, host, ext, url });
}

const ok = results.filter(r => r.status === 'OK');
const broken = results.filter(r => r.status === 'BROKEN');
console.log(`\n═══ SUMMARY: ${ok.length} OK, ${broken.length} BROKEN ═══`);
if (broken.length) {
  console.log('\nBROKEN mods (need new URLs):');
  for (const r of broken) console.log(`  ${r.id} [${r.host}]: ${r.note}`);
}
fs.writeFileSync('/tmp/mod-validation.json', JSON.stringify(results, null, 2));
console.log('\nFull report: /tmp/mod-validation.json');
