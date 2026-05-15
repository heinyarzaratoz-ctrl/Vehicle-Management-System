import type { FormEvent } from "react";

import type { LookupDriver, LookupGeofence, LookupVehicle } from "../../types";
import type { StopDraft, TaskBuilderFormState } from "./types";

type TripFormComponentProps = {
  form: TaskBuilderFormState;
  vehicles: LookupVehicle[];
  drivers: LookupDriver[];
  geofences: LookupGeofence[];
  townshipOptions: string[];
  isSubmitting: boolean;
  submitError: string;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onFormChange: (next: TaskBuilderFormState) => void;
  onAddStop: () => void;
  onRemoveStop: (index: number) => void;
  submitLabel?: string;
  showCancel?: boolean;
  onCancelEdit?: () => void;
};

function geofencesForTownship(geofences: LookupGeofence[], township: string) {
  return geofences.filter((geofence) => (geofence.township || "").trim() === township.trim());
}

function geofenceForSelection(geofences: LookupGeofence[], geofenceId: number) {
  return geofences.find((geofence) => geofence.id === geofenceId);
}

export function TripFormComponent({
  form,
  vehicles,
  drivers,
  geofences,
  townshipOptions,
  isSubmitting,
  submitError,
  onSubmit,
  onFormChange,
  onAddStop,
  onRemoveStop,
  submitLabel = "Create task",
  showCancel = false,
  onCancelEdit,
}: TripFormComponentProps) {
  function updateStop(index: number, nextStop: Partial<StopDraft>) {
    onFormChange({
      ...form,
      stops: form.stops.map((stop, stopIndex) => (stopIndex === index ? { ...stop, ...nextStop } : stop)),
    });
  }

  const startingTownshipGeofences = geofencesForTownship(geofences, form.starting_point_name);

  return (
    <section className="panel trip-form-card">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Assignment</p>
          <h2>Trip form</h2>
          <p>Keep the assignment details tight and define the route flow in one place.</p>
        </div>
      </div>

      <form className="trip-form-stack" onSubmit={onSubmit}>
        <div className="trip-form-section">
          <h3>Task details</h3>
          <div className="form-grid compact-form-grid">
            <label className="field">
              <span>Task Title</span>
              <input value={form.title} onChange={(event) => onFormChange({ ...form, title: event.target.value })} />
            </label>
            <label className="field">
              <span>Description</span>
              <input value={form.description} onChange={(event) => onFormChange({ ...form, description: event.target.value })} />
            </label>
            <label className="field">
              <span>Vehicle</span>
              <select value={form.vehicle_id} onChange={(event) => onFormChange({ ...form, vehicle_id: Number(event.target.value) })}>
                <option value={0}>Select vehicle</option>
                {vehicles.map((vehicle) => (
                  <option key={vehicle.id} value={vehicle.id}>
                    {vehicle.name} ({vehicle.license_plate})
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Driver</span>
              <select value={form.driver_id} onChange={(event) => onFormChange({ ...form, driver_id: Number(event.target.value) })}>
                <option value={0}>Select driver</option>
                {drivers.map((driver) => (
                  <option key={driver.id} value={driver.id}>
                    {driver.full_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="field field-span-2">
              <span>Scheduled Time</span>
              <input type="datetime-local" value={form.scheduled_at} onChange={(event) => onFormChange({ ...form, scheduled_at: event.target.value })} />
            </label>
          </div>
        </div>

        <div className="trip-form-section">
          <div className="trip-form-section-header">
            <div>
              <h3>Route page</h3>
              <p>Set the starting point, intermediate stop points, and the ending point in one route editor.</p>
            </div>
            <button type="button" onClick={onAddStop}>
              Add stop
            </button>
          </div>

          <div className="trip-form-stack">
            <div className="panel inset-panel">
              <div className="panel-header">
                <strong>Starting point</strong>
              </div>
              <div className="form-grid compact-form-grid">
                <label className="field">
                  <span>Township</span>
                  <select
                    value={form.starting_point_name}
                    onChange={(event) => {
                      const township = event.target.value;
                      const townshipGeofences = geofencesForTownship(geofences, township);
                      const currentGeofenceStillValid = townshipGeofences.some((geofence) => geofence.id === form.starting_point_geofence_id);
                      onFormChange({
                        ...form,
                        starting_point_name: township,
                        starting_point_geofence_id: currentGeofenceStillValid ? form.starting_point_geofence_id : 0,
                      });
                    }}
                  >
                    <option value="">Select township</option>
                    {townshipOptions.map((township) => (
                      <option key={township} value={township}>
                        {township}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Geofence</span>
                  <select
                    value={form.starting_point_geofence_id}
                    onChange={(event) => {
                      const geofenceId = Number(event.target.value);
                      const geofence = geofenceForSelection(geofences, geofenceId);
                      onFormChange({
                        ...form,
                        starting_point_geofence_id: geofenceId,
                        starting_point_name: geofence?.township || form.starting_point_name,
                        starting_point_address: geofence?.address || form.starting_point_address,
                        starting_point_coordinates: geofence ? `${geofence.latitude}, ${geofence.longitude}` : form.starting_point_coordinates,
                      });
                    }}
                  >
                    <option value={0}>Optional geofence</option>
                    {startingTownshipGeofences.map((geofence) => (
                      <option key={geofence.id} value={geofence.id}>
                        {geofence.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field field-span-2">
                  <span>Address</span>
                  <input value={form.starting_point_address} onChange={(event) => onFormChange({ ...form, starting_point_address: event.target.value })} />
                </label>
                <label className="field field-span-2">
                  <span>Coordinates</span>
                  <input
                    value={form.starting_point_coordinates}
                    onChange={(event) => onFormChange({ ...form, starting_point_coordinates: event.target.value })}
                    placeholder="16.8795069826293, 96.13780546541321"
                  />
                </label>
              </div>
            </div>

            {form.stops.map((stop, index) => (
              <div key={index} className="panel inset-panel">
                <div className="panel-header">
                  <strong>Stop Point {index + 1}</strong>
                  {form.stops.length > 1 ? (
                    <button type="button" className="ghost-button" onClick={() => onRemoveStop(index)}>
                      Remove
                    </button>
                  ) : null}
                </div>
                <div className="form-grid compact-form-grid">
                  <label className="field">
                    <span>Township</span>
                    <select
                      value={stop.township}
                      onChange={(event) => {
                        const township = event.target.value;
                        const townshipGeofences = geofencesForTownship(geofences, township);
                        const currentGeofenceStillValid = townshipGeofences.some((geofence) => geofence.id === stop.geofence_id);
                        updateStop(index, {
                          township,
                          geofence_id: currentGeofenceStillValid ? stop.geofence_id : 0,
                        });
                      }}
                    >
                      <option value="">Select township</option>
                      {townshipOptions.map((township) => (
                        <option key={township} value={township}>
                          {township}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="field">
                    <span>Geofence</span>
                    <select
                      value={stop.geofence_id}
                      onChange={(event) => {
                        const geofenceId = Number(event.target.value);
                        const geofence = geofenceForSelection(geofences, geofenceId);
                        updateStop(index, {
                          geofence_id: geofenceId,
                          township: geofence?.township || stop.township,
                          address: geofence?.address || stop.address,
                          coordinates: geofence ? `${geofence.latitude}, ${geofence.longitude}` : stop.coordinates,
                        });
                      }}
                    >
                      <option value={0}>Optional geofence</option>
                      {geofencesForTownship(geofences, stop.township).map((geofence) => (
                        <option key={geofence.id} value={geofence.id}>
                          {geofence.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="field field-span-2">
                    <span>Address</span>
                    <input value={stop.address} onChange={(event) => updateStop(index, { address: event.target.value })} />
                  </label>
                  <label className="field field-span-2">
                    <span>Coordinates</span>
                    <input
                      value={stop.coordinates}
                      onChange={(event) => updateStop(index, { coordinates: event.target.value })}
                      placeholder="16.8795069826293, 96.13780546541321"
                    />
                  </label>
                </div>
              </div>
            ))}

            <div className="panel inset-panel">
              <div className="panel-header">
                <strong>Ending point</strong>
              </div>
              <div className="form-grid compact-form-grid">
                <label className="field">
                  <span>Township</span>
                  <select
                    value={form.ending.township}
                    onChange={(event) => {
                      const township = event.target.value;
                      const townshipGeofences = geofencesForTownship(geofences, township);
                      const currentGeofenceStillValid = townshipGeofences.some((geofence) => geofence.id === form.ending.geofence_id);
                      onFormChange({
                        ...form,
                        ending: {
                          ...form.ending,
                          township,
                          geofence_id: currentGeofenceStillValid ? form.ending.geofence_id : 0,
                        },
                      });
                    }}
                  >
                    <option value="">Select township</option>
                    {townshipOptions.map((township) => (
                      <option key={township} value={township}>
                        {township}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Geofence</span>
                  <select
                    value={form.ending.geofence_id}
                    onChange={(event) => {
                      const geofenceId = Number(event.target.value);
                      const geofence = geofenceForSelection(geofences, geofenceId);
                      onFormChange({
                        ...form,
                        ending: {
                          ...form.ending,
                          geofence_id: geofenceId,
                          township: geofence?.township || form.ending.township,
                          address: geofence?.address || form.ending.address,
                          coordinates: geofence ? `${geofence.latitude}, ${geofence.longitude}` : form.ending.coordinates,
                        },
                      });
                    }}
                  >
                    <option value={0}>Optional geofence</option>
                    {geofencesForTownship(geofences, form.ending.township).map((geofence) => (
                      <option key={geofence.id} value={geofence.id}>
                        {geofence.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field field-span-2">
                  <span>Address</span>
                  <input
                    value={form.ending.address}
                    onChange={(event) =>
                      onFormChange({
                        ...form,
                        ending: {
                          ...form.ending,
                          address: event.target.value,
                        },
                      })
                    }
                  />
                </label>
                <label className="field field-span-2">
                  <span>Coordinates</span>
                  <input
                    value={form.ending.coordinates}
                    onChange={(event) =>
                      onFormChange({
                        ...form,
                        ending: {
                          ...form.ending,
                          coordinates: event.target.value,
                        },
                      })
                    }
                    placeholder="16.8795069826293, 96.13780546541321"
                  />
                </label>
              </div>
            </div>
          </div>
        </div>

        {submitError ? <p className="error-text">{submitError}</p> : null}

        <div className="field action-field">
          <span>Action</span>
          <div className="inline-actions">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving..." : submitLabel}
            </button>
            {showCancel ? (
              <button type="button" className="ghost-button" onClick={onCancelEdit}>
                Cancel edit
              </button>
            ) : null}
          </div>
        </div>
      </form>
    </section>
  );
}
