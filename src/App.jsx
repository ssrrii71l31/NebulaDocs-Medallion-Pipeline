import React, { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import {
  ShieldCheck,
  Database,
  AlertTriangle,
  UploadCloud,
  RefreshCw,
  Search,
  Cloud,
  Layers,
  ArrowRight,
  Sparkles,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

const API_BASE = 'http://127.0.0.1:8000';

export default function App() {
  const [stats, setStats] = useState(null);
  const [goldData, setGoldData] = useState({
    age_distribution: [],
    failure_reasons: [],
    quality_score: 0,
  });
  const [cleanData, setCleanData] = useState([]);
  const [quarantineData, setQuarantineData] = useState([]);
  const [activeTab, setActiveTab] = useState('clean');
  const [searchQuery, setSearchQuery] = useState('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const fetchAllData = useCallback(async () => {
    try {
      const [statsRes, goldRes, cleanRes, quarRes] = await Promise.all([
        fetch(`${API_BASE}/api/stats`),
        fetch(`${API_BASE}/api/gold-analytics`),
        fetch(`${API_BASE}/api/clean-data`),
        fetch(`${API_BASE}/api/quarantine`),
      ]);

      if (!statsRes.ok) throw new Error('Backend not reachable');

      const [sData, gData, cData, qData] = await Promise.all([
        statsRes.json(),
        goldRes.json(),
        cleanRes.json(),
        quarRes.json(),
      ]);

      setStats(sData);
      setGoldData(gData);
      setCleanData(Array.isArray(cData) ? cData : []);
      setQuarantineData(Array.isArray(qData) ? qData : []);
      setError('');
    } catch (err) {
      setError('Cannot connect to FastAPI backend at http://127.0.0.1:8000. Run uvicorn in terminal.');
    }
  }, []);

  useEffect(() => {
    fetchAllData();
  }, [fetchAllData]);

  const handleFileUpload = async (file) => {
    if (!file || !file.name.endsWith('.csv')) {
      setError('Please upload a valid .csv file.');
      return;
    }
    setUploading(true);
    setError('');
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch(`${API_BASE}/api/upload-and-run`, {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) throw new Error('Pipeline run failed');
      await fetchAllData();
    } catch (err) {
      setError('File upload failed. Check FastAPI terminal.');
    } finally {
      setUploading(false);
    }
  };

  const pieData = [
    { name: 'Silver Clean', value: stats?.clean_rows || 0, color: '#10B981' },
    { name: 'Quarantined', value: stats?.quarantined_rows || 0, color: '#F97316' },
  ];

  const currentRows = activeTab === 'clean' ? cleanData : quarantineData;
  const filteredRows = currentRows.filter((row) =>
    Object.values(row).some((val) =>
      String(val).toLowerCase().includes(searchQuery.toLowerCase())
    )
  );

  return (
    <div className="min-h-screen bg-[#050A08] text-emerald-50 font-sans selection:bg-emerald-500 selection:text-black">
      {/* Top Navbar */}
      <header className="border-b border-emerald-900/50 bg-[#08120E]/90 backdrop-blur-md sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-400 to-lime-400 flex items-center justify-center text-black font-bold shadow-lg shadow-emerald-500/20">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight text-white">NebulaDocs</h1>
                <span className="text-[10px] font-bold uppercase tracking-widest px-2 py-0.5 rounded-full bg-emerald-500/20 text-lime-300 border border-emerald-500/40">
                  Medallion Edition
                </span>
              </div>
              <p className="text-xs text-emerald-400/70">Zero-Gravity Cloud Data Engineering & PII Scrubber</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-950/80 border border-emerald-500/40 text-xs font-medium text-lime-300">
              <Cloud className="w-3.5 h-3.5 text-emerald-400 animate-pulse" />
              <span>{stats?.cloud_sync === 'BigQuery Connected' ? 'Google BigQuery Cloud Synced' : 'Local DuckDB Mode'}</span>
            </div>

            <button
              onClick={fetchAllData}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 text-xs font-semibold text-emerald-300 transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Sync
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        {error && (
          <div className="p-4 rounded-xl bg-orange-950/60 border border-orange-500/50 text-orange-200 text-sm flex items-center justify-between">
            <span>{error}</span>
            <button onClick={() => setError('')} className="text-xs underline">Dismiss</button>
          </div>
        )}

        {/* Medallion Architecture Flow Banner */}
        <section className="p-5 rounded-2xl bg-[#0C1612] border border-emerald-800/50">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-lime-400 mb-4">
            <Layers className="w-4 h-4" />
            <span>Enterprise Medallion Architecture Flow</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-5 items-center gap-3">
            <div className="p-3.5 rounded-xl bg-amber-950/30 border border-amber-600/40">
              <div className="text-xs font-bold text-amber-400">BRONZE LAYER</div>
              <div className="text-sm font-semibold text-white mt-0.5">Raw Dirty Ingestion</div>
              <div className="text-[11px] text-amber-200/60 mt-1">bronze_raw_customers</div>
            </div>

            <div className="hidden md:flex justify-center text-emerald-500">
              <ArrowRight className="w-5 h-5" />
            </div>

            <div className="p-3.5 rounded-xl bg-emerald-950/40 border border-emerald-500/40">
              <div className="text-xs font-bold text-emerald-400">SILVER LAYER</div>
              <div className="text-sm font-semibold text-white mt-0.5">PII Masked & Validated</div>
              <div className="text-[11px] text-emerald-200/60 mt-1">silver_clean_customers</div>
            </div>

            <div className="hidden md:flex justify-center text-lime-400">
              <ArrowRight className="w-5 h-5" />
            </div>

            <div className="p-3.5 rounded-xl bg-lime-950/30 border border-lime-400/50">
              <div className="text-xs font-bold text-lime-300">GOLD LAYER</div>
              <div className="text-sm font-semibold text-white mt-0.5">BI & Quality Analytics</div>
              <div className="text-[11px] text-lime-200/60 mt-1">gold_age_distribution</div>
            </div>
          </div>
        </section>

        {/* Zero-Gravity Floating Telemetry Cards */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <motion.div
            animate={{ y: [0, -6, 0] }}
            transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
            className="p-6 rounded-2xl bg-[#0C1612] border border-emerald-800/60 shadow-xl"
          >
            <div className="flex items-center justify-between text-xs font-semibold text-emerald-400/80 uppercase">
              <span>Bronze Total Records</span>
              <Database className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="mt-3 flex items-baseline gap-3">
              <span className="text-4xl font-extrabold text-white">{stats?.total_rows ?? 0}</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">100% Ingested</span>
            </div>
            <div className="mt-4 pt-3 border-t border-emerald-900/50 text-xs text-emerald-400/60 flex justify-between">
              <span>Warehouse</span>
              <span className="font-mono text-emerald-300">DuckDB + BigQuery</span>
            </div>
          </motion.div>

          <motion.div
            animate={{ y: [0, -8, 0] }}
            transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut', delay: 0.3 }}
            className="p-6 rounded-2xl bg-[#0C1612] border border-lime-500/40 shadow-xl"
          >
            <div className="flex items-center justify-between text-xs font-semibold text-lime-300 uppercase">
              <span>Silver Masked Rows</span>
              <ShieldCheck className="w-4 h-4 text-lime-400" />
            </div>
            <div className="mt-3 flex items-baseline gap-3">
              <span className="text-4xl font-extrabold text-lime-300">{stats?.clean_rows ?? 0}</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-lime-400/20 text-lime-300">
                {goldData.quality_score}% Health Score
              </span>
            </div>
            <div className="mt-4 pt-3 border-t border-emerald-900/50 text-xs text-emerald-400/60 flex justify-between">
              <span>PII Engine</span>
              <span className="font-mono text-lime-300">Presidio + Aadhaar Regex</span>
            </div>
          </motion.div>

          <motion.div
            animate={{ y: [0, -6, 0] }}
            transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut', delay: 0.6 }}
            className="p-6 rounded-2xl bg-[#0C1612] border border-orange-500/40 shadow-xl"
          >
            <div className="flex items-center justify-between text-xs font-semibold text-orange-300 uppercase">
              <span>Quarantined Rows</span>
              <AlertTriangle className="w-4 h-4 text-orange-400" />
            </div>
            <div className="mt-3 flex items-baseline gap-3">
              <span className="text-4xl font-extrabold text-orange-400">{stats?.quarantined_rows ?? 0}</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-orange-500/20 text-orange-300">Isolated</span>
            </div>
            <div className="mt-4 pt-3 border-t border-emerald-900/50 text-xs text-emerald-400/60 flex justify-between">
              <span>Isolation Table</span>
              <span className="font-mono text-orange-300">quarantined_customers</span>
            </div>
          </motion.div>
        </section>

        {/* Gold Layer Interactive Charts */}
        <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="p-6 rounded-2xl bg-[#0C1612] border border-emerald-800/60">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-lime-400" />
                  Gold Layer: Customer Age Demographics
                </h2>
                <p className="text-xs text-emerald-400/70">Aggregated from silver_clean_customers</p>
              </div>
            </div>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={goldData.age_distribution}>
                  <XAxis dataKey="age_group" stroke="#6EE7B7" fontSize={12} />
                  <YAxis stroke="#6EE7B7" fontSize={12} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#08120E', borderColor: '#10B981', color: '#fff' }}
                  />
                  <Bar dataKey="customer_count" fill="#84CC16" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="p-6 rounded-2xl bg-[#0C1612] border border-emerald-800/60">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-white">Data Quality Split (Silver vs Quarantine)</h2>
                <p className="text-xs text-emerald-400/70">Overall Pipeline Health: {goldData.quality_score}%</p>
              </div>
            </div>
            <div className="h-60 flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={4}
                  >
                    {pieData.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#08120E', borderColor: '#10B981', color: '#fff' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>

        {/* CSV Upload Dropzone */}
        <section
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (e.dataTransfer.files[0]) handleFileUpload(e.dataTransfer.files[0]);
          }}
          className="p-8 rounded-2xl border-2 border-dashed border-emerald-700/70 bg-[#08120E]/80 hover:border-lime-400 transition text-center"
        >
          <UploadCloud className="w-10 h-10 text-lime-400 mx-auto mb-2" />
          <p className="text-sm font-semibold text-white">
            {uploading ? 'Running Medallion ETL, Presidio PII Masking & BigQuery Sync...' : 'Drop raw customer CSV here, or '}
            {!uploading && (
              <label className="text-lime-400 underline cursor-pointer">
                browse
                <input
                  type="file"
                  accept=".csv"
                  className="hidden"
                  onChange={(e) => e.target.files[0] && handleFileUpload(e.target.files[0])}
                />
              </label>
            )}
          </p>
          <p className="text-xs text-emerald-400/60 mt-1">
            Triggers Bronze → Silver → Gold pipeline + BigQuery Cloud Warehouse sync
          </p>
        </section>

        {/* Data Explorer Tabs & Table */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2 p-1 rounded-xl bg-[#0C1612] border border-emerald-800/60">
              <button
                onClick={() => setActiveTab('clean')}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition ${activeTab === 'clean'
                  ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-black'
                  : 'text-emerald-300 hover:text-white'
                  }`}
              >
                <CheckCircle2 className="w-4 h-4" />
                Silver Masked Data ({cleanData.length})
              </button>
              <button
                onClick={() => setActiveTab('quarantine')}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition ${activeTab === 'quarantine'
                  ? 'bg-orange-500 text-black'
                  : 'text-orange-300 hover:text-white'
                  }`}
              >
                <XCircle className="w-4 h-4" />
                Rejected Quarantine ({quarantineData.length})
              </button>
            </div>

            <div className="relative w-full sm:w-72">
              <Search className="w-4 h-4 text-emerald-500 absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Search across columns..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-2 rounded-xl bg-[#0C1612] border border-emerald-800/60 text-xs text-white placeholder-emerald-500/60 focus:outline-none focus:border-lime-400"
              />
            </div>
          </div>

          <div className="overflow-x-auto rounded-2xl border border-emerald-800/60 bg-[#0C1612]">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-emerald-800/60 text-[11px] uppercase tracking-wider text-emerald-400 bg-[#08120E]">
                  <th className="py-3 px-4">Customer ID</th>
                  <th className="py-3 px-4">Full Name</th>
                  <th className="py-3 px-4">Email</th>
                  <th className="py-3 px-4">Phone</th>
                  <th className="py-3 px-4">Aadhaar</th>
                  <th className="py-3 px-4">Age</th>
                  {activeTab === 'quarantine' && <th className="py-3 px-4">Failure Reason</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-emerald-900/40 text-xs">
                {filteredRows.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-emerald-500/70">
                      No records found.
                    </td>
                  </tr>
                ) : (
                  filteredRows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-emerald-950/30 transition">
                      <td className="py-3 px-4 font-mono text-emerald-300">{row.customer_id || 'NULL'}</td>
                      <td className="py-3 px-4 font-medium text-white">{row.full_name}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-mono text-[11px]">
                          {row.email}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-mono text-[11px]">
                          {row.phone}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-lime-400/15 text-lime-300 font-mono text-[11px]">
                          {row.aadhaar_number}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-emerald-200">{row.age}</td>
                      {activeTab === 'quarantine' && (
                        <td className="py-3 px-4">
                          <span className="px-2 py-0.5 rounded bg-orange-500/20 text-orange-300 font-semibold text-[11px]">
                            {row.failure_reason}
                          </span>
                        </td>
                      )}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}