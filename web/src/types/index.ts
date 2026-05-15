export type User = {
  id: number;
  employee_id?: string | null;
  full_name: string;
  department?: string | null;
  email: string;
  role: "admin" | "driver" | "requestor";
  is_active?: boolean;
};

export type Task = {
  id: number;
  title: string;
  description?: string | null;
  origin_name: string;
  origin_address?: string | null;
  destination_name: string;
  destination_address?: string | null;
  origin_latitude: number;
  origin_longitude: number;
  destination_latitude: number;
  destination_longitude: number;
  scheduled_at?: string | null;
  estimated_distance_km?: number | null;
  status: string;
  vehicle_id: number;
  driver_id: number;
  geofence_id?: number | null;
  created_by_id: number;
  stops: TaskStop[];
};

export type TaskStop = {
  id: number;
  stop_order: number;
  name: string;
  address?: string | null;
  latitude: number;
  longitude: number;
  geofence_id?: number | null;
  completed_at?: string | null;
};

export type Trip = {
  id: number;
  task_id: number;
  scheduled_at?: string | null;
  driver_name?: string | null;
  vehicle_plate?: string | null;
  started_at?: string | null;
  arrived_at?: string | null;
  completed_at?: string | null;
  start_kilo?: number | null;
  end_kilo?: number | null;
  actual_distance_km: number;
  verified_distance_km?: number | null;
  deviation_percent: number;
  status: string;
  route_polyline?: { coordinates: [number, number][]; duration_minutes?: number | null } | null;
  current_stop_order: number;
  total_stops: number;
};

export type TripStop = {
  id: number;
  stop_order: number;
  name: string;
  latitude: number;
  longitude: number;
  completed_at?: string | null;
};

export type GpsPoint = {
  latitude: number;
  longitude: number;
  speed_kph?: number | null;
  heading?: number | null;
  recorded_at: string;
};

export type TripDetail = Trip & {
  task_title: string;
  origin_name: string;
  destination_name: string;
  stops: TripStop[];
  gps_points: GpsPoint[];
  latest_location?: GpsPoint | null;
};

export type DashboardMetrics = {
  active_trips: number;
  pending_tasks: number;
  total_vehicles: number;
  unresolved_alerts: number;
};

export type DriverPerformance = {
  driver_name: string;
  total_trips: number;
  completed_trips: number;
  avg_deviation_percent: number;
};

export type MileageReportItem = {
  trip_id: number;
  task_title: string;
  driver_name: string;
  vehicle_plate: string;
  verified_distance_km: number;
};

export type LookupVehicle = {
  id: number;
  name: string;
  license_plate: string;
  model: string;
  vehicle_type: string;
  ownership?: string;
  current_kilo: number;
  brand?: string | null;
  fuel_type?: string | null;
};

export type LookupDriver = {
  id: number;
  full_name: string;
  driver_type: string;
  phone_number?: string | null;
  license_number?: string | null;
};

export type LookupGeofence = {
  id: number;
  name: string;
  latitude: number;
  longitude: number;
  township?: string | null;
  address?: string | null;
  radius_meters: number;
  is_active?: boolean;
};

export type MasterVehicle = {
  id: number;
  name: string;
  ownership: "ownship" | "external";
  vehicle_category?: "car" | "bike" | "truck" | "bus" | null;
  plate_number: string;
  current_kilo: number;
  fuel_type?: "petrol" | "diesel" | "electric" | null;
  brand?: string | null;
  model?: string | null;
  manufacture_year?: number | null;
  color?: string | null;
  is_active: boolean;
};

export type MasterDriver = {
  id: number;
  user_id: number;
  full_name: string;
  email?: string;
  driver_type: "staff" | "freelance";
  phone_number?: string | null;
  license_number?: string | null;
  is_active: boolean;
};

export type ManagedUser = {
  id: number;
  employee_id?: string | null;
  full_name: string;
  department?: string | null;
  email: string;
  role: "admin" | "driver" | "requestor";
  is_active: boolean;
  mapped_driver_id?: number | null;
  mapped_driver_name?: string | null;
  driver_type?: "staff" | "freelance" | null;
  phone_number?: string | null;
  license_number?: string | null;
};

export type VehicleRequest = {
  id: number;
  requestor_name?: string | null;
  requestor_email?: string | null;
  requester_name?: string | null;
  employee_id?: string | null;
  department?: string | null;
  approver_name?: string | null;
  purpose: string;
  origin_name: string;
  origin_address?: string | null;
  destination_name: string;
  destination_address?: string | null;
  stop_points?: string[] | null;
  requested_at: string;
  arrival_at?: string | null;
  passenger_count: number;
  activity_description?: string | null;
  requested_vehicle_type?: string | null;
  remark?: string | null;
  notes?: string | null;
  attachment_name?: string | null;
  attachment_size_bytes?: number | null;
  status: "pending" | "assigned" | "rejected";
  assigned_vehicle_name?: string | null;
  assigned_vehicle_plate?: string | null;
  assigned_driver_name?: string | null;
  assigned_driver_phone?: string | null;
  admin_note?: string | null;
};
