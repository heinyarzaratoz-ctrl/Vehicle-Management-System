import { useEffect, useState } from "react";

import api from "../api/client";
import type { DriverPerformance, MileageReportItem } from "../types";

export function ReportsPage() {
  const [drivers, setDrivers] = useState<DriverPerformance[]>([]);
  const [mileage, setMileage] = useState<MileageReportItem[]>([]);

  useEffect(() => {
    async function load() {
      const [driversResponse, mileageResponse] = await Promise.all([
        api.get("/api/reports/driver-performance"),
        api.get("/api/reports/mileage")
      ]);
      setDrivers(driversResponse.data);
      setMileage(mileageResponse.data);
    }
    void load();
  }, []);

  return (
    <div className="two-column">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Performance</p>
            <h2>Driver performance</h2>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Driver</th>
                <th>Total trips</th>
                <th>Completed</th>
                <th>Avg deviation</th>
              </tr>
            </thead>
            <tbody>
              {drivers.map((driver) => (
                <tr key={driver.driver_name}>
                  <td>{driver.driver_name}</td>
                  <td>{driver.total_trips}</td>
                  <td>{driver.completed_trips}</td>
                  <td>{driver.avg_deviation_percent.toFixed(2)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Mileage</p>
            <h2>Verified distance export</h2>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Trip</th>
                <th>Task</th>
                <th>Driver</th>
                <th>Vehicle</th>
                <th>Verified km</th>
              </tr>
            </thead>
            <tbody>
              {mileage.map((item) => (
                <tr key={item.trip_id}>
                  <td>#{item.trip_id}</td>
                  <td>{item.task_title}</td>
                  <td>{item.driver_name}</td>
                  <td>{item.vehicle_plate}</td>
                  <td>{item.verified_distance_km.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
