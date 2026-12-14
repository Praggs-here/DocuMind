import React, { useState as S, useEffect as E } from "react";
import { api, save, size, copy, Select, Highlight } from "./ui";
import {
  BarChart,
  Bar,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";
import { Play, Download, Copy, Save, Search, Plus } from "lucide-react";
const colors = ["#9768fb", "#22c6cd", "#f7ac60"];
function Chart({ data, keys, x = "day", line = false }) {
  let Plot = line ? LineChart : BarChart,
    Series = line ? Line : Bar;
  return (
    <article>
      <ResponsiveContainer width="100%" height={220}>
        <Plot data={data}>
          <XAxis dataKey={x} tick={{ fontSize: 11 }} />
          <YAxis width={45} tick={{ fontSize: 11 }} />
          <Tooltip contentStyle={{ background: "var(--card)" }} />
          <Legend />
          {keys.map((k, i) => (
            <Series
              key={k}
              dataKey={k}
              stroke={colors[i]}
              fill={colors[i]}
              radius={[5, 5, 0, 0]}
              isAnimationActive={false}
            />
          ))}
        </Plot>
      </ResponsiveContainer>
    </article>
  );
}
function Stats({ data }) {
  return (
    <div className="metrics">
      {Object.entries(data).map(([x, v]) => (
        <article key={x}>
          <small>{x}</small>
          <strong>{v ?? "—"}</strong>
        </article>
      ))}
    </div>
  );
}
function Evaluation({ data }) {
  let [results, R] = S([]),
    [busy, B] = S(false);
  E(() => {
    api("evaluation/results").then(R);
  }, []);
  return (
    <>
      <Stats
        data={{
          Documents: data.documents,
          Chunks: data.chunks,
          Queries: data.queries,
          "Retrieval ms": data.latency,
          "Answer ms": data.processing,
          "Avg passages": data.passages,
          "Insufficient evidence": data.insufficient,
        }}
      />
      <h2>Retrieval benchmark</h2>
      <p>
        20 page-level questions and 4 out-of-scope questions on fictional PDFs.
        Targets are a hit rate above 90% and answers under 5 seconds.
      </p>
      <button
        className="primary"
        disabled={busy}
        onClick={async () => {
          B(true);
          try {
            R(await api("evaluation/run", {}));
          } finally {
            B(false);
          }
        }}
      >
        <Play />
        {busy ? "Evaluating…" : "Run evaluation"}
      </button>
      {results.length > 0 && (
        <>
          <h4>Ranking metrics at K = {results[0].k}</h4>
          <Chart
            data={results}
            keys={["precision", "recall", "mrr"]}
            x="method"
          />
          <h4>Mean time in milliseconds · prebuilt index</h4>
          <Chart data={results} keys={["latency", "answer_ms"]} x="method" />
          {results.map((r) => (
            <article key={r.method}>
              <h2>{r.method}</h2>
              <p>
                {r.success} successful · {r.failed} failed, including rejections
                · {r.extracted}/20 in-scope questions returned extracts
                (correctness ungraded)
              </p>
              <Stats
                data={{
                  Precision: r.precision.toFixed(3),
                  Recall: r.recall.toFixed(3),
                  "Hit rate": r.hit.toFixed(3),
                  MRR: r.mrr.toFixed(3),
                  Rejection: r.rejection.toFixed(3),
                  "Query ms": r.latency,
                  "Answer ms": r.answer_ms,
                }}
              />
              <details>
                <summary>Question details</summary>
                {r.details.map((x) => (
                  <details key={x.question}>
                    <summary>
                      {x.ok ? "Pass" : "Fail"} · {x.question}
                    </summary>
                    <p>
                      Expected{" "}
                      {x.name ? x.name + " p." + x.page : "no evidence"} · Rank{" "}
                      {x.rank || "—"}
                    </p>
                    <p>{x.answer}</p>
                    {x.retrieved.join(" / ")}
                  </details>
                ))}
              </details>
            </article>
          ))}
        </>
      )}
    </>
  );
}
function Dashboard({ page, go, docs, chats, history, uploadBtn, fresh }) {
  let [d, D] = S(),
    [samples, P] = S([]),
    [online, O] = S(true),
    monitor = page === "System monitor";
  E(() => {
    async function poll() {
      try {
        let r = await api("dashboard");
        D(r);
        O(true);
        P((s) => [
          ...s.slice(-29),
          { time: new Date().toLocaleTimeString(), CPU: r.cpu, RAM: r.ram },
        ]);
      } catch {
        O(false);
      }
    }
    poll();
    if (monitor) {
      let t = setInterval(poll, 2500);
      return () => clearInterval(t);
    }
  }, []);
  if (!d) return online ? "Loading…" : "Backend unavailable";
  if (page === "Evaluation") return <Evaluation data={d} />;
  return (
    <>
      {!monitor && (
        <div className="row wrap">
          {uploadBtn}
          <button onClick={fresh}>New chat</button>
          {["Search", "Compare", "Summarize"].map((x) => (
            <button className="outline" key={x} onClick={() => go(x)}>
              {x}
            </button>
          ))}
        </div>
      )}
      <Stats
        data={
          monitor
            ? {
                "CPU %": d.cpu,
                "RAM %": d.ram,
                "Process MB": d.memory,
                "Disk %": d.disk,
                Storage: size(d.storage),
                "Uptime s": d.uptime,
                "Retrieval ms": d.latency,
                Documents: d.documents,
                Chunks: d.chunks,
              }
            : {
                Documents: d.documents,
                "PDF pages": d.pages,
                Chunks: d.chunks,
                Words: d.words,
                Conversations: d.conversations,
                Questions: d.questions,
                "Retrieval ms": d.latency,
                Storage: size(d.storage),
              }
        }
      />
      <article>
        <b>
          {online
            ? "Backend, database and retrieval online"
            : "Connection lost · last sample"}
        </b>
        <p>
          Retrieval Engine: BM25 + TF-IDF · Answer Engine: Extractive Question
          Answering
        </p>
        <small>
          LLM Integration: Not Connected · Transformer Embeddings: Not Connected
          · Processing Mode: Local
        </small>
      </article>
      {monitor && <Chart line data={samples} keys={["CPU", "RAM"]} x="time" />}
      <h4>Last seven days · UTC</h4>
      <Chart data={d.activity} keys={["uploads", "queries", "indexing"]} />
      {monitor ? (
        <>
          <h4>System events</h4>
          {d.logs.map((r, i) => (
            <p key={i}>
              {r.created} · {r.event}
            </p>
          ))}
        </>
      ) : (
        <>
          <h4>Document formats</h4>
          <Chart
            x="format"
            data={[...new Set(docs.map((x) => x.type))].map((format) => ({
              format,
              documents: docs.filter((d) => d.type === format).length,
            }))}
            keys={["documents"]}
          />
          <div className="tiles">
            <article>
              <h4>Frequently searched</h4>
              {d.frequent.map((x) => (
                <p key={x.name}>
                  {x.name} · {x.n}
                </p>
              ))}
            </article>
            <article>
              <h4>Latest uploads</h4>
              {docs
                .slice(-5)
                .reverse()
                .map((x) => (
                  <p key={x.id}>{x.name}</p>
                ))}
            </article>
            <article>
              <h4>Recent chats</h4>
              {chats.slice(0, 5).map((x) => (
                <button key={x.id} onClick={() => history(x.id)}>
                  {x.name}
                </button>
              ))}
            </article>
          </div>
        </>
      )}
    </>
  );
}
function Settings({ cfg, load, R, fresh, ids, I, V }) {
  let [x, X] = S(cfg);
  async function action(url, message) {
    if (!confirm(message)) return;
    if (url === "delete") {
      for (let i of ids) await api("documents/" + i, null, "DELETE");
      I([]);
    } else if (url === "conversations") await api(url, null, "DELETE");
    else await api(url, {});
    await load(true);
    V(null);
    window.notify("Completed");
    if (url !== "index/rebuild") fresh();
  }
  return (
    <>
      <h2>Local preferences</h2>
      <div className="tiles">
        {Object.entries({
          method: "Retrieval method",
          k: "Top K",
          strategy: "Chunking",
          size: "Chunk words",
          overlap: "Overlap words",
          threshold: "Minimum TF-IDF cosine (0–1)",
          length: "Answer sentences",
          max_mb: "Upload limit (MB)",
          theme: "Theme",
          history: "Save chat history",
        }).map(([k, label]) => {
          let opts = {
              method: ["Combined", "BM25", "TF-IDF"],
              theme: ["Dark", "Light"],
              strategy: ["Sentence", "Paragraph", "Fixed"],
            }[k],
            set = (v) => X({ ...x, [k]: v });
          return (
            <label key={k}>
              {label}
              {opts ? (
                <Select v={x[k]} options={opts} set={set} />
              ) : k === "history" ? (
                <input
                  type="checkbox"
                  checked={x[k]}
                  onChange={() => set(!x[k])}
                />
              ) : (
                <input
                  type="number"
                  step="any"
                  value={x[k]}
                  onChange={(e) => set(e.target.value)}
                />
              )}
            </label>
          );
        })}
      </div>
      <p>
        Rebuild after changing chunk settings to apply them to existing files.
      </p>
      <div className="row wrap">
        <button
          className="primary"
          onClick={async () => {
            let s = await api("settings", x, "PUT");
            R(s.method);
            await load();
            window.notify("Preferences saved");
          }}
        >
          Save changes
        </button>
        <button
          className="outline"
          onClick={() => action("index/rebuild", "Rebuild every document?")}
        >
          Rebuild index
        </button>
        <a href="/api/source">
          <Download />
          Download source code
        </a>
        <a href="/api/export">
          <Download />
          Export application data
        </a>
      </div>
      <article>
        <h2>Privacy and storage</h2>
        <p>
          Files and SQLite records stay on this host. No external AI service,
          model or API key is used. This single-user workspace has no login or
          built-in encryption. Saved answers, reports and citations may retain
          excerpts after file deletion. Search queries are logged independently
          of chat history.
        </p>
        <button
          onClick={() => action("conversations", "Clear every conversation?")}
        >
          Clear history
        </button>
        <button
          onClick={() =>
            action(
              "reset",
              "Replace demo documents and remove their notes and memberships?",
            )
          }
        >
          Reset demo documents
        </button>
        <button
          className="red"
          disabled={!ids.length}
          onClick={() =>
            action(
              "delete",
              "Delete " + ids.length + " selected files permanently?",
            )
          }
        >
          Delete selected ({ids.length})
        </button>
      </article>
    </>
  );
}
export default function Tools(props) {
  let {
    page,
    docs,
    ids,
    I,
    groups,
    group,
    setGroup,
    go,
    load,
    fresh,
    open,
    cfg,
    method,
    R,
  } = props;
  let [q, Q] = S(""),
    [result, A] = S(),
    [k, K] = S(cfg.k),
    [exact, X] = S(false),
    [type, T] = S(""),
    [length, L] = S(5),
    [sections, P] = S([]),
    [outline, O] = S([]),
    [data, D] = S(),
    [saved, H] = S([]),
    [busy, B] = S(false),
    [kind, Y] = S("");
  let search = page === "Search",
    sum = page === "Summarize",
    comp = page === "Compare",
    extract = page === "Extract",
    store = sum ? "summaries" : "comparisons",
    selected = docs.filter((d) => ids.includes(d.id));
  E(() => {
    if (search) api("dashboard").then(D);
    if (sum || comp) api("saved/" + store).then(H);
  }, []);
  E(() => {
    A(null);
    P([]);
    if (sum) Promise.all(selected.map((d) => api("documents/" + d.id))).then(O);
  }, [ids.join(","), group]);
  if (["Overview", "System monitor", "Evaluation"].includes(page))
    return <Dashboard {...props} />;
  if (page === "Settings") return <Settings {...props} />;
  async function collection(id, x, method) {
    await api("collections" + (id ? "/" + id : ""), x, method);
    await load();
    window.notify("Collections updated");
  }
  if (page === "Collections")
    return (
      <>
        <button
          className="primary"
          onClick={() => {
            let name = prompt("Name the collection")?.trim();
            if (name) collection(null, { name, ids });
          }}
        >
          <Plus />
          Create from {ids.length} selected files
        </button>
        {groups.map((g) => (
          <article key={g.id}>
            <h2>{g.name}</h2>
            <p>{g.ids.length} documents</p>
            {docs.map((d) => (
              <label key={d.id}>
                <input
                  type="checkbox"
                  checked={g.ids.includes(d.id)}
                  onChange={() =>
                    collection(
                      g.id,
                      {
                        ids: g.ids.includes(d.id)
                          ? g.ids.filter((i) => i !== d.id)
                          : [...g.ids, d.id],
                      },
                      "PUT",
                    )
                  }
                />
                {d.name}
              </label>
            ))}
            <div className="row wrap">
              {["Document chat", "Search", "Summarize"].map((x) => (
                <button
                  key={x}
                  onClick={() => {
                    if (x === "Document chat") fresh();
                    setGroup(g.id);
                    go(x);
                  }}
                >
                  {x}
                </button>
              ))}
              <button
                onClick={() => {
                  let name = prompt("Rename", g.name)?.trim();
                  if (name) collection(g.id, { name }, "PUT");
                }}
              >
                Rename
              </button>
              <button
                className="red"
                onClick={() => {
                  if (confirm("Remove collection and keep documents?"))
                    collection(g.id, null, "DELETE");
                }}
              >
                Delete
              </button>
            </div>
          </article>
        ))}
      </>
    );
  async function run() {
    B(true);
    try {
      let r = await api(page.toLowerCase(), {
        query: q,
        ids,
        collection: group || null,
        method,
        k: +k,
        exact,
        type,
        length: +length,
        sections,
      });
      A(r);
      if (search) D(await api("dashboard"));
    } finally {
      B(false);
    }
  }
  let text =
    result &&
    (sum
      ? "Extractive summary\n" +
        result.keywords.join(", ") +
        "\n\n" +
        result.hits
          .map((h) => h.sentence + "\n" + h.name + " · " + h.ref)
          .join("\n\n")
      : comp
        ? "Common terms: " +
          result.common.join(", ") +
          "\n" +
          result.columns
            .map((c) =>
              [
                c.name,
                "Unique terms: " + c.unique.join(", "),
                "Cosines: " + c.similarity.join(", "),
                ...c.hits.map((h) => h.ref + " · " + h.text),
              ].join("\n"),
            )
            .join("\n\n")
        : "");
  let values =
    extract && result
      ? result.filter(
          (x) =>
            (!kind || x.kind === kind) &&
            x.value.toLowerCase().includes(q.toLowerCase()),
        )
      : [];
  function evidence(h) {
    return (
      <article key={h.id + "-" + h.sentence}>
        <button className="violet" onClick={() => open(h)}>
          {h.name} · {h.ref} {h.score != null ? " · " + h.score : ""}
        </button>
        <p>
          <Highlight s={h.sentence || h.text} q={q} />
        </p>
      </article>
    );
  }
  return (
    <>
      <h2>
        {
          {
            Search: "Search knowledge base",
            Compare: "Side-by-side comparison",
            Summarize: "Extractive summary",
            Extract: "Rule-based extraction",
          }[page]
        }
      </h2>
      <div className="row wrap my-4">
        <Select
          v={group}
          set={(v) => setGroup(+v)}
          options={[{ id: 0, name: "All collections" }, ...groups]}
        />
        <button className="outline" onClick={() => setGroup(0)}>
          Select all
        </button>
        {selected.length} selected
      </div>
      <div className="row wrap mb-4">
        {docs.map((d) => (
          <button
            key={d.id}
            className={ids.includes(d.id) ? "active" : "outline"}
            onClick={() => {
              if (
                group &&
                !groups.find((g) => g.id === group)?.ids.includes(d.id)
              )
                setGroup(0);
              I(
                ids.includes(d.id)
                  ? ids.filter((i) => i !== d.id)
                  : [...ids, d.id],
              );
            }}
          >
            {d.name}
          </button>
        ))}
      </div>
      {sum && (
        <>
          <details>
            <summary>
              Limit to pages or sections ({sections.length || "all"})
            </summary>
            {outline.map((d) => (
              <div key={d.id}>
                <b>{d.name}</b>
                {d.outline.map((s) => {
                  let id = d.id + ":" + s.num;
                  return (
                    <label key={id}>
                      <input
                        type="checkbox"
                        checked={sections.includes(id)}
                        onChange={() =>
                          P(
                            sections.includes(id)
                              ? sections.filter((x) => x !== id)
                              : [...sections, id],
                          )
                        }
                      />
                      {s.section}
                    </label>
                  );
                })}
              </div>
            ))}
          </details>
          <Select
            v={length}
            set={L}
            options={[
              "Short",
              "Medium",
              "Detailed",
              "Key points",
              "Important sentences",
            ].map((name, i) => ({ name, id: [3, 5, 12, 4, 8][i] }))}
          />
        </>
      )}
      {extract && (
        <p>
          Patterns can miss values and produce false positives. Verify each
          match against its source.
        </p>
      )}
      {(search || comp) && (
        <>
          <input
            value={q}
            placeholder={
              search
                ? "Find passages…"
                : "Optional topic, e.g. eligibility requirements"
            }
            onKeyDown={(e) => e.key === "Enter" && run()}
            onChange={(e) => Q(e.target.value)}
          />
          <div className="row wrap my-4">
            <Select
              v={method}
              set={R}
              options={["Combined", "BM25", "TF-IDF"]}
            />
            <label>
              Top K
              <input
                style={{ width: 75 }}
                type="number"
                min="1"
                max="50"
                value={k}
                onChange={(e) => K(e.target.value)}
              />
            </label>
            {search && (
              <>
                <Select
                  v={type}
                  set={T}
                  options={[
                    { id: "", name: "All formats" },
                    "pdf",
                    "docx",
                    "txt",
                    "md",
                    "csv",
                  ]}
                />
                <label>
                  <input
                    type="checkbox"
                    checked={exact}
                    onChange={() => X(!exact)}
                  />
                  Exact phrase
                </label>
              </>
            )}
          </div>
        </>
      )}
      <button
        className="primary my-4"
        disabled={busy || !ids.length}
        onClick={run}
      >
        <Play />
        {busy ? "Processing…" : sum ? "Generate summary" : page}
      </button>
      {search && data && (
        <details open={!result}>
          <summary>Recent searches and popular terms</summary>
          <p>{data.popular.map(([t, n]) => t + " (" + n + ")").join(" · ")}</p>
          {data.searches.map((s) => (
            <button key={s.id} onClick={() => Q(s.query)}>
              {s.query} · {s.created}
            </button>
          ))}
        </details>
      )}
      {(sum || comp) && saved.length > 0 && (
        <details>
          <summary>Saved reports ({saved.length})</summary>
          {saved.map((x) => (
            <details key={x.id}>
              <summary>{x.name}</summary>
              <p className="whitespace-pre-wrap">{x.content}</p>
            </details>
          ))}
        </details>
      )}
      {result && (
        <>
          {text && (
            <div className="row wrap">
              <button onClick={() => copy(text)}>
                <Copy />
                Copy
              </button>
              <button
                onClick={async () => {
                  let name = prompt("Report title", page + " " + q);
                  if (name)
                    H(await api("saved/" + store, { name, content: text }));
                }}
              >
                <Save />
                Save
              </button>
              <button onClick={() => save(page + ".txt", text)}>
                <Download />
                Text
              </button>
              <button
                onClick={async () => {
                  let r = await fetch("/api/report", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name: page, content: text }),
                  });
                  if (r.ok) save(page + ".pdf", await r.blob());
                  else window.notify("Report export failed");
                }}
              >
                <Download />
                PDF report
              </button>
            </div>
          )}
          {search && (
            <p>
              {result.hits.length} results · {result.latency} ms ·{" "}
              {result.method}
            </p>
          )}
          {sum && <p>Keywords · {result.keywords.join(", ")}</p>}
          {result.hits?.map(evidence)}
          {comp && (
            <>
              <p>
                Shared lexical topics ·{" "}
                {result.common.join(", ") || "No common terms"}
              </p>
              <div className="flex gap-3 overflow-auto">
                {result.columns.map((c) => {
                  let d = docs.find((x) => x.id === c.doc);
                  return (
                    <div key={c.doc} style={{ flex: "1 0 270px" }}>
                      <h2>{c.name}</h2>
                      <p>
                        {d.type} · {size(d.size)} · {d.words} words · {d.chunks}{" "}
                        chunks
                      </p>
                      <p>Unique terms · {c.unique.join(", ")}</p>
                      {c.similarity.map((v, i) => (
                        <small key={i}>
                          TF-IDF cosine vs {result.columns[i].name} · {v}
                        </small>
                      ))}
                      {c.hits.length ? (
                        c.hits.map(evidence)
                      ) : (
                        <p>No matching passages</p>
                      )}
                    </div>
                  );
                })}
              </div>
            </>
          )}
          {extract && (
            <>
              <div className="row wrap">
                <input
                  placeholder="Filter values"
                  value={q}
                  onChange={(e) => Q(e.target.value)}
                />
                <Select
                  v={kind}
                  set={Y}
                  options={[
                    { id: "", name: "All categories" },
                    ...new Set(result.map((x) => x.kind)),
                  ]}
                />
                <button
                  onClick={() =>
                    save(
                      "extraction.csv",
                      "Category,Value,Document,Reference\n" +
                        values
                          .map((x) =>
                            [x.kind, x.value, x.name, x.ref]
                              .map(
                                (v) =>
                                  '"' +
                                  v
                                    .replace(/^[=+@-]/, "'$&")
                                    .replaceAll('"', '""') +
                                  '"',
                              )
                              .join(","),
                          )
                          .join("\n"),
                    )
                  }
                >
                  Download CSV
                </button>
              </div>
              <p>{values.length} values</p>
              {values.map((x, i) => (
                <article key={i}>
                  <small>{x.kind}</small>
                  <button onClick={() => copy(x.value)}>
                    <Copy />
                    {x.value}
                  </button>
                  <button
                    className="violet"
                    onClick={async () =>
                      open(
                        (await api("documents/" + x.doc + "/chunks")).find(
                          (h) => h.id === x.id,
                        ) || x,
                      )
                    }
                  >
                    {x.name} · {x.ref}
                  </button>
                </article>
              ))}
            </>
          )}
        </>
      )}
    </>
  );
}
