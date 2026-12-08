// One-off: update ingest connector tests for typed keys vs secret references.
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 70)); s = s.replace(a, b); };
rep("connectorValues, isSess,", "connectorValues, isSess, KEYS_REF,");
rep("include: '*.pdf, *.docx', ak_id:", "include: '*.pdf, *.docx', key_mode: KEYS_REF, ak_id:");
rep("{ ...v, keys: NEW_KEYS, backend: 'vault',", "{ ...v, keys: NEW_KEYS, key_mode: KEYS_REF, backend: 'vault',");
rep("    expect(validateConnector(3, { ...v, ak_id: 'nope' }, [], false, true)).toMatch(/Access key/);",
    "    expect(validateConnector(3, { ...v, key_mode: KEYS_REF, ak_id: 'nope' }, [], false, true)).toMatch(/Access key/);\n    expect(validateConnector(3, { ...v, ak_value: '' }, [], false, true)).toMatch(/Enter the access key/);\n    expect(validateConnector(3, { ...v, ak_value: 'AK', sk_value: 'SK' }, [], false, true)).toBe('');");
rep("  it('patches only what changed', () => {", `  it('sends typed key values by default (KAP without a secret store)', () => {
    const v = { ...connectorValues(null), name: 'qa_s3', endpoint_url: 'http://s3:9000', bucket_name: 'sandbox-sources', ak_value: 'AK', sk_value: 'SK' };
    expect(toKapConnectorCreate(v).config.auth).toEqual({ type: 'static_keys', access_key: 'AK', secret_key: 'SK' });
  });

  it('patches only what changed', () => {`);
fs.writeFileSync(f, s);
console.log('ok');
