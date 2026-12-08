import React, { useCallback, useEffect, useMemo, useState } from "react";

const STAGES = [
  { id: "迁程眉", hint: "开程与客机入档" },
  { id: "客机档", hint: "源侧客机名册" },
  { id: "预拷流水", hint: "首轮页流入轨" },
  { id: "脏页环", hint: "迭代追赶到收敛" },
  { id: "切轨窗", hint: "短窗停机切轨" },
  { id: "认领席", hint: "对端起卷认领" },
  { id: "页差帘", hint: "源对端页账" },
  { id: "页封", hint: "原件栏与副本栏同封" },
  { id: "迁成核", hint: "四位同票核对" },
];

async function api(path, opts) {
  const r = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  return r.json();
}

function say(path, r) {
  if (!r) return { text: "无应答", bad: true };
  if (r.ok === false && r.err) return { text: r.err, bad: true };
  if (path === "/迁面卸净") return { text: `迁面已卸净 · 世代 ${r.迁面世代 ?? "—"}` };
  if (path === "/纳入客机") return { text: r.msg || `已纳入客机 ${r.纳入 ?? ""}`.trim() };
  if (path === "/开迁程") return { text: `迁程 ${r.程号} 已开 · 预拷 ${r.流水号}` };
  if (path === "/追赶一轮") {
    return {
      text: `第 ${r.迭代} 轮 · 脏页 ${r.脏页数} · ${r.收敛 === "是" ? "已收敛" : "未收敛"}`,
    };
  }
  if (path === "/开窗切轨") return { text: `切轨窗 ${r.窗号} 已合 · 停机 ${r.停机毫秒} ms` };
  if (path === "/对端认领起卷") {
    const pass = r.迁成核?.通过;
    return {
      text: `认领 ${r.席号} · 卷 ${r.对端卷号} · ${pass ? "迁成核通过" : "迁成核未齐"}`,
      bad: !pass,
    };
  }
  if (path === "/零一主链") {
    const pass = r.迁成核?.通过;
    return {
      text: pass ? `主链跑通 · 程 ${r.迁成核?.程号 || r.开迁?.程号 || ""}` : (r.err || "主链未齐"),
      bad: !pass,
    };
  }
  if (path === "/页封印") {
    if (r.ok === false) return { text: r.err || "封印未就", bad: true };
    return { text: `封印 ${r.证号} · 世代 ${r.封印世代} · ${r.封态?.状态}` };
  }
  if (path === "/页封清残") return { text: "残证与半印已清，摘要退回空白，禁改灯灭" };
  if (path === "/页封撕证") return { text: r.ok ? "封印证已撕，封态转红" : "无证可撕", bad: !r.ok };
  if (path === "/页封改页") {
    if (r.ok === false) return { text: r.err || "改页被拒", bad: true };
    return { text: `已改页 · 现封态 ${r.改后封态?.状态}` };
  }
  return { text: "已完成", bad: false };
}

function short(v) {
  if (!v) return "—";
  return v.length > 18 ? `${v.slice(0, 18)}…` : v;
}

function ExportTable() {
  const [件, set件] = useState(null);
  const 拉 = async () => {
    const r = await api("/页封导出");
    set件(r);
  };
  return (
    <div className="export">
      <div className="ops">
        <button onClick={拉}>导出封印证（摘要/世代/证号/程号）</button>
      </div>
      {件 && (
        <>
          <p className="hint-line">算法名：<code>{件.算法名}</code> · 共 {件.件数} 件</p>
          <Sheet
            rows={件.件}
            cols={["摘要", "封印世代", "证号", "程号", "算法名", "态"]}
          />
        </>
      )}
    </div>
  );
}

