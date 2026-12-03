import React, { useEffect, useState } from 'react';
import { FileBarChart2, Download } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState } from '../../components/common/UIPrimitives';
import type { City, RoadSegment } from '../../types';

export const ReportsPage: React.FC = () => {
  const { addToast } = useToast();
  const [reports, setReports] = useState<any[]>([]);
  const [cities, setCities] = useState<City[]>([]);
  const [segments, setSegments] = useState<RoadSegment[]>([]);
  const [loading, setLoading] = useState(true);

  const [reportType, setReportType] = useState('city_traffic_summary');
  const [fileFormat, setFileFormat] = useState('pdf');
  const [cityId, setCityId] = useState('');
  const [segmentId, setSegmentId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [title, setTitle] = useState('');
  const [generating, setGenerating] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [repRes, cityRes, segRes] = await Promise.all([
        apiClient.get('/reports/'),
        apiClient.get('/geo/cities/'),
        apiClient.get('/geo/segments/'),
      ]);
      setReports(repRes.data.results || repRes.data || []);
      setCities(cityRes.data || []);
      setSegments(segRes.data || []);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const generateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const res = await apiClient.post('/reports/', {
        title: title || undefined,
        report_type: reportType,
        file_format: fileFormat,
        city_id: cityId ? Number(cityId) : undefined,
        road_segment_id: segmentId ? Number(segmentId) : undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      });
      addToast(`Generated ${fileFormat.toUpperCase()} report '${res.data.title}'.`, 'success');
      setTitle('');
      loadData();
    } catch (err) {
      addToast(extractApiError(err, 'Report generation failed'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  const downloadReport = async (rep: any) => {
    try {
      const res = await apiClient.get(`/reports/${rep.id}/download/`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${rep.report_type}.${rep.file_format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      addToast(extractApiError(err, 'Download failed'), 'error');
    }
  };

  if (loading && reports.length === 0) return <LoadingState label="Loading analytical reports..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Analytical Reports & Exports</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Generate downloadable PDF, CSV, and Excel reports across traffic, congestion, accident hotspots, and ML model evaluations.
        </p>
      </div>

      <form onSubmit={generateReport} className="saas-card p-5 grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-3 items-end">
        <div className="lg:col-span-2">
          <label className="block text-xs font-semibold text-gray-700 mb-1">Report Type</label>
          <select
            className="saas-input text-xs"
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
          >
            <option value="city_traffic_summary">City Traffic Summary</option>
            <option value="congestion_analysis">Congestion Analysis</option>
            <option value="accident_analysis">Accident Analysis</option>
            <option value="accident_hotspot">Accident Hotspot Report</option>
            <option value="high_risk_road">High-Risk Road Report</option>
            <option value="peak_hour_forecast">Peak-Hour Forecast</option>
            <option value="ml_model_performance">ML Model Performance Report</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Format</label>
          <select
            className="saas-input text-xs"
            value={fileFormat}
            onChange={(e) => setFileFormat(e.target.value)}
          >
            <option value="pdf">PDF (.pdf)</option>
            <option value="csv">CSV (.csv)</option>
            <option value="xlsx">Excel (.xlsx)</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">City</label>
          <select
            className="saas-input text-xs"
            value={cityId}
            onChange={(e) => setCityId(e.target.value)}
          >
            <option value="">Vijayawada (Primary)</option>
            {cities.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Road Segment</label>
          <select
            className="saas-input text-xs"
            value={segmentId}
            onChange={(e) => setSegmentId(e.target.value)}
          >
            <option value="">All Segments</option>
            {segments.map((s) => (
              <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
            ))}
          </select>
        </div>

        <button type="submit" disabled={generating} className="btn-primary text-xs py-2.5">
          <FileBarChart2 className="w-4 h-4" />
          {generating ? 'Generating...' : 'Generate Report'}
        </button>

        <div className="md:col-span-2">
          <label className="block text-xs font-semibold text-gray-700 mb-1">Custom Title (optional)</label>
          <input
            className="saas-input text-xs"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Vijayawada Q4 Corridor Safety Review"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">From Date</label>
          <input
            type="date"
            className="saas-input text-xs"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">To Date</label>
          <input
            type="date"
            className="saas-input text-xs"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </div>
      </form>

      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 mb-3">Generated Reports Archive ({reports.length})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">Title</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Format</th>
                <th className="py-2 pr-4">City</th>
                <th className="py-2 pr-4">Generated By</th>
                <th className="py-2 pr-4">Created</th>
                <th className="py-2 pr-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {reports.map((rep) => (
                <tr key={rep.id}>
                  <td className="py-2.5 pr-4 font-semibold text-gray-900">{rep.title}</td>
                  <td className="py-2.5 pr-4">{rep.report_type.replace(/_/g, ' ')}</td>
                  <td className="py-2.5 pr-4 font-mono uppercase">{rep.file_format}</td>
                  <td className="py-2.5 pr-4">{rep.city_name || 'Vijayawada'}</td>
                  <td className="py-2.5 pr-4">{rep.generated_by_name}</td>
                  <td className="py-2.5 pr-4 font-mono">{new Date(rep.created_at).toLocaleString()}</td>
                  <td className="py-2.5 pr-4">
                    <button onClick={() => downloadReport(rep)} className="btn-secondary text-[11px] py-1 px-2.5">
                      <Download className="w-3.5 h-3.5 text-teal-700" /> Download
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
