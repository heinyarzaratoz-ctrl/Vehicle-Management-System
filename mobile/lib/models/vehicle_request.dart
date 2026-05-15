class VehicleRequestModel {
  final int id;
  final String? requesterName;
  final String? employeeId;
  final String? department;
  final String? approverName;
  final String purpose;
  final String originName;
  final String destinationName;
  final List<String> stopPoints;
  final String requestedAt;
  final String? arrivalAt;
  final int passengerCount;
  final String? activityDescription;
  final String? requestedVehicleType;
  final String? remark;
  final String? attachmentName;
  final int? attachmentSizeBytes;
  final String status;
  final String? assignedVehicleName;
  final String? assignedVehiclePlate;
  final String? assignedDriverName;
  final String? assignedDriverPhone;
  final int? assignedTaskId;
  final String? assignedTaskStatus;
  final String? assignedTripStatus;

  const VehicleRequestModel({
    required this.id,
    required this.requesterName,
    required this.employeeId,
    required this.department,
    required this.approverName,
    required this.purpose,
    required this.originName,
    required this.destinationName,
    required this.stopPoints,
    required this.requestedAt,
    required this.arrivalAt,
    required this.passengerCount,
    required this.activityDescription,
    required this.requestedVehicleType,
    required this.remark,
    required this.attachmentName,
    required this.attachmentSizeBytes,
    required this.status,
    required this.assignedVehicleName,
    required this.assignedVehiclePlate,
    required this.assignedDriverName,
    required this.assignedDriverPhone,
    required this.assignedTaskId,
    required this.assignedTaskStatus,
    required this.assignedTripStatus,
  });

  factory VehicleRequestModel.fromJson(Map<String, dynamic> json) {
    return VehicleRequestModel(
      id: json["id"] as int,
      requesterName: (json["requester_name"] ?? json["requestor_name"]) as String?,
      employeeId: json["employee_id"] as String?,
      department: json["department"] as String?,
      approverName: json["approver_name"] as String?,
      purpose: json["purpose"] as String,
      originName: json["origin_name"] as String,
      destinationName: json["destination_name"] as String,
      stopPoints: ((json["stop_points"] as List<dynamic>?) ?? []).map((item) => item.toString()).toList(),
      requestedAt: json["requested_at"] as String,
      arrivalAt: json["arrival_at"] as String?,
      passengerCount: json["passenger_count"] as int,
      activityDescription: json["activity_description"] as String?,
      requestedVehicleType: json["requested_vehicle_type"] as String?,
      remark: json["remark"] as String?,
      attachmentName: json["attachment_name"] as String?,
      attachmentSizeBytes: json["attachment_size_bytes"] as int?,
      status: json["status"] as String,
      assignedVehicleName: json["assigned_vehicle_name"] as String?,
      assignedVehiclePlate: json["assigned_vehicle_plate"] as String?,
      assignedDriverName: json["assigned_driver_name"] as String?,
      assignedDriverPhone: json["assigned_driver_phone"] as String?,
      assignedTaskId: json["assigned_task_id"] as int?,
      assignedTaskStatus: json["assigned_task_status"] as String?,
      assignedTripStatus: json["assigned_trip_status"] as String?,
    );
  }
}
