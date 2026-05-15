export type StopDraft = {
  township: string;
  address: string;
  coordinates: string;
  geofence_id: number;
};

export type EndingDraft = {
  township: string;
  address: string;
  coordinates: string;
  geofence_id: number;
};

export type TaskBuilderFormState = {
  title: string;
  description: string;
  starting_point_name: string;
  starting_point_geofence_id: number;
  starting_point_address: string;
  starting_point_coordinates: string;
  vehicle_id: number;
  driver_id: number;
  scheduled_at: string;
  stops: StopDraft[];
  ending: EndingDraft;
};
