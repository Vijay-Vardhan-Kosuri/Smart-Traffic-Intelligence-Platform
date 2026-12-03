import React, { useEffect, useState } from 'react';
import { Database, Upload, Sparkles, CheckCircle2, FileSpreadsheet } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { DataSourceBadge, StatusBadge, LoadingState } from '../../components/common/UIPrimitives';

export const DatasetManagementPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { addToast } = useToast();

  const [datasets, setDatasets] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [versions, setVersions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Upload state
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState('');
  const [datasetType, setDatasetType] = useState('historical_traffic');
  const [dataSourceType, setDataSourceType] = useState('PUBLIC_HISTORICAL');
  const [sourceName, setSourceName] = useState('');
  const [uploading, setUploading] = useState(false);

  // Clean/transform state
  const [dropDuplicates, setDropDuplicates] = useState(true);
  const [fillMissing, setFillMissing] = useState('median_mode');
  const [extractTime, setExtractTime] = useState(true);
  const [cleaning, setCleaning] = useState(false);

  const loadDatasets = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get('/datasets/');
      const list = res.data.results || res.data || [];
      setDatasets(list);
      if (list.length > 0 && !selected) {
        selectDataset(list[0]);
      }
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  const selectDataset = async (ds: any) => {
    setSelected(ds);
    try {
      const res = await apiClient.get(`/datasets/${ds.id}/versions/`);
      setVersions(res.data || []);
    } catch {
      setVersions([]);
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      addToast('Select a CSV or Excel file first.', 'warning');
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('name', name || file.name);
      formData.append('dataset_type', datasetType);
      formData.append('data_source_type', dataSourceType);
      formData.append('source_name', sourceName || file.name);

      const res = await apiClient.post('/datasets/upload/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      addToast(`Uploaded dataset '${res.data.name}' and computed data quality report.`, 'success');
      setFile(null);
      setName('');
      await loadDatasets();
      selectDataset(res.data);
    } catch (err) {
      addToast(extractApiError(err, 'Upload failed'), 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleClean = async () => {
    if (!selected) return;
    setCleaning(true);
    try {
      const res = await apiClient.post(`/datasets/${selected.id}/clean/`, {
        drop_duplicates: dropDuplicates,
        fill_missing: fillMissing,
        extract_time_features: extractTime,
      });
      addToast(`Created cleaned dataset version v${res.data.version_number}!`, 'success');
      await loadDatasets();
      selectDataset(selected);
    } catch (err) {
      addToast(extractApiError(err, 'Cleaning failed'), 'error');
    } finally {
      setCleaning(false);
    }
  };

  if (loading && datasets.length === 0) {
    return <LoadingState label="Loading dataset catalog & quality metrics..." />;
  }

  const latestVer = versions[0] || selected?.latest_version;
  const previewRows = latestVer?.quality_report_json?.preview_rows || [];
  const columns = latestVer?.columns_json || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Dataset Management & Quality Studio</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Upload CSV/Excel datasets, inspect missing values and duplicates, apply cleaning & feature extraction, and track dataset versions.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Upload + Catalog */}
        <div className="space-y-5">
          {hasPermission('datasets.upload') && (
            <form onSubmit={handleUpload} className="saas-card p-5 space-y-3.5">
              <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                <Upload className="w-4 h-4 text-teal-700" /> Upload Dataset (CSV / Excel)
              </h2>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Dataset Name</label>
                <input
                  className="saas-input text-xs"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., NH-16 Vijayawada Traffic Survey"
                />
              </div>
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Category</label>
                  <select
                    className="saas-input text-xs"
                    value={datasetType}
                    onChange={(e) => setDatasetType(e.target.value)}
                  >
                    <option value="historical_traffic">Historical Traffic</option>
                    <option value="vehicle_counts">Vehicle Counts</option>
                    <option value="road_networks">Road Networks</option>
                    <option value="accident_records">Accident Records</option>
                    <option value="weather_observations">Weather Observations</option>
                    <option value="traffic_incidents">Traffic Incidents</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Provenance</label>
                  <select
                    className="saas-input text-xs"
                    value={dataSourceType}
                    onChange={(e) => setDataSourceType(e.target.value)}
                  >
                    <option value="REAL_VERIFIED">Real Verified</option>
                    <option value="PUBLIC_HISTORICAL">Public Historical</option>
                    <option value="SYNTHETIC_DEMO">Synthetic Demo</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Source Reference</label>
                <input
                  className="saas-input text-xs"
                  value={sourceName}
                  onChange={(e) => setSourceName(e.target.value)}
                  placeholder="e.g., Data.gov.in / AP Traffic Police"
                />
              </div>
              <div>
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="text-xs text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100"
                />
              </div>
              <button type="submit" disabled={uploading} className="btn-primary w-full text-xs">
                {uploading ? 'Validating & Analyzing...' : 'Upload & Analyze Dataset'}
              </button>
            </form>
          )}

          <div className="saas-card p-4 space-y-2.5">
            <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              <Database className="w-4 h-4 text-teal-700" /> Registered Datasets ({datasets.length})
            </h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {datasets.map((ds) => (
                <button
                  key={ds.id}
                  onClick={() => selectDataset(ds)}
                  className={`w-full text-left p-3 rounded-lg border transition-colors ${
                    selected?.id === ds.id
                      ? 'bg-teal-50/70 border-teal-600'
                      : 'bg-[#F7F7F5] border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-gray-900 truncate">{ds.name}</span>
                    <span className="text-[11px] font-mono text-teal-800">v{ds.current_version_number}</span>
                  </div>
                  <div className="flex items-center justify-between mt-1.5">
                    <DataSourceBadge sourceType={ds.data_source_type} />
                    <span className="text-[11px] text-gray-500">
                      {ds.latest_version?.row_count ?? 0} rows
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right: Quality Report, Cleaning & Preview */}
        <div className="lg:col-span-2 space-y-5">
          {selected && latestVer && (
            <>
              <div className="saas-card p-5 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-gray-200">
                  <div>
                    <h2 className="text-base font-bold text-gray-900">{selected.name}</h2>
                    <p className="text-xs text-gray-500">
                      Source: {selected.source_name} · Coverage: {selected.geographical_coverage}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={latestVer.validation_status} />
                    <span className="px-2.5 py-1 rounded-md bg-teal-50 text-teal-800 text-xs font-bold border border-teal-200">
                      Quality {latestVer.quality_score}%
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
                    <p className="text-gray-500">Rows</p>
                    <p className="text-lg font-bold text-gray-900">{latestVer.row_count}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
                    <p className="text-gray-500">Columns</p>
                    <p className="text-lg font-bold text-gray-900">{latestVer.column_count}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
                    <p className="text-gray-500">Missing Cells</p>
                    <p className="text-lg font-bold text-amber-700">{latestVer.missing_values_count}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
                    <p className="text-gray-500">Duplicate Rows</p>
                    <p className="text-lg font-bold text-red-700">{latestVer.duplicate_rows_count}</p>
                  </div>
                </div>

                {hasPermission('datasets.upload') && (
                  <div className="p-4 rounded-xl bg-gray-50 border border-gray-200 space-y-3">
                    <h3 className="text-xs font-bold text-gray-900 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-teal-700" />
                      Data Cleaning & Feature Transformation Pipeline
                    </h3>
                    <div className="flex flex-wrap items-center gap-4 text-xs">
                      <label className="flex items-center gap-1.5">
                        <input
                          type="checkbox"
                          checked={dropDuplicates}
                          onChange={(e) => setDropDuplicates(e.target.checked)}
                        />
                        Drop Duplicate Rows
                      </label>
                      <label className="flex items-center gap-1.5">
                        <input
                          type="checkbox"
                          checked={extractTime}
                          onChange={(e) => setExtractTime(e.target.checked)}
                        />
                        Extract Time Features
                      </label>
                      <select
                        className="saas-input w-48 py-1 text-xs"
                        value={fillMissing}
                        onChange={(e) => setFillMissing(e.target.value)}
                      >
                        <option value="median_mode">Impute Missing (Median/Mode)</option>
                        <option value="drop_rows">Drop Rows with Missing</option>
                      </select>
                      <button
                        type="button"
                        onClick={handleClean}
                        disabled={cleaning}
                        className="btn-primary text-xs py-1.5 ml-auto"
                      >
                        {cleaning ? 'Processing...' : 'Run Cleaning & Create Version'}
                      </button>
                    </div>
                  </div>
                )}

                {latestVer.transformation_log_json?.length > 0 && (
                  <div className="text-xs space-y-1">
                    <p className="font-semibold text-gray-700">Transformation Log:</p>
                    {latestVer.transformation_log_json.map((act: string, i: number) => (
                      <p key={i} className="text-emerald-700 flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5" /> {act}
                      </p>
                    ))}
                  </div>
                )}
              </div>

              {/* Dataset Preview Table */}
              <div className="saas-card p-5">
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                  <FileSpreadsheet className="w-4 h-4 text-teal-700" />
                  Dataset Preview (Top {previewRows.length} rows · Version v{latestVer.version_number})
                </h3>
                <div className="overflow-x-auto max-h-72 overflow-y-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-gray-200 text-gray-500">
                        {columns.map((col: string) => (
                          <th key={col} className="py-2 pr-4 font-semibold whitespace-nowrap">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {previewRows.map((row: any, rIdx: number) => (
                        <tr key={rIdx}>
                          {columns.map((col: string) => (
                            <td key={col} className="py-1.5 pr-4 whitespace-nowrap text-gray-700">
                              {row[col]}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Version History */}
              <div className="saas-card p-5">
                <h3 className="text-sm font-bold text-gray-900 mb-3">Version History</h3>
                <div className="space-y-2 text-xs">
                  {versions.map((v) => (
                    <div
                      key={v.id}
                      className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-lg border border-gray-200 bg-[#F7F7F5]"
                    >
                      <div>
                        <span className="font-mono font-bold text-teal-800">v{v.version_number}</span>{' '}
                        · <span className="font-medium">{v.original_filename}</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <span>{v.row_count} rows</span>
                        <span>Quality: {v.quality_score}%</span>
                        <StatusBadge label={v.validation_status} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
