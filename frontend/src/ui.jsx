import React, { useEffect, useState as S } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Expand,
  Minus,
  Plus,
  Scan,
  Copy,
  FileText,
  X,
  Search,
  NotebookPen,
  Layers,
  Info,
} from "lucide-react";
export async function api(path, data, method = data ? "POST" : "GET") {
  let form = data instanceof FormData;
  let r = await fetch("/api/" + path, {
    method,
    headers: form ? {} : { "Content-Type": "application/json" },
    body: data && (form ? data : JSON.stringify(data)),
  });
  let v = await r.json();
  if (!r.ok)
    throw Error(
      Array.isArray(v.detail) ? v.detail[0].msg : v.detail || "Request failed",
    );
  return v;
}
export function save(name, s) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([s]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
export const copy = (s) =>
  navigator.clipboard.writeText(s).then(() => window.notify("Copied"));
export const size = (n) =>
  n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.ceil(n / 1024) + " KB";
export function Highlight({ s, q }) {
  let words = q?.match(/[\p{L}\p{N}_]+/gu);
  return words
    ? s
        .split(new RegExp("(" + words.join("|") + ")", "gi"))
        .map((x, i) => (i % 2 ? <mark key={i}>{x}</mark> : x))
    : s;
}
export function Icon({ i: I, title, onClick, ...rest }) {
  return (
    <button title={title} aria-label={title} onClick={onClick} {...rest}>
      <I />
    </button>
  );
}
export function Select({ v, set, options, ...rest }) {
  return (
    <select {...rest} value={v} onChange={(e) => set(e.target.value)}>
      {options.map((x) => (
        <option key={x.id ?? x} value={x.id ?? x}>
          {x.name ?? x}
        </option>
      ))}
    </select>
  );
}
export function Viewer({ source, open, close, docs }) {
  let [d, D] = S(),
    [zoom, Z] = S(100),
    [full, F] = S(false),
    [tab, T] = S("Preview"),
    [chunks, C] = S([]),
    [q, Q] = S(""),
    [raw, Raw] = S("");
  const p = source.num;
  let base = "documents/" + source.doc;
  useEffect(() => {
    api(base).then(D);
    api(base + "/chunks").then(C);
  }, [base]);
  useEffect(() => {
    T("Preview");
    if (d && !d.pages) {
      let live = true;
      Raw("");
      api(base + "/pages/" + p).then((x) => {
        if (live) Raw(x.text);
      });
      return () => {
        live = false;
      };
    }
  }, [source, d?.id]);
  if (!d) return <aside>Loading…</aside>;
  let go = (n) => {
    if (n >= 1 && n <= d.outline.length) open({ doc: d.id, num: n });
  };
  let hits = chunks.filter((h) =>
    h.text.toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <aside className={full ? "full" : ""}>
      <header>
        <FileText />
        Document preview
        <span className="grow" />
        <Icon i={Expand} title="Expand viewer" onClick={() => F(!full)} />
        <Icon i={X} title="Close preview" onClick={close} />
      </header>
      <div className="pad">
        <div className="row">
          <FileText className="red" />
          <Select
            className="grow truncate"
            aria-label="Preview document"
            v={d.id}
            set={(v) => open({ doc: +v, num: 1 })}
            options={docs}
          />
          <a title="Download original" href={"/api/" + base + "/download"}>
            <Download />
          </a>
        </div>
        <div className="row mt-3">
          {["Preview", "Chunks", "Details", "Notes"].map((x) => (
            <button
              className={tab === x ? "active" : ""}
              key={x}
              onClick={() => T(x)}
            >
              {x}
            </button>
          ))}
        </div>
      </div>
      <section className="scroll pad">
        {tab === "Preview" ? (
          <>
            <div className="row justify-between mb-3">
              <Icon
                i={ChevronLeft}
                title="Previous page"
                disabled={p <= 1}
                onClick={() => go(p - 1)}
              />
              <input
                type="number"
                aria-label="Go to page"
                key={p}
                defaultValue={p}
                onKeyDown={(e) => e.key === "Enter" && go(+e.target.value)}
                onBlur={(e) => go(+e.target.value)}
                style={{ width: 54 }}
              />{" "}
              / {d.outline.length}
              <Icon
                i={ChevronRight}
                title="Next page"
                disabled={p >= d.outline.length}
                onClick={() => go(p + 1)}
              />
              <span className="grow" />
              <Icon
                i={Minus}
                title="Zoom out"
                onClick={() => Z(Math.max(50, zoom - 25))}
              />
              <button title="Fit width" onClick={() => Z(100)}>
                {zoom}%
              </button>
              <Icon
                i={Plus}
                title="Zoom in"
                onClick={() => Z(Math.min(300, zoom + 25))}
              />
            </div>
            <div
              style={{ overflow: "auto", maxHeight: full ? "70vh" : "53vh" }}
            >
              {d.pages ? (
                <img
                  className="paper"
                  alt={"Page " + p}
                  style={{ width: zoom + "%", maxWidth: "none" }}
                  src={"/api/" + base + "/preview?page=" + p}
                />
              ) : (
                <article
                  style={{ fontSize: zoom + "%" }}
                  className="whitespace-pre-wrap"
                >
                  {d.outline[p - 1]?.section}
                  <br />
                  <Highlight s={raw} q={q} />
                </article>
              )}
            </div>
            {source.text && (
              <article>
                <b className="violet">Source passage · {source.ref}</b>
                <p>{source.text}</p>
                <button onClick={() => copy(source.text)}>
                  <Copy /> Copy passage
                </button>
              </article>
            )}
            <div className="row mt-4">
              <Search />
              <input
                placeholder="Find in document"
                value={q}
                onChange={(e) => Q(e.target.value)}
              />
            </div>
            {q ? (
              hits.map((x) => (
                <article key={x.id} onClick={() => open(x)}>
                  {x.ref}
                  <p>
                    <Highlight q={q} s={x.text} />
                  </p>
                </article>
              ))
            ) : (
              <>
                <h4>Document outline</h4>
                {d.outline.map((x) => (
                  <button
                    key={x.num}
                    className={"wide " + (x.num === p ? "active" : "")}
                    onClick={() => go(x.num)}
                  >
                    <FileText />
                    {x.section}
                  </button>
                ))}
              </>
            )}
          </>
        ) : tab === "Details" ? (
          Object.entries(d)
            .filter(([k]) => !["outline", "path", "notes"].includes(k))
            .map(([k, v]) => (
              <p key={k}>
                {k} · {v ?? "—"}
              </p>
            ))
        ) : tab === "Notes" ? (
          <>
            <textarea
              rows="9"
              value={d.notes}
              onChange={(e) => D({ ...d, notes: e.target.value })}
            />
            <button
              className="primary"
              onClick={async () => {
                await api(base, { notes: d.notes }, "PATCH");
                window.notify("Notes saved");
              }}
            >
              Save notes
            </button>
          </>
        ) : (
          chunks.map((x) => (
            <article key={x.id}>
              <button onClick={() => open(x)}>
                #{x.position} · {x.ref} · {x.start}–{x.end}
              </button>
              <p>{x.text}</p>
            </article>
          ))
        )}
      </section>
    </aside>
  );
}
