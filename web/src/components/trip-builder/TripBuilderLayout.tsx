import type { ReactNode } from "react";

type TripBuilderLayoutProps = {
  map: ReactNode;
  form: ReactNode;
};

export function TripBuilderLayout({ map, form }: TripBuilderLayoutProps) {
  return (
    <div className="trip-builder-layout">
      <div className="trip-builder-map-column">{map}</div>
      <div className="trip-builder-form-column">{form}</div>
    </div>
  );
}