function Sheet({ rows, cols }) {
  if (!rows?.length) return <p className="empty">这一站还没有行</p>;
  return (
    <div className="sheet">
      <table>
        <thead>
          <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>{cols.map((c) => <td key={c}>{String(row[c] ?? "")}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function App() {
  const [stage, setStage] = useState("迁程眉");
  const [data, setData] = useState(null);
  const [flash, setFlash] = useState({ text: "", bad: false });

  const load = useCallback(async () => {
    const d = await api("/总览");
    setData(d);
  }, []);

  useEffect(() => { load(); }, [load]);

  const act = async (path, body) => {
    const r = await api(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
    setFlash(say(path, r));
    await load();
  };

  const 核 = data?.迁成核;

  const panel = useMemo(() => {
    if (!data) return <p className="empty">加载中…</p>;
    if (stage === "迁程眉") {
      return (
        <>
          <div className="ops">
            <button className="primary" onClick={() => act("/迁面卸净")}>迁面卸净</button>
            <button onClick={() => act("/纳入客机")}>纳入客机</button>
            <button onClick={() => act("/开迁程", { 机号: "机甲", 源宿: "宿甲", 对端宿: "宿乙" })}>开迁程</button>
            <button onClick={() => act("/零一主链")}>一键主链</button>
          </div>
          <Sheet rows={data.迁程} cols={["程号", "机号", "源宿", "对端宿", "世代", "态", "封徽", "封印世代", "封印证号"]} />
        </>
      );
    }
    if (stage === "客机档") {
      return <Sheet rows={data.客机} cols={["机号", "名文", "内存页估", "态"]} />;
    }
    if (stage === "预拷流水") {
      return <Sheet rows={data.预拷} cols={["流水号", "程号", "轮次", "页数", "字节估", "页封摘要"]} />;
    }
    if (stage === "脏页环") {
      return (
        <>
          <div className="ops">
            <button className="primary" onClick={() => act("/追赶一轮", {})}>追赶一轮</button>
          </div>
          <Sheet rows={data.脏页} cols={["环号", "程号", "迭代", "脏页数", "收敛"]} />
        </>
      );
    }
    if (stage === "切轨窗") {
      return (
        <>
          <div className="ops">
            <button className="primary" onClick={() => act("/开窗切轨", {})}>开窗切轨</button>
          </div>
          <Sheet rows={data.切轨} cols={["窗号", "程号", "停机毫秒", "态", "禁改"]} />
        </>
      );
    }
    if (stage === "认领席") {
      return (
        <>
          <div className="ops">
            <button className="primary" onClick={() => act("/对端认领起卷", {})}>对端认领起卷</button>
          </div>
          <Sheet rows={data.认领} cols={["席号", "程号", "对端卷号", "态"]} />
        </>
      );
    }
    if (stage === "页差帘") {
      return <Sheet rows={data.页差} cols={["帘号", "程号", "源页账", "对端页账", "差数", "摘要", "封印世代", "封印证号"]} />;
    }
    if (stage === "页封") {
      const 列 = data.页封 || [];
      return (
        <>
          <p className="hint-line">
            摘要算法 <code>{data.页封算法}</code> · 原件栏（迁成核封印列 / 切轨窗禁改灯 / 预拷流水摘要位）
            与副本栏（页差帘摘要 / 迁程眉封徽）缺一即未封。
          </p>
          <div className="ops">
            <button className="primary" onClick={() => act("/页封印", {})}>点封印</button>
            <button onClick={() => act("/页封清残", {})}>清残</button>
          </div>
          {!列.length ? <p className="empty">还没有可封的迁程</p> : 列.map((f) => (
            <div className={`seal-card ${f.颜色 === "绿" ? "green" : f.颜色 === "红" ? "red" : "off"}`} key={f.程号}>
              <div className="seal-head">
                <strong>{f.程号}</strong>
                <span className={`seal-badge ${f.颜色 === "绿" ? "pass" : f.颜色 === "红" ? "fail" : "muted"}`}>
                  {f.状态}
                </span>
                <span className={`lamp ${f.原件栏.切轨窗禁改灯 ? "on" : "off"}`} title="切轨窗禁改灯">
                  禁改灯·{f.原件栏.切轨窗禁改灯 ? "亮" : "灭"}
                </span>
              </div>
              <div className="seal-cols">
                <div className="seal-col">
                  <h4>原件栏</h4>
                  <p>迁成核封印列：{f.原件栏.迁成核封印列 || "—"}</p>
                  <p>预拷流水摘要位：{short(f.原件栏.预拷流水摘要位)}</p>
                  <p className={f.原件栏.齐 ? "pass" : "fail"}>{f.原件栏.齐 ? "原件齐" : "原件空白"}</p>
                </div>
                <div className="seal-col">
                  <h4>副本栏（复写纸）</h4>
                  <p>页差帘摘要：{short(f.副本栏.页差帘摘要)}</p>
                  <p>迁程眉封徽：{f.副本栏.迁程眉封徽 || "—"}</p>
                  <p className={f.副本栏.齐 ? "pass" : "fail"}>{f.副本栏.齐 ? "副本齐" : "副本空白"}</p>
                </div>
              </div>
              <div className="ops seal-ops">
                <button onClick={() => act("/页封撕证", { 程号: f.程号 })}>撕证</button>
                <button onClick={() => act("/页封改页", { 程号: f.程号, 源页账: 9999 })}>经切轨窗改页</button>
              </div>
            </div>
          ))}
          <ExportTable />
        </>
      );
    }
    if (stage === "迁成核") {
      return (
        <>
          <p className={`verdict ${核?.通过 ? "pass" : "fail"}`}>
            {核?.通过 ? "核对通过" : `未通过 · ${核?.原因 || "迁程未齐"}`}
          </p>
          <div className="meter">
            {[
              ["预拷已入", 核?.预拷已入],
              ["追赶收敛", 核?.追赶收敛],
              ["切轨已合", 核?.切轨已合],
              ["对端已起", 核?.对端已起],
            ].map(([k, v]) => (
              <div className="cell" key={k}>
                <strong>{k}</strong>
                <span className={v ? "pass" : "fail"}>{v ? "是" : "否"}</span>
              </div>
            ))}
          </div>
        </>
      );
    }
    return null;
  }, [stage, data, 核]);

  return (
    <div className="app">
      <aside className="hero">
        <h1 className="brand">活迁</h1>
        <p className="lead">预拷入轨，脏页追赶，短窗切轨，对端起卷。迁程与页账同票可核。</p>
        <nav className="spine" aria-label="迁程站点">
          {STAGES.map((s) => (
            <button
              key={s.id}
              type="button"
              className={s.id === stage ? "active" : ""}
              onClick={() => setStage(s.id)}
            >
              {s.id}
              <span className="hint">{s.hint}</span>
            </button>
          ))}
        </nav>
      </aside>
      <main className="work">
        <div className="work-head">
          <h2>{stage}</h2>
        </div>
        {flash.text ? (
          <p className={`flash${flash.bad ? " bad" : ""}`}>{flash.text}</p>
        ) : (
          <p className="flash" />
        )}
        {panel}
      </main>
    </div>
  );
}
