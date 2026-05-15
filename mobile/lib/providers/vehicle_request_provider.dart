import "package:flutter/foundation.dart";

import "../models/attachment_file.dart";
import "../models/vehicle_request.dart";
import "../services/api_service.dart";

class VehicleRequestProvider extends ChangeNotifier {
  VehicleRequestProvider(this._apiService);

  final ApiService _apiService;

  List<VehicleRequestModel> requests = [];
  bool isBusy = false;
  String? message;

  Future<void> refresh() async {
    isBusy = true;
    notifyListeners();
    try {
      final response = await _apiService.getVehicleRequests();
      requests = response.map((item) => VehicleRequestModel.fromJson(item as Map<String, dynamic>)).toList();
    } finally {
      isBusy = false;
      notifyListeners();
    }
  }

  Future<void> createRequest({
    String? requesterName,
    String? employeeId,
    required String purpose,
    required String originName,
    required String destinationName,
    List<String> stopPoints = const [],
    required DateTime requestedAt,
    DateTime? arrivalAt,
    required int passengerCount,
    String? requestedVehicleType,
    String? remark,
    AttachmentFile? attachment,
    String? notes,
  }) async {
    message = null;
    final fields = <String, String>{
      if (requesterName != null && requesterName.isNotEmpty) "requester_name": requesterName,
      if (employeeId != null && employeeId.isNotEmpty) "employee_id": employeeId,
      "purpose": purpose,
      "origin_name": originName,
      "destination_name": destinationName,
      if (stopPoints.isNotEmpty) "stop_points": stopPoints.join("\n"),
      "requested_at": requestedAt.toIso8601String(),
      if (arrivalAt != null) "arrival_at": arrivalAt.toIso8601String(),
      "passenger_count": passengerCount.toString(),
      if (requestedVehicleType != null && requestedVehicleType.isNotEmpty) "requested_vehicle_type": requestedVehicleType,
      if (remark != null && remark.isNotEmpty) "remark": remark,
      if (notes != null && notes.isNotEmpty) "notes": notes,
    };
    await _apiService.createVehicleRequestForm(fields, attachment: attachment);
    message = "Vehicle request submitted.";
    await refresh();
  }
}
