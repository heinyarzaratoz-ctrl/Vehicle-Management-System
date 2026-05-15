import "dart:async";

import "package:flutter/foundation.dart";
import "package:geolocator/geolocator.dart";
import "package:geolocator_android/geolocator_android.dart";

import "api_service.dart";
import "gps_queue_service.dart";

class TrackingService {
  TrackingService(
    this._apiService,
    this._queueService, {
    this.onPositionChanged,
  });

  final ApiService _apiService;
  final GpsQueueService _queueService;
  void Function(Position position)? onPositionChanged;
  StreamSubscription<Position>? _subscription;
  Position? latestPosition;

  Future<void> start(int tripId) async {
    final permission = await Geolocator.requestPermission();
    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
      throw Exception("Location permission denied");
    }

    _subscription?.cancel();
    latestPosition = kIsWeb ? null : await Geolocator.getLastKnownPosition();
    unawaited(_primeLatestPosition());
    _subscription = Geolocator.getPositionStream(
      locationSettings: _liveTrackingSettings(),
    ).listen((position) async {
      latestPosition = position;
      onPositionChanged?.call(position);
      final payload = {
        "trip_id": tripId,
        "latitude": position.latitude,
        "longitude": position.longitude,
        "speed_kph": position.speed * 3.6,
        "heading": position.heading,
        "odometer_km": null,
        "recorded_at": DateTime.now().toUtc().toIso8601String(),
      };

      try {
        await _apiService.uploadGps(tripId, payload);
        await _queueService.flush(_apiService);
      } catch (_) {
        await _queueService.enqueue(payload);
      }
    });
  }

  LocationSettings _liveTrackingSettings() {
    if (defaultTargetPlatform == TargetPlatform.android) {
      return AndroidSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 0,
        intervalDuration: const Duration(seconds: 5),
        foregroundNotificationConfig: const ForegroundNotificationConfig(
          notificationTitle: "VMS live tracking active",
          notificationText: "Your trip location is being shared with dispatch.",
          enableWakeLock: true,
        ),
      );
    }

    return const LocationSettings(
      accuracy: LocationAccuracy.high,
      distanceFilter: 0,
    );
  }

  Future<void> _primeLatestPosition() async {
    try {
      latestPosition = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.low,
          timeLimit: Duration(seconds: 5),
        ),
      );
      final position = latestPosition;
      if (position != null) {
        onPositionChanged?.call(position);
      }
    } catch (_) {
      // The foreground stream or later last-known lookup can still provide a usable fix.
    }
  }

  Future<void> stop() async {
    await _subscription?.cancel();
    _subscription = null;
    latestPosition = null;
  }
}
