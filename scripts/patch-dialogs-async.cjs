// One-off: make engine dialogs accept async save/finish/confirm handlers.
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 60)); s = s.split(a).join(b); };
rep(" * A save/finish function returns an error message ('' = success, dialog closes).",
    " * A save/finish function returns an error message ('' = success, dialog closes).\n * It may be async (live tenants call KAP): the button shows progress meanwhile.\n * A confirm fn may also be async and return an error message, shown in the dialog.");
rep("export type FormValues = Record<string, any>;", "export type FormValues = Record<string, any>;\n/** '' = success; otherwise the error shown in the dialog */\nexport type SaveResult = string | Promise<string>;");
rep("  finish: (v: FormValues) => string;\n}", "  finish: (v: FormValues) => SaveResult;\n}");
rep("saveL: string; save: (v: FormValues) => string; v: FormValues; err: string }", "saveL: string; save: (v: FormValues) => SaveResult; v: FormValues; err: string }");
rep("cta: string; fn: () => void; blocked?: boolean };", "cta: string; fn: () => void | Promise<void | string>; blocked?: boolean; err?: string; busy?: boolean };");
rep("  form: (title: string, fields: FormField[], saveL: string, save: (v: FormValues) => string) => void;", "  form: (title: string, fields: FormField[], saveL: string, save: (v: FormValues) => SaveResult) => void;");
rep("  confirm: (title: string, body: string, items: ConfirmState['items'], cta: string, fn: () => void) => void;", "  confirm: (title: string, body: string, items: ConfirmState['items'], cta: string, fn: () => void | Promise<void | string>) => void;");
rep("{!confirm.blocked && <Button size=\"sm\" variant=\"danger\" onClick={() => { const f = confirm.fn; setConfirm(null); f(); }}>{confirm.cta}</Button>}",
    "{!confirm.blocked && <Button size=\"sm\" variant=\"danger\" disabled={confirm.busy} onClick={() => runConfirm(confirm, setConfirm)}>{confirm.busy ? 'Working…' : confirm.cta}</Button>}");
rep("          <div className=\"text-[13.5px]\">{confirm.body}</div>", "          <div className=\"text-[13.5px]\">{confirm.body}</div>\n          {confirm.err && <div className=\"rounded-sm bg-danger-bg px-3 py-2.5 text-[13px] text-danger-fg\">{confirm.err}</div>}");
rep("function Shell(", `/** Run a confirm action; async actions keep the dialog open until done and show their error. */
function runConfirm(c: ConfirmState, set: React.Dispatch<React.SetStateAction<ConfirmState | null>>) {
  const r = c.fn();
  if (!(r instanceof Promise)) return set((s) => (s === c ? null : s));
  const busy = { ...c, busy: true, err: '' };
  set(busy);
  r.then(
    (e) => set((s) => (s === busy ? (e ? { ...busy, busy: false, err: e } : null) : s)),
    (e) => set((s) => (s === busy ? { ...busy, busy: false, err: e instanceof Error ? e.message : String(e) } : s)),
  );
}

function Shell(`);
rep(`  const save = () => {
    if (isWiz) {
      const vals = { ...state.v };
      const e = state.wiz.validate(state.step, vals, (k, val) => { vals[k] = val; });
      if (e) return set({ ...state, v: vals, err: e });
      if (!last) return set({ ...state, v: vals, step: state.step + 1, err: '' });
      const e2 = state.wiz.finish(vals);
      return e2 ? set({ ...state, v: vals, err: e2 }) : closeIfSame(state);
    }
    const e = state.save(state.v);
    return e ? set({ ...state, err: e }) : closeIfSame(state);
  };`, `  const [busy, setBusy] = React.useState(false);
  /** apply a save result: close on '', else show the error (async results resolve first) */
  const settle = (r: SaveResult, failed: FormState) => {
    if (!(r instanceof Promise)) return r ? set(failed) : closeIfSame(state);
    setBusy(true);
    r.then(
      (e) => { setBusy(false); if (e) set((s) => (s === state ? { ...failed, err: e } : s)); else closeIfSame(state); },
      (e) => { setBusy(false); set((s) => (s === state ? { ...failed, err: e instanceof Error ? e.message : String(e) } : s)); },
    );
  };
  const save = () => {
    if (busy) return;
    if (isWiz) {
      const vals = { ...state.v };
      const e = state.wiz.validate(state.step, vals, (k, val) => { vals[k] = val; });
      if (e) return set({ ...state, v: vals, err: e });
      if (!last) return set({ ...state, v: vals, step: state.step + 1, err: '' });
      const r = state.wiz.finish(vals);
      return settle(r, { ...state, v: vals, err: typeof r === 'string' ? r : '' });
    }
    const r = state.save(state.v);
    return settle(r, { ...state, err: typeof r === 'string' ? r : '' });
  };`);
rep(`          <Button size="sm" onClick={save}>
            {saveL}
          </Button>`, `          <Button size="sm" onClick={save} disabled={busy}>
            {busy ? 'Saving…' : saveL}
          </Button>`);
fs.writeFileSync(f, s);
console.log('ok');
