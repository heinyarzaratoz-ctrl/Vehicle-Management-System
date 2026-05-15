class TaskStopModel {
  final int id;
  final int stopOrder;
  final String name;
  final double latitude;
  final double longitude;
  final int? geofenceId;
  final String? completedAt;
  final int? actualArrivalOrder;

  const TaskStopModel({
    required this.id,
    required this.stopOrder,
    required this.name,
    required this.latitude,
    required this.longitude,
    required this.geofenceId,
    required this.completedAt,
    required this.actualArrivalOrder,
  });

  factory TaskStopModel.fromJson(Map<String, dynamic> json) {
    return TaskStopModel(
      id: json["id"] as int,
      stopOrder: json["stop_order"] as int,
      name: json["name"] as String,
      latitude: (json["latitude"] as num).toDouble(),
      longitude: (json["longitude"] as num).toDouble(),
      geofenceId: json["geofence_id"] as int?,
      completedAt: json["completed_at"] as String?,
      actualArrivalOrder: json["actual_arrival_order"] as int?,
    );
  }

  TaskStopModel copyWith({
    String? completedAt,
    int? actualArrivalOrder,
  }) {
    return TaskStopModel(
      id: id,
      stopOrder: stopOrder,
      name: name,
      latitude: latitude,
      longitude: longitude,
      geofenceId: geofenceId,
      completedAt: completedAt ?? this.completedAt,
      actualArrivalOrder: actualArrivalOrder ?? this.actualArrivalOrder,
    );
  }
}

class TaskModel {
  final int id;
  final String title;
  final String? description;
  final String originName;
  final String destinationName;
  final double originLatitude;
  final double originLongitude;
  final double destinationLatitude;
  final double destinationLongitude;
  final String? scheduledAt;
  final String status;
  final double? estimatedDistanceKm;
  final List<TaskStopModel> stops;

  const TaskModel({
    required this.id,
    required this.title,
    required this.description,
    required this.originName,
    required this.destinationName,
    required this.originLatitude,
    required this.originLongitude,
    required this.destinationLatitude,
    required this.destinationLongitude,
    required this.scheduledAt,
    required this.status,
    required this.estimatedDistanceKm,
    required this.stops,
  });

  factory TaskModel.fromJson(Map<String, dynamic> json) {
    return TaskModel(
      id: json["id"] as int,
      title: json["title"] as String,
      description: json["description"] as String?,
      originName: json["origin_name"] as String,
      destinationName: json["destination_name"] as String,
      originLatitude: (json["origin_latitude"] as num).toDouble(),
      originLongitude: (json["origin_longitude"] as num).toDouble(),
      destinationLatitude: (json["destination_latitude"] as num).toDouble(),
      destinationLongitude: (json["destination_longitude"] as num).toDouble(),
      scheduledAt: json["scheduled_at"] as String?,
      status: json["status"] as String,
      estimatedDistanceKm: (json["estimated_distance_km"] as num?)?.toDouble(),
      stops: ((json["stops"] as List<dynamic>? ?? const []).map((item) => TaskStopModel.fromJson(item as Map<String, dynamic>))).toList(),
    );
  }

  TaskModel copyWith({
    String? status,
    List<TaskStopModel>? stops,
  }) {
    return TaskModel(
      id: id,
      title: title,
      description: description,
      originName: originName,
      destinationName: destinationName,
      originLatitude: originLatitude,
      originLongitude: originLongitude,
      destinationLatitude: destinationLatitude,
      destinationLongitude: destinationLongitude,
      scheduledAt: scheduledAt,
      status: status ?? this.status,
      estimatedDistanceKm: estimatedDistanceKm,
      stops: stops ?? this.stops,
    );
  }
}
