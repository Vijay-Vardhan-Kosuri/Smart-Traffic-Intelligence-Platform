import React, { useEffect, useState } from 'react';
import { BellRing, PlusCircle, UserCheck, CheckCircle2 } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { StatusBadge, LoadingState } from '../../components/common/UIPrimitives';
import type { Incident, LocationNode, RoadSegment } from '../../types';

export const AlertsIncidentsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { addToast } = useToast();

  const [alerts, setAlerts] = useState<any[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [locations, setLocations] = useState<LocationNode[]>([]);
  const [segments, setSegments] = useState<RoadSegment[]>([]);
  const [officers, setOfficers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Report incident form
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [incidentType, setIncidentType] = useState('congestion_bottleneck');
  const [priority, setPriority] = useState('medium');
  const [locationId, setLocationId] = useState('');
  const [segmentId, setSegmentId] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Operational update modal/inline state
  const [editingIncident, setEditingIncident] = useState<Incident | null>(null);
  const [opStatus, setOpStatus] = useState('in_progress');
  const [opNotes, setOpNotes] = useState('');
  const [assignOfficerId, setAssignOfficerId] = useState('');

  const loadAll = async () => {
    setLoading(true);
    try {
      const [alRes, incRes, locRes, segRes] = await Promise.all([
        apiClient.get('/alerts/traffic-alerts/'),
        apiClient.get('/alerts/incidents/'),
        apiClient.get('/geo/locations/'),
        apiClient.get('/geo/segments/'),
      ]);
      setAlerts(alRes.data.results || alRes.data || []);
      setIncidents(incRes.data.results || incRes.data || []);
      setLocations(locRes.data || []);
      setSegments(segRes.data || []);
      if (hasPermission('incidents.assign')) {
        const offRes = await apiClient.get('/auth/users/officers/');
        setOfficers(offRes.data || []);
      }
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const reportIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiClient.post('/alerts/incidents/', {
        title,
        description,
        incident_type: incidentType,
        priority,
        location: locationId ? Number(locationId) : null,
        road_segment: segmentId ? Number(segmentId) : null,
      });
      addToast('Road incident report submitted.', 'success');
      setTitle('');
      setDescription('');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const resolveAlert = async (id: number) => {
    try {
      await apiClient.post(`/alerts/traffic-alerts/${id}/resolve/`);
      addToast('Alert marked resolved.', 'success');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const saveOperationUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingIncident) return;
    try {
      await apiClient.post(`/alerts/incidents/${editingIncident.id}/update_status/`, {
        status: opStatus,
        operational_notes: opNotes,
      });
      if (assignOfficerId && hasPermission('incidents.assign')) {
        await apiClient.post(`/alerts/incidents/${editingIncident.id}/assign/`, {
          officer_id: Number(assignOfficerId),
          notes: opNotes,
        });
      }
      addToast(`Updated incident #${editingIncident.id}.`, 'success');
      setEditingIncident(null);
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  if (loading && incidents.length === 0) {
    return <LoadingState label="Loading alerts & operational incidents..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Traffic Alerts & Incident Operations</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Monitor corridor alerts, submit public or operational incident reports, dispatch officers, and track resolution notes.
        </p>
      </div>

      {/* Active Traffic Alerts */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
          <BellRing className="w-4 h-4 text-amber-600" /> Active Corridor Alerts ({alerts.filter((a) => a.is_active).length})
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {alerts.map((al) => (
            <div key={al.id} className="p-3.5 rounded-xl border border-gray-200 bg-[#F7F7F5] space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <StatusBadge label={al.severity} />
                <span className="text-[11px] text-gray-500">
                  {al.is_active ? 'Active' : 'Resolved'}
                </span>
              </div>
              <p className="text-xs font-bold text-gray-900">{al.title}</p>
              <p className="text-[11px] text-gray-600">{al.message}</p>
              {al.is_active && hasPermission('incidents.operate') && (
                <button
                  onClick={() => resolveAlert(al.id)}
                  className="text-[11px] text-teal-700 font-semibold hover:underline flex items-center gap-1 pt-1"
                >
                  <CheckCircle2 className="w-3 h-3" /> Resolve Alert
                </button>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Report Incident Form */}
        {hasPermission('incidents.report_public') && (
          <form onSubmit={reportIncident} className="saas-card p-5 space-y-3.5 h-fit">
            <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              <PlusCircle className="w-4 h-4 text-teal-700" /> Report Road Incident
            </h2>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Incident Title</label>
              <input
                required
                className="saas-input text-xs"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Signal malfunction at Benz Circle"
              />
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Type</label>
                <select
                  className="saas-input text-xs"
                  value={incidentType}
                  onChange={(e) => setIncidentType(e.target.value)}
                >
                  <option value="congestion_bottleneck">Congestion Bottleneck</option>
                  <option value="road_accident">Road Accident</option>
                  <option value="road_closure">Road Closure / Diversion</option>
                  <option value="signal_failure">Signal Failure</option>
                  <option value="waterlogging">Waterlogging</option>
                  <option value="breakdown">Vehicle Breakdown</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Priority</label>
                <select
                  className="saas-input text-xs"
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Location</label>
              <select
                className="saas-input text-xs"
                value={locationId}
                onChange={(e) => setLocationId(e.target.value)}
              >
                <option value="">Select Junction / Locality</option>
                {locations.map((l) => (
                  <option key={l.id} value={l.id}>{l.name}</option>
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
                <option value="">Select Corridor</option>
                {segments.map((s) => (
                  <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Description</label>
              <textarea
                required
                rows={3}
                className="saas-input text-xs"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe lane impact, severity, or obstruction..."
              />
            </div>
            <button type="submit" disabled={submitting} className="btn-primary w-full text-xs">
              {submitting ? 'Submitting...' : 'Submit Incident Report'}
            </button>
          </form>
        )}

        {/* Incidents List & Operational Update */}
        <div className="lg:col-span-2 space-y-5">
          {editingIncident && hasPermission('incidents.operate') && (
            <form onSubmit={saveOperationUpdate} className="saas-card p-5 border-teal-600 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-gray-900">
                  Update Incident #{editingIncident.id}: {editingIncident.title}
                </h3>
                <button
                  type="button"
                  onClick={() => setEditingIncident(null)}
                  className="text-xs text-gray-500"
                >
                  Cancel
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Status</label>
                  <select
                    className="saas-input text-xs"
                    value={opStatus}
                    onChange={(e) => setOpStatus(e.target.value)}
                  >
                    <option value="reported">Reported</option>
                    <option value="acknowledged">Acknowledged</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="dismissed">Dismissed</option>
                  </select>
                </div>
                {hasPermission('incidents.assign') && (
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">
                      Assign Traffic Officer
                    </label>
                    <select
                      className="saas-input text-xs"
                      value={assignOfficerId}
                      onChange={(e) => setAssignOfficerId(e.target.value)}
                    >
                      <option value="">Keep current assignment</option>
                      {officers.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.full_name} ({o.assigned_zone})
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Operational Notes</label>
                <textarea
                  rows={2}
                  className="saas-input text-xs"
                  value={opNotes}
                  onChange={(e) => setOpNotes(e.target.value)}
                />
              </div>
              <button type="submit" className="btn-primary text-xs">
                Save Operational Update
              </button>
            </form>
          )}

          <div className="saas-card p-5">
            <h2 className="text-sm font-bold text-gray-900 mb-3">
              Incident Tracking Register ({incidents.length})
            </h2>
            <div className="space-y-3">
              {incidents.map((inc) => (
                <div key={inc.id} className="p-4 rounded-xl border border-gray-200 bg-[#F7F7F5] space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-gray-500">#{inc.id}</span>
                      <span className="text-sm font-bold text-gray-900">{inc.title}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <StatusBadge label={inc.priority} />
                      <StatusBadge label={inc.status} />
                    </div>
                  </div>
                  <p className="text-xs text-gray-600">{inc.description}</p>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-gray-500 pt-1">
                    <span>
                      Location: <strong>{inc.location_name || inc.road_segment_name || 'Vijayawada'}</strong> ·
                      Reported by {inc.reported_by_name} {inc.is_public_report ? '(Citizen)' : ''}
                    </span>
                    <div className="flex items-center gap-3">
                      <span>
                        Assigned: <strong>{inc.assigned_to_name || 'Unassigned'}</strong>
                      </span>
                      {hasPermission('incidents.operate') && (
                        <button
                          onClick={() => {
                            setEditingIncident(inc);
                            setOpStatus(inc.status);
                            setOpNotes(inc.operational_notes || '');
                            setAssignOfficerId(inc.assigned_to ? String(inc.assigned_to) : '');
                          }}
                          className="btn-secondary text-[11px] py-1 px-2.5"
                        >
                          <UserCheck className="w-3 h-3" /> Update / Assign
                        </button>
                      )}
                    </div>
                  </div>
                  {inc.operational_notes && (
                    <div className="text-xs bg-white border border-gray-200 rounded-lg px-3 py-2 text-gray-700">
                      <strong>Operational Notes:</strong> {inc.operational_notes}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
