export type CheckinStatus = "checked_in" | "already_checked_in" | "invalid_unknown";

export interface CheckinResponse {
  status: CheckinStatus;
  event_id: string;
  student_id: string;
  timestamp: string | null;
  message?: string | null;
}

export interface StatsResponse {
  event_id: string;
  total_checked_in: number;
  total_roster: number;
  absent_count: number;
}

export interface AbsentResponse {
  event_id: string;
  absent_students: Array<{ student_id: string; name?: string | null }>;
  message?: string | null;
}

export interface LastScansResponse {
  event_id: string;
  scans: Array<{
    student_id: string;
    status: string;
    timestamp: string | null;
    device_id?: string | null;
  }>;
}

export interface CheckedInResponse {
  event_id: string;
  checked_in_students: Array<{
    student_id: string;
    name?: string | null;
    timestamp: string | null;
  }>;
}
