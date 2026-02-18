import axios from "axios";
import type {
  AbsentResponse,
  CheckedInResponse,
  CheckinResponse,
  LastScansResponse,
  StatsResponse
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000
});

export async function postCheckin(payload: {
  event_id: string;
  student_id: string;
  device_id?: string;
}): Promise<CheckinResponse> {
  const { data } = await api.post<CheckinResponse>("/api/checkin", payload);
  return data;
}

export async function getStats(eventId: string): Promise<StatsResponse> {
  const { data } = await api.get<StatsResponse>("/api/stats", {
    params: { event_id: eventId }
  });
  return data;
}

export async function getAbsent(eventId: string): Promise<AbsentResponse> {
  const { data } = await api.get<AbsentResponse>("/api/absent", {
    params: { event_id: eventId }
  });
  return data;
}

export async function getLastScans(eventId: string, n = 10): Promise<LastScansResponse> {
  const { data } = await api.get<LastScansResponse>("/api/last", {
    params: { event_id: eventId, n }
  });
  return data;
}

export async function getCheckedIn(eventId: string): Promise<CheckedInResponse> {
  const { data } = await api.get<CheckedInResponse>("/api/checkedin", {
    params: { event_id: eventId }
  });
  return data;
}
