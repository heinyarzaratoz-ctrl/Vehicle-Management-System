import "dart:convert";

import "package:shared_preferences/shared_preferences.dart";

import "api_service.dart";

class GpsQueueService {
  static const _storageKey = "gps_queue";

  Future<List<Map<String, dynamic>>> loadQueue() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getStringList(_storageKey) ?? [];
    return raw.map((entry) => jsonDecode(entry) as Map<String, dynamic>).toList();
  }

  Future<void> enqueue(Map<String, dynamic> payload) async {
    final prefs = await SharedPreferences.getInstance();
    final current = prefs.getStringList(_storageKey) ?? [];
    current.add(jsonEncode(payload));
    await prefs.setStringList(_storageKey, current);
  }

  Future<void> flush(ApiService apiService) async {
    final queue = await loadQueue();
    final remaining = <String>[];

    for (final item in queue) {
      try {
        await apiService.uploadGps(item["trip_id"] as int, {
          "latitude": item["latitude"],
          "longitude": item["longitude"],
          "speed_kph": item["speed_kph"],
          "heading": item["heading"],
          "odometer_km": item["odometer_km"],
          "recorded_at": item["recorded_at"],
        });
      } catch (_) {
        remaining.add(jsonEncode(item));
      }
    }

    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList(_storageKey, remaining);
  }
}
