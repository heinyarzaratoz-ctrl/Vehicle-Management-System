class RoutePointModel {
  final double latitude;
  final double longitude;

  const RoutePointModel({
    required this.latitude,
    required this.longitude,
  });
}

class RoutePolylineModel {
  final List<RoutePointModel> points;
  final double? durationMinutes;

  const RoutePolylineModel({
    required this.points,
    required this.durationMinutes,
  });

  factory RoutePolylineModel.fromJson(Map<String, dynamic>? json) {
    final coordinates = json?["coordinates"] as List<dynamic>? ?? const [];
    return RoutePolylineModel(
      points: coordinates
          .whereType<List<dynamic>>()
          .where((coordinate) => coordinate.length >= 2)
          .map(
            (coordinate) => RoutePointModel(
              latitude: (coordinate[1] as num).toDouble(),
              longitude: (coordinate[0] as num).toDouble(),
            ),
          )
          .toList(),
      durationMinutes: (json?["duration_minutes"] as num?)?.toDouble(),
    );
  }
}

class TripModel {
  final int id;
  final int taskId;
  final String status;
  final double actualDistanceKm;
  final double? verifiedDistanceKm;
  final double deviationPercent;
  final String? startedAt;
  final String? completedAt;
  final double? endKilo;
  final String? completionAttachmentName;
  final int? completionAttachmentSizeBytes;
  final int currentStopOrder;
  final int totalStops;
  final RoutePolylineModel? routePolyline;

  const TripModel({
    required this.id,
    required this.taskId,
    required this.status,
    required this.actualDistanceKm,
    required this.verifiedDistanceKm,
    required this.deviationPercent,
    required this.startedAt,
    required this.completedAt,
    required this.endKilo,
    required this.completionAttachmentName,
    required this.completionAttachmentSizeBytes,
    required this.currentStopOrder,
    required this.totalStops,
    required this.routePolyline,
  });

  factory TripModel.fromJson(Map<String, dynamic> json) {
    return TripModel(
      id: json["id"] as int,
      taskId: json["task_id"] as int,
      status: json["status"] as String,
      actualDistanceKm: (json["actual_distance_km"] as num).toDouble(),
      verifiedDistanceKm: (json["verified_distance_km"] as num?)?.toDouble(),
      deviationPercent: (json["deviation_percent"] as num).toDouble(),
      startedAt: json["started_at"] as String?,
      completedAt: json["completed_at"] as String?,
      endKilo: (json["end_kilo"] as num?)?.toDouble(),
      completionAttachmentName: json["completion_attachment_name"] as String?,
      completionAttachmentSizeBytes: json["completion_attachment_size_bytes"] as int?,
      currentStopOrder: json["current_stop_order"] as int? ?? 1,
      totalStops: json["total_stops"] as int? ?? 1,
      routePolyline: json["route_polyline"] == null ? null : RoutePolylineModel.fromJson(json["route_polyline"] as Map<String, dynamic>),
    );
  }

  TripModel copyWith({
    String? status,
    double? actualDistanceKm,
    double? verifiedDistanceKm,
    double? deviationPercent,
    String? startedAt,
    String? completedAt,
    double? endKilo,
    String? completionAttachmentName,
    int? completionAttachmentSizeBytes,
    int? currentStopOrder,
    int? totalStops,
    RoutePolylineModel? routePolyline,
  }) {
    return TripModel(
      id: id,
      taskId: taskId,
      status: status ?? this.status,
      actualDistanceKm: actualDistanceKm ?? this.actualDistanceKm,
      verifiedDistanceKm: verifiedDistanceKm ?? this.verifiedDistanceKm,
      deviationPercent: deviationPercent ?? this.deviationPercent,
      startedAt: startedAt ?? this.startedAt,
      completedAt: completedAt ?? this.completedAt,
      endKilo: endKilo ?? this.endKilo,
      completionAttachmentName: completionAttachmentName ?? this.completionAttachmentName,
      completionAttachmentSizeBytes: completionAttachmentSizeBytes ?? this.completionAttachmentSizeBytes,
      currentStopOrder: currentStopOrder ?? this.currentStopOrder,
      totalStops: totalStops ?? this.totalStops,
      routePolyline: routePolyline ?? this.routePolyline,
    );
  }
}
