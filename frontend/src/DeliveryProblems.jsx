import React, { useEffect, useState } from "react";

export default function DeliveryProblems() {
  const [summary, setSummary] = useState(null);
  const [breakdowns, setBreakdowns] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // الفلاتر
  const [outcome, setOutcome] = useState("");
  const [delayBucket, setDelayBucket] = useState("");
  const [handoffStatus, setHandoffStatus] = useState("");
  const [excludeDateIssues, setExcludeDateIssues] = useState(false);

  // حالة البحث الخارجي / Investigate with AI
  const [aiQuery, setAiQuery] = useState(
    "ecommerce best practices reduce late carrier handoff delivery delays"
  );
  const [aiResults, setAiResults] = useState([]);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError("");
      try {
        const params = new URLSearchParams();
        if (outcome) params.append("outcome", outcome);
        if (delayBucket) params.append("delay_bucket", delayBucket);
        if (handoffStatus) params.append("handoff_status", handoffStatus);
        if (excludeDateIssues) params.append("exclude_date_issues", "true");

        const breakdownParams = new URLSearchParams();
        if (excludeDateIssues)
          breakdownParams.append("exclude_date_issues", "true");

        const [summaryRes, breakdownsRes] = await Promise.all([
          fetch(`/api/delivery/summary?${params.toString()}`),
          fetch(`/api/delivery/breakdowns?${breakdownParams.toString()}`),
        ]);

        if (!summaryRes.ok || !breakdownsRes.ok) {
          throw new Error("فشل تحميل بيانات التوصيل من الخادم");
        }

        const summaryData = await summaryRes.json();
        const breakdownsData = await breakdownsRes.json();

        setSummary(summaryData);
        setBreakdowns(breakdownsData);
      } catch (err) {
        setError(err.message || "حدث خطأ غير متوقع");
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [outcome, delayBucket, handoffStatus, excludeDateIssues]);

  const handleInvestigate = async (customQuery) => {
    const queryToRun = customQuery || aiQuery;
    if (!queryToRun.trim()) return;

    setAiLoading(true);
    setAiError("");
    try {
      const res = await fetch(
        `/api/delivery/web-search?q=${encodeURIComponent(queryToRun)}&max_results=5`
      );
      if (!res.ok) throw new Error("تعذر تنفيذ البحث الخارجي");
      const data = await res.json();
      if (data.error) {
        setAiError(data.error);
        setAiResults([]);
      } else {
        setAiResults(data.results || []);
      }
    } catch (err) {
      setAiError(err.message || "حدث خطأ أثناء البحث");
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div style={{ padding: "24px", maxWidth: "1200px", margin: "0 auto", fontFamily: "sans-serif" }}>
      <h2 style={{ marginBottom: "8px" }}>Delivery Problems & Logistics Analysis</h2>
      <p style={{ color: "#555", marginBottom: "20px" }}>
        تحليل معدلات التأخير، حالة تسليم الشحنات (Carrier Handoff)، وأسباب الطلبات غير المعروفة.
      </p>

      {/* شريط الفلاتر */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "12px",
          padding: "16px",
          background: "#f8fafc",
          borderRadius: "8px",
          border: "1px solid #e2e8f0",
          marginBottom: "24px",
          alignItems: "center",
        }}
      >
        <select value={outcome} onChange={(e) => setOutcome(e.target.value)} style={{ padding: "8px" }}>
          <option value="">All Outcomes</option>
          <option value="on_time">On Time</option>
          <option value="late">Late</option>
          <option value="unknown">Unknown</option>
        </select>

        <select value={delayBucket} onChange={(e) => setDelayBucket(e.target.value)} style={{ padding: "8px" }}>
          <option value="">All Delay Buckets</option>
          <option value="On time / early">On time / early</option>
          <option value="1-3 days late">1-3 days late</option>
          <option value="4-7 days late">4-7 days late</option>
          <option value="8+ days late">8+ days late</option>
        </select>

        <select value={handoffStatus} onChange={(e) => setHandoffStatus(e.target.value)} style={{ padding: "8px" }}>
          <option value="">All Handoff Statuses</option>
          <option value="on_time">Handoff On Time</option>
          <option value="late">Handoff Late</option>
          <option value="unknown">Handoff Unknown</option>
        </select>

        <label style={{ display: "flex", alignItems: "center", gap: "6px", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={excludeDateIssues}
            onChange={(e) => setExcludeDateIssues(e.target.checked)}
          />
          Exclude Date Issues
        </label>

        <button
          onClick={() => {
            setOutcome("");
            setDelayBucket("");
            setHandoffStatus("");
            setExcludeDateIssues(false);
          }}
          style={{ padding: "8px 12px", cursor: "pointer" }}
        >
          Reset Filters
        </button>
      </div>

      {error && (
        <div style={{ padding: "12px", background: "#fee2e2", color: "#b91c1c", borderRadius: "6px", marginBottom: "16px" }}>
          {error}
        </div>
      )}

      {loading ? (
        <p>Loading delivery metrics...</p>
      ) : (
        summary && (
          <>
            {/* بطاقات المؤشرات الرئيسية KPIs */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                gap: "16px",
                marginBottom: "28px",
              }}
            >
              <div style={cardStyle}>
                <div style={labelStyle}>Total Orders</div>
                <div style={valueStyle}>{summary.total_orders?.toLocaleString()}</div>
              </div>

              <div style={cardStyle}>
                <div style={labelStyle}>Known Outcome Orders</div>
                <div style={valueStyle}>{summary.known_orders?.toLocaleString()}</div>
              </div>

              <div style={cardStyle}>
                <div style={labelStyle}>Late Orders</div>
                <div style={{ ...valueStyle, color: "#dc2626" }}>
                  {summary.late_orders?.toLocaleString()}
                </div>
              </div>

              <div style={cardStyle}>
                <div style={labelStyle}>Late Rate (Known Denominator)</div>
                <div style={{ ...valueStyle, color: "#dc2626" }}>
                  {summary.late_rate !== null ? `${(summary.late_rate * 100).toFixed(2)}%` : "N/A"}
                </div>
              </div>

              <div style={cardStyle}>
                <div style={labelStyle}>Unknown Outcome Orders</div>
                <div style={valueStyle}>{summary.unknown_orders?.toLocaleString()}</div>
              </div>

              <div style={cardStyle}>
                <div style={labelStyle}>Avg Days to Deliver</div>
                <div style={valueStyle}>
                  {summary.avg_days_to_deliver !== null ? `${summary.avg_days_to_deliver} days` : "N/A"}
                </div>
              </div>
            </div>

            {/* جداول التوزيعات */}
            {breakdowns && (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "20px", marginBottom: "32px" }}>
                <div style={cardStyle}>
                  <h3 style={{ marginTop: 0 }}>Delay Buckets (Known Orders)</h3>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                        <th style={{ padding: "8px" }}>Bucket</th>
                        <th style={{ padding: "8px" }}>Orders</th>
                      </tr>
                    </thead>
                    <tbody>
                      {breakdowns.delay_buckets?.map((item, idx) => (
                        <tr key={idx} style={{ borderBottom: "1px solid #f1f5f9" }}>
                          <td style={{ padding: "8px" }}>{item.bucket}</td>
                          <td style={{ padding: "8px" }}>{item.orders?.toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div style={cardStyle}>
                  <h3 style={{ marginTop: 0 }}>Late Rate by Carrier Handoff</h3>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                        <th style={{ padding: "8px" }}>Handoff Status</th>
                        <th style={{ padding: "8px" }}>Known Orders</th>
                        <th style={{ padding: "8px" }}>Late Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {breakdowns.late_by_handoff?.map((item, idx) => (
                        <tr key={idx} style={{ borderBottom: "1px solid #f1f5f9" }}>
                          <td style={{ padding: "8px" }}>{item.handoff_status}</td>
                          <td style={{ padding: "8px" }}>{item.known_orders?.toLocaleString()}</td>
                          <td style={{ padding: "8px", fontWeight: "bold" }}>
                            {item.late_rate !== null ? `${(item.late_rate * 100).toFixed(2)}%` : "N/A"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )
      )}

      {/* قسم التحقيق بالذكاء الاصطناعي والبحث الخارجي */}
      <div
        style={{
          padding: "20px",
          background: "#f0f9ff",
          borderRadius: "8px",
          border: "1px solid #bae6fd",
        }}
      >
        <h3 style={{ marginTop: 0 }}>Investigate with AI & External Benchmarks</h3>
        <p style={{ color: "#334155", fontSize: "14px" }}>
          ابحثي عن أفضل الممارسات اللوجستية وحلول تأخير التسليم مع روابط مصادر خارجية موثقة.
        </p>

        <div style={{ display: "flex", gap: "8px", marginBottom: "12px", flexWrap: "wrap" }}>
          <input
            type="text"
            value={aiQuery}
            onChange={(e) => setAiQuery(e.target.value)}
            placeholder="اكتبي سؤال التحقيق..."
            style={{ flex: 1, minWidth: "260px", padding: "10px", borderRadius: "6px", border: "1px solid #cbd5e1" }}
          />
          <button
            onClick={() => handleInvestigate()}
            disabled={aiLoading}
            style={{
              padding: "10px 18px",
              background: "#0284c7",
              color: "#fff",
              border: "none",
              borderRadius: "6px",
              cursor: "pointer",
            }}
          >
            {aiLoading ? "Investigating..." : "Investigate with AI"}
          </button>
        </div>

        {/* أزرار أسئلة سريعة */}
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "16px" }}>
          <button
            type="button"
            onClick={() => {
              const q = "how to reduce seller carrier handoff delays in ecommerce";
              setAiQuery(q);
              handleInvestigate(q);
            }}
            style={chipStyle}
          >
            Why do late handoffs cause severe delivery delays?
          </button>
          <button
            type="button"
            onClick={() => {
              const q = "ecommerce last mile delivery delay mitigation strategies";
              setAiQuery(q);
              handleInvestigate(q);
            }}
            style={chipStyle}
          >
            How to reduce 8+ days late deliveries?
          </button>
        </div>

        {aiError && <p style={{ color: "#b91c1c" }}>{aiError}</p>}

        {aiResults.length > 0 && (
          <div>
            <h4>External Sources & References:</h4>
            <ul style={{ paddingLeft: "20px" }}>
              {aiResults.map((r, i) => (
                <li key={i} style={{ marginBottom: "8px" }}>
                  <a href={r.url} target="_blank" rel="noreferrer" style={{ color: "#0369a1", fontWeight: "500" }}>
                    {r.title}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

const cardStyle = {
  background: "#ffffff",
  padding: "16px",
  borderRadius: "8px",
  border: "1px solid #e2e8f0",
  boxShadow: "0 1px 2px rgba(0,0,0,0.04)",
};

const labelStyle = {
  fontSize: "13px",
  color: "#64748b",
  marginBottom: "6px",
};

const valueStyle = {
  fontSize: "24px",
  fontWeight: "bold",
  color: "#0f172a",
};

const chipStyle = {
  padding: "6px 12px",
  fontSize: "12px",
  background: "#e0f2fe",
  color: "#0369a1",
  border: "1px solid #7dd3fc",
  borderRadius: "16px",
  cursor: "pointer",
};