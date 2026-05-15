# VMS Driver Mobile

Driver and requestor mobile application for the Vehicle Management System.

## Local Web Run

After dependency changes, refresh packages:

```powershell
flutter pub get
```

For Flutter Web map testing, prefer the HTML renderer when your Flutter SDK supports the flag:

```powershell
flutter run -d chrome --web-renderer html --dart-define=API_BASE_URL=http://YOUR_BACKEND_HOST:8000
```

If your Flutter SDK no longer accepts `--web-renderer`, run without that flag. The trip map uses OpenStreetMap tiles through `flutter_map`; the planned route polyline is loaded from the backend trip assignment and the live "You" marker is updated from GPS tracking.
