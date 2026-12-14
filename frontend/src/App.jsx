import React, { useState as S, useEffect as E, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelsTopLeft,
  MessageSquare,
  Library,
  Search,
  PanelLeft,
  PanelRight,
  Plus,
  Upload,
  FileText,
  ArrowUp,
  ArrowUpRight,
  Layers,
  Settings,
  Clock3,
  Copy,
  RefreshCw,
  Pencil,
  Trash2,
  Download,
  LayoutGrid,
  List,
  CalendarDays,
  GraduationCap,
  ClipboardList,
  Code2,
  ShieldCheck,
  SquarePen,
  ChevronDown,
  X,
  BookOpen,
  Files,
  ChartColumn,
  Activity,
  Folder,
  TextSearch,
  GitCompare,
  ScanText,
  LayoutDashboard,
} from "lucide-react";
import { api, save, copy, size, Icon, Viewer, Select } from "./ui";
import "@fontsource-variable/inter";
import "./style.css";
const tools = {
  Overview: LayoutDashboard,
  Search: Search,
  Summarize: BookOpen,
  Compare: GitCompare,
  Extract: ScanText,
  Collections: Folder,
  Evaluation: ChartColumn,
  "System monitor": Activity,
  Settings: Settings,
};
const Tools = React.lazy(() => import("./Tools"));
const nav = {
  "Document chat": MessageSquare,
  "Document library": Library,
  "Chat history": Clock3,
};
const suggestions = [
  [CalendarDays, "How many annual leave days are available?"],
  [GraduationCap, "What are the internship eligibility requirements?"],
  [ClipboardList, "What is the minimum attendance requirement?"],
  [Code2, "What are the software project deliverables?"],
];
function Art() {
  return (
    <svg width="170" height="112" viewBox="0 0 170 112" aria-hidden="true">
      <defs>
        <linearGradient id="sheet" x2="1" y2="1">
          <stop stopColor="#d7c7ff" />
          <stop offset=".45" stopColor="#9569ff" />
          <stop offset="1" stopColor="#5025db" />
        </linearGradient>
      </defs>
      {[26, 13, 0].map((v, i) => (
        <g key={i} transform={"translate(0 " + v + ")"}>
          <path
            d="M40 39 Q35 35 41 32 L80 12 Q85 10 90 12 L129 32 Q135 35 130 39 L90 61 Q85 64 80 61Z"
            fill={["#39208c", "#6340da", "url(#sheet)"][i]}
            stroke="#bca6ff"
            strokeWidth="1.5"
          />
        </g>
      ))}
      <path
        d="M69 32l16 8 15-8M77 28l9 5 7-4"
        fill="none"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
      />
      {[
        [136, 18, 8],
        [30, 67, 5],
        [119, 82, 4],
        [46, 15, 3],
      ].map(([x, y, r]) => (
        <path
          key={x}
          transform={"translate(" + x + " " + y + ") scale(" + r / 10 + ")"}
          d="M0 -11 Q1 -1 10 0 Q1 1 0 11 Q-1 1 -10 0 Q-1 -1 0 -11"
          fill="#b895ff"
        />
      ))}
    </svg>
  );
}
function App() {
  const [docs, D] = S([]),
    [ids, I] = S([]),
    [chats, H] = S([]),
    [chat, J] = S(null),
    [msgs, M] = S([]),
    [page, G] = S("Document chat"),
    [left, L] = S(innerWidth > 800),
    [source, V] = S(null),
    [cfg, A] = S(),
    [method, R] = S("Combined"),
    [q, Q] = S(""),
    [busy, B] = S(""),
    [toast, N] = S(""),
    [filter, W] = S(""),
    [type, Y] = S(""),
    [sort, O] = S("Newest"),
    [grid, U] = S(true),
    [drop, F] = S(false),
    file = useRef(),
    end = useRef(),
    timer = useRef();
  const [groups, Groups] = S([]),
    [group, Group] = S(0);
  function setGroup(id) {
    Group(id);
    I(id ? groups.find((g) => g.id === id)?.ids || [] : docs.map((d) => d.id));
  }
  window.notify = (s) => {
    N(s);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => N(""), 4500);
  };
  async function load(first = false) {
    let [d, h, c, g] = await Promise.all(
      ["documents", "conversations", "settings", "collections"].map((x) =>
        api(x),
      ),
    );
    D(d);
    H(h);
    A(c);
    Groups(g);
    if (group && !g.some((x) => x.id === group)) Group(0);
    if (first) {
      I(d.map((x) => x.id));
      R(c.method);
      if (innerWidth >= 1100 && d.length) V({ doc: d[0].id, num: 1 });
    }
  }
  E(() => {
    window.onunhandledrejection = (e) => {
      window.notify(e.reason.message);
      B("");
    };
    load(true);
  }, []);
  E(() => end.current?.scrollIntoView(), [msgs, busy, page]);
  function go(x) {
    G(x);
    W("");
    if (innerWidth < 801) L(false);
    if (x !== "Document chat" || innerWidth < 1100) V(null);
  }
  function fresh() {
    J(null);
    M([]);
    Q("");
    go("Document chat");
  }
  async function history(id) {
    let h = await api("conversations/" + id);
    Group(groups.some((g) => g.id === h.collection) ? h.collection : 0);
    M(h.messages);
    J(id);
    I(JSON.parse(h.ids).filter((i) => docs.some((d) => d.id === i)));
    go("Document chat");
    V(null);
  }
  async function upload(files) {
    F(false);
    let next = [];
    for (let f of files) {
      B(
        "Indexing " +
          (next.length + 1) +
          " of " +
          files.length +
          " · " +
          f.name,
      );
      let a = new FormData();
      a.append("files", f);
      next.push(...(await api("documents/upload", a)));
    }
    await load();
    Group(0);
    I([...new Set([...ids, ...next.filter((x) => x.id).map((x) => x.id)])]);
    B("");
    window.notify(
      next
        .filter((x) => x.error)
        .map((x) => x.name + " · " + x.error)
        .join(", ") || next.length + " indexed",
    );
  }
  async function ask(query) {
    if (!query.trim() || busy) return;
    B("Retrieving passages…");
    Q("");
    let m = await api("chat", {
      ids,
      collection: group || null,
      query,
      method,
      chat,
      previous: msgs.at(-1)?.resolved || "",
    });
    J(m.chat);
    M([...msgs, m]);
    B("");
    await load();
  }
  async function edit(path, data, method = "PATCH") {
    await api(path, data, method);
    await load();
    window.notify("Updated");
  }
  function rename(path, v) {
    let name = prompt("Display name", v)?.trim();
    if (name) edit(path, { name });
  }
  function open(x) {
    if (!docs.some((d) => d.id === x.doc)) {
      window.notify("Original file deleted. Saved citation only.");
      return;
    }
    V(x);
    if (innerWidth < 801) L(false);
  }
  function exportChat(h) {
    api("conversations/" + h.id).then((a) =>
      save(
        "conversation.txt",
        a.messages
          .map((m) =>
            [
              m.question,
              m.answer,
              ...m.hits.map(
                (x, i) =>
                  "[" + (i + 1) + "] " + x.name + " — " + x.ref + "\n" + x.text,
              ),
            ].join("\n"),
          )
          .join("\n\n"),
      ),
    );
  }
  function toggle(i) {
    if (group && !groups.find((g) => g.id === group)?.ids.includes(i)) Group(0);
    I(ids.includes(i) ? ids.filter((x) => x !== i) : [...ids, i]);
  }
  let current = chats.find((x) => x.id === chat),
    chatPage = page === "Document chat",
    all = docs.map((d) => d.id),
    filtered = docs
      .filter(
        (d) =>
          (!group || d.collections.includes(group)) &&
          d.name.toLowerCase().includes(filter.toLowerCase()) &&
          (!type || d.type === type),
      )
      .sort((a, b) =>
        sort === "Newest"
          ? b.id - a.id
          : sort === "Oldest"
            ? a.id - b.id
            : b.size - a.size,
      );
  let pick = () => file.current.click(),
    uploadBtn = (
      <button className="primary" onClick={pick}>
        <Upload /> Upload documents
      </button>
    );
  let check = (
    <button
      onClick={() => {
        Group(0);
        I(ids.length === docs.length ? [] : all);
      }}
    >
      {ids.length === docs.length ? "Clear all" : "Select all"}
    </button>
  );
  if (!cfg) return <div className="pad">{toast || "Loading workspace…"}</div>;
  return (
    <div
      className={"shell " + cfg.theme}
      onDragOver={(e) => {
        e.preventDefault();
        F(true);
      }}
      onDrop={(e) => {
        e.preventDefault();
        upload([...e.dataTransfer.files]);
      }}
    >
      <input
        hidden
        type="file"
        multiple
        ref={file}
        accept=".pdf,.docx,.txt,.md,.csv"
        onChange={(e) => {
          upload([...e.target.files]);
          e.target.value = "";
        }}
      />
      {left && (
        <nav>
          <header>
            <span className="logo">
              <Layers />
            </span>{" "}
            DocuMind <span className="grow" />
            <Icon
              i={PanelLeft}
              title="Collapse sidebar"
              onClick={() => L(false)}
            />
          </header>
          <div className="scroll navbody">
            {uploadBtn}
            {Object.entries(nav).map(([x, C]) => (
              <button
                key={x}
                className={"wide " + (page === x ? "active" : "")}
                onClick={() => go(x)}
              >
                <C />
                {x}
              </button>
            ))}
            <details open={!!tools[page]}>
              <summary>Workspace tools</summary>
              {Object.entries(tools).map(([x, C]) => (
                <button
                  key={x}
                  className={"wide " + (page === x ? "active" : "")}
                  onClick={() => go(x)}
                >
                  <C />
                  {x}
                </button>
              ))}
            </details>
            <hr />
            {groups.length > 0 && (
              <Select
                className="w-full"
                v={group}
                set={(v) => setGroup(+v)}
                options={[{ id: 0, name: "All collections" }, ...groups]}
              />
            )}
            <div className="row">
              <h4>Documents ({ids.length})</h4>
              <span className="grow" />
              {check}
            </div>
            {docs.map((d) => (
              <div className="row doc" key={d.id}>
                <input
                  aria-label={"Select " + d.name}
                  type="checkbox"
                  checked={ids.includes(d.id)}
                  onChange={() => toggle(d.id)}
                />
                <button
                  title={d.name}
                  onClick={() => open({ doc: d.id, num: 1 })}
                >
                  <FileText className={d.type === "pdf" ? "red" : "violet"} />
                  <span className="truncate">{d.name}</span>
                </button>
              </div>
            ))}
            <hr />
            <h4>Recent chats</h4>
            {chats.length ? (
              chats.slice(0, 6).map((h) => (
                <button
                  className="wide"
                  key={h.id}
                  onClick={() => history(h.id)}
                >
                  <MessageSquare />
                  <span className="truncate">{h.name}</span>
                </button>
              ))
            ) : (
              <small>Your chats will appear here</small>
            )}
          </div>
          <footer>
            <span className="dot" /> Local workspace
            <span className="grow" />
            <Icon
              i={Settings}
              title="Settings"
              onClick={() => go("Settings")}
            />
          </footer>
        </nav>
      )}
      <main>
        <header>
          {!left && (
            <Icon i={PanelLeft} title="Open sidebar" onClick={() => L(true)} />
          )}
          {page}
          <span className="grow" />
          {current && chatPage && (
            <>
              <Icon
                i={Download}
                title="Export conversation"
                onClick={() => exportChat(current)}
              />
              <Icon
                i={Trash2}
                title="Clear chat"
                onClick={() => {
                  if (confirm("Clear conversation?")) {
                    edit("conversations/" + chat, { clear: true });
                    M([]);
                  }
                }}
              />
            </>
          )}
          <button className="outline" onClick={fresh}>
            <SquarePen /> New chat
          </button>
          {!source && docs.length > 0 && (
            <Icon
              i={PanelRight}
              title="Open preview"
              onClick={() => open({ doc: ids[0] || docs[0].id, num: 1 })}
            />
          )}
        </header>
        {chatPage ? (
          <>
            <section className="scroll chat">
              {group !== 0 && (
                <small className="mx-auto mt-3">
                  Collection · {groups.find((g) => g.id === group)?.name}
                </small>
              )}
              {!msgs.length ? (
                <div className="welcome">
                  <Art />
                  <h1>Ask your documents</h1>
                  <p>
                    Get answers grounded in your files, with source citations.
                  </p>
                  {!docs.length ? (
                    <button className="primary mx-auto" onClick={pick}>
                      Upload your first document
                    </button>
                  ) : (
                    <div className="cards">
                      {(docs.some((d) => d.demo && ids.includes(d.id))
                        ? suggestions
                        : [
                            [Search, "What is the main objective?"],
                            [BookOpen, "What are the key findings?"],
                            [CalendarDays, "What is the deadline?"],
                            [ClipboardList, "What are the requirements?"],
                          ]
                      ).map(([C, t]) => (
                        <button key={t} onClick={() => ask(t)}>
                          <C />
                          {t}
                          <ArrowUpRight />
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <div className="thread">
                  {msgs.map((m, i) => (
                    <section key={i}>
                      <div className="question">
                        {m.question}
                        <Icon
                          i={Pencil}
                          title="Edit question"
                          onClick={() => Q(m.question)}
                        />
                      </div>
                      <b className="row">
                        <Layers className="violet" /> Extractive Document
                        Assistant
                      </b>
                      {m.parts.length ? (
                        m.parts.map((a, j) => (
                          <p key={j}>
                            {a.text}{" "}
                            <button
                              className="cite"
                              onClick={() => open(m.hits[a.source - 1])}
                            >
                              [{a.source}]
                            </button>
                          </p>
                        ))
                      ) : (
                        <p>{m.answer}</p>
                      )}
                      {m.hits.map((x, j) => (
                        <button
                          className="wide evidence"
                          key={j}
                          onClick={() => open(x)}
                        >
                          [{j + 1}] {x.name} · {x.ref} <small>{x.score}</small>
                        </button>
                      ))}
                      <div className="row">
                        <small>
                          {m.method} · {m.total} ms · {m.hits.length} passages
                        </small>
                        <Icon
                          i={Copy}
                          title="Copy answer"
                          onClick={() => copy(m.answer)}
                        />
                        <Icon
                          i={RefreshCw}
                          title="Retry"
                          onClick={() => ask(m.question)}
                        />
                      </div>
                    </section>
                  ))}
                  <div ref={end} />
                </div>
              )}
            </section>
            <div className="bottom">
              <div className="composer">
                <textarea
                  value={q}
                  rows="2"
                  placeholder="Ask a question about your documents…"
                  onChange={(e) => Q(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      ask(q);
                    }
                  }}
                />
                <div className="row">
                  <Icon i={Plus} title="Attach documents" onClick={pick} />
                  <button onClick={() => L(!left)}>
                    <Files />
                    {ids.length} selected
                  </button>
                  <span className="grow" />
                  <Select
                    title="Retrieval method"
                    v={method}
                    set={R}
                    options={["Combined", "BM25", "TF-IDF"]}
                  />
                  <Icon
                    className="primary send"
                    i={ArrowUp}
                    title="Send question"
                    disabled={!!busy}
                    onClick={() => ask(q)}
                  />
                </div>
              </div>
              <small>
                <ShieldCheck /> Extractive answers · Processed locally
              </small>
            </div>
          </>
        ) : (
          <section className="scroll content" key={page}>
            {page === "Document library" ? (
              <>
                <div className="row wrap">
                  <input
                    placeholder="Search documents"
                    value={filter}
                    onChange={(e) => W(e.target.value)}
                  />
                  <Select
                    v={type}
                    set={Y}
                    options={[
                      { id: "", name: "All formats" },
                      "pdf",
                      "docx",
                      "txt",
                      "md",
                      "csv",
                    ]}
                  />
                  <Select
                    v={sort}
                    set={O}
                    options={["Newest", "Oldest", "Largest"]}
                  />
                  <Icon
                    i={grid ? List : LayoutGrid}
                    title="Switch view"
                    onClick={() => U(!grid)}
                  />
                  {uploadBtn}
                </div>
                {filtered.length === 0 && (
                  <p>No matching documents. Change filters or upload a file.</p>
                )}
                <div className={grid ? "tiles" : "tableView"}>
                  {filtered.map((d) => (
                    <article key={d.id}>
                      {grid && d.pages && (
                        <img
                          className="thumb"
                          src={"/api/documents/" + d.id + "/preview"}
                          onClick={() => open({ doc: d.id, num: 1 })}
                        />
                      )}
                      <button onClick={() => open({ doc: d.id, num: 1 })}>
                        <FileText />
                        {d.name}
                      </button>
                      <p>
                        {d.type} · {size(d.size)} ·{" "}
                        {d.pages && d.pages + " pages · "}
                        {d.words} words · {d.chunks} chunks
                      </p>
                      <small>
                        {groups
                          .filter((g) => d.collections.includes(g.id))
                          .map((g) => g.name)
                          .join(", ")}{" "}
                        · {d.created} · {d.status}{" "}
                        {d.demo ? "· Fictional demo" : ""}
                      </small>
                      <div className="row">
                        <Icon
                          i={Pencil}
                          title="Rename"
                          onClick={() => rename("documents/" + d.id, d.name)}
                        />
                        <a href={"/api/documents/" + d.id + "/download"}>
                          <Download />
                        </a>
                        <Icon
                          i={RefreshCw}
                          title="Re-index"
                          onClick={() =>
                            edit("documents/" + d.id + "/reindex", {}, "POST")
                          }
                        />
                        <Icon
                          i={Trash2}
                          title="Delete"
                          onClick={() => {
                            if (confirm("Delete " + d.name + "?")) {
                              V(null);
                              I(ids.filter((i) => i !== d.id));
                              edit("documents/" + d.id, null, "DELETE");
                            }
                          }}
                        />
                      </div>
                    </article>
                  ))}
                </div>
              </>
            ) : page === "Chat history" ? (
              <>
                <input
                  placeholder="Search chats"
                  value={filter}
                  onChange={(e) => W(e.target.value)}
                />
                <button
                  onClick={() => {
                    if (confirm("Clear history?")) {
                      edit("conversations", null, "DELETE");
                      fresh();
                    }
                  }}
                >
                  Clear history
                </button>
                {chats
                  .filter((h) =>
                    h.name.toLowerCase().includes(filter.toLowerCase()),
                  )
                  .map((h) => (
                    <article key={h.id}>
                      <button onClick={() => history(h.id)}>{h.name}</button>
                      <p>
                        {groups.find((g) => g.id === h.collection)?.name}{" "}
                        {h.created} → {h.updated} · {h.count} messages
                      </p>
                      <small>
                        {docs
                          .filter((d) => JSON.parse(h.ids).includes(d.id))
                          .map((d) => d.name)
                          .join(", ")}
                      </small>
                      <div className="row">
                        <Icon
                          i={Pencil}
                          title="Rename conversation"
                          onClick={() =>
                            rename("conversations/" + h.id, h.name)
                          }
                        />
                        <Icon
                          i={Download}
                          title="Export"
                          onClick={() => exportChat(h)}
                        />
                        <Icon
                          i={Trash2}
                          title="Delete conversation"
                          onClick={() => {
                            if (confirm("Delete conversation?")) {
                              edit("conversations/" + h.id, null, "DELETE");
                              if (chat === h.id) {
                                J(null);
                                M([]);
                              }
                            }
                          }}
                        />
                      </div>
                    </article>
                  ))}
              </>
            ) : (
              <React.Suspense fallback="Loading tools…">
                <Tools
                  {...{
                    page,
                    go,
                    docs,
                    chats,
                    history,
                    uploadBtn,
                    fresh,
                    cfg,
                    load,
                    R,
                    ids,
                    I,
                    V,
                    groups,
                    group,
                    setGroup,
                    open,
                    method,
                  }}
                />
              </React.Suspense>
            )}
          </section>
        )}
      </main>
      {source && docs.some((d) => d.id === source.doc) && (
        <Viewer
          key={source.doc}
          {...{ source, open, docs }}
          close={() => V(null)}
        />
      )}
      {(toast || busy) && <div className="toast">{busy || toast}</div>}
      {drop && (
        <div className="drop" onDragLeave={() => F(false)}>
          Drop documents to index locally
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
