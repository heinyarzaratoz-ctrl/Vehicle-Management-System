import "dart:async";
import "dart:convert";

import "package:flutter/foundation.dart";
import "package:http/http.dart" as http;
import "package:shared_preferences/shared_preferences.dart";

import "../models/attachment_file.dart";

class ApiClientException implements Exception {
  const ApiClientException(this.message);

  final String message;

  @override
  String toString() => message;
}

class ApiService {
  ApiService({String? baseUrl})
      : _baseUrl = _resolveBaseUrl(baseUrl);

  final String _baseUrl;

  static String _resolveBaseUrl(String? configuredBaseUrl) {
    const buildTimeBaseUrl = String.fromEnvironment("API_BASE_URL", defaultValue: "");
    if (buildTimeBaseUrl.isNotEmpty) {
      return _normalizeBaseUrl(buildTimeBaseUrl);
    }

    if (configuredBaseUrl != null && configuredBaseUrl.trim().isNotEmpty) {
      return _normalizeBaseUrl(configuredBaseUrl);
    }

    if (kIsWeb) {
      return "http://localhost:8000";
    }
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return "http://10.0.2.2:8000";
      case TargetPlatform.windows:
      case TargetPlatform.macOS:
      case TargetPlatform.linux:
        return "http://localhost:8000";
      default:
        return "http://localhost:8000";
    }
  }

  static String _normalizeBaseUrl(String value) {
    final trimmed = value.trim().replaceFirst(RegExp(r"/+$"), "");
    if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
      return trimmed;
    }
    return "http://$trimmed";
  }

  static String _responseErrorMessage(String fallback, String body) {
    try {
      final payload = jsonDecode(body);
      if (payload is Map<String, dynamic>) {
        final detail = payload["detail"];
        if (detail is String && detail.trim().isNotEmpty) {
          return detail;
        }
      }
    } catch (_) {
      // Keep the caller-facing fallback when the server does not return JSON.
    }
    return fallback;
  }

  Future<String?> _token() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString("vms_token");
  }

  Future<Map<String, String>> _headers() async {
    final token = await _token();
    return {
      "Content-Type": "application/json",
      if (token != null) "Authorization": "Bearer $token",
    };
  }

  Future<Map<String, String>> _authHeaders() async {
    final token = await _token();
    return {
      if (token != null) "Authorization": "Bearer $token",
    };
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    late final http.Response response;
    try {
      response = await http.post(
        Uri.parse("$_baseUrl/api/auth/login"),
        headers: {
          "Content-Type": "application/json",
        },
        body: jsonEncode({
          "email": email.trim(),
          "password": password,
        }),
      ).timeout(const Duration(seconds: 12));
    } catch (error) {
      debugPrint("VMS login request failed: $error");
      throw const ApiClientException(
        "Unable to reach VMS server. Please check your network connection or contact your administrator.",
      );
    }

    if (response.statusCode != 200) {
      debugPrint("VMS login rejected with ${response.statusCode}: ${response.body}");
      if (response.statusCode == 401 || response.statusCode == 403 || response.statusCode == 422) {
        throw const ApiClientException(
          "Unable to sign in. Please check your email and password or contact your administrator.",
        );
      }
      throw const ApiClientException(
        "VMS server is unavailable. Please try again or contact your administrator.",
      );
    }

    final payload = jsonDecode(response.body);

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString("vms_token", payload["access_token"]);
    await prefs.setString("vms_email", email);
    final me = await getCurrentUser();
    await prefs.setString("vms_role", me["role"] as String);
    await prefs.setString("vms_full_name", (me["full_name"] as String?) ?? "");
    await prefs.setString("vms_employee_id", (me["employee_id"] as String?) ?? "");
    await prefs.setString("vms_department", (me["department"] as String?) ?? "");
    return me;
  }

  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove("vms_token");
    await prefs.remove("vms_email");
    await prefs.remove("vms_role");
    await prefs.remove("vms_full_name");
    await prefs.remove("vms_employee_id");
    await prefs.remove("vms_department");
  }

  Future<Map<String, dynamic>> getCurrentUser() async {
    final response = await http.get(Uri.parse("$_baseUrl/api/auth/me"), headers: await _headers());
    if (response.statusCode != 200) {
      throw Exception("Unable to fetch user profile: ${response.body}");
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<List<dynamic>> getVehicleRequests() async {
    final response = await http.get(Uri.parse("$_baseUrl/api/vehicle-requests"), headers: await _headers());
    if (response.statusCode != 200) {
      throw Exception("Unable to fetch vehicle requests: ${response.body}");
    }
    return jsonDecode(response.body) as List<dynamic>;
  }

  Future<Map<String, dynamic>> createVehicleRequest(Map<String, dynamic> payload) async {
    final response = await http.post(
      Uri.parse("$_baseUrl/api/vehicle-requests"),
      headers: await _headers(),
      body: jsonEncode(payload),
    );
    if (response.statusCode != 200) {
      throw Exception("Unable to create vehicle request: ${response.body}");
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> createVehicleRequestForm(
    Map<String, String> fields, {
    AttachmentFile? attachment,
  }) async {
    final request = http.MultipartRequest(
      "POST",
      Uri.parse("$_baseUrl/api/vehicle-requests/form"),
    );
    request.headers.addAll(await _authHeaders());
    request.fields.addAll(fields);
    if (attachment != null) {
      request.files.add(await _multipartAttachment("attachment", attachment));
    }

    final response = await request.send();
    final body = await response.stream.bytesToString();
    if (response.statusCode != 200) {
      throw Exception("Unable to create vehicle request: $body");
    }
    return jsonDecode(body) as Map<String, dynamic>;
  }

  Future<void> registerDeviceToken(String token,
      {required String platform}) async {
    final response = await http.post(
      Uri.parse("$_baseUrl/api/auth/device-token"),
      headers: await _headers(),
      body: jsonEncode({"token": token, "platform": platform}),
    );
    if (response.statusCode != 200) {
      throw Exception("Unable to register device token: ${response.body}");
    }
  }

  Future<List<dynamic>> getTasks() async {
    final response = await http.get(Uri.parse("$_baseUrl/api/tasks"),
        headers: await _headers());
    if (response.statusCode != 200) {
      throw Exception("Unable to fetch tasks: ${response.body}");
    }
    return jsonDecode(response.body) as List<dynamic>;
  }

  Future<List<dynamic>> getTrips() async {
    final response = await http.get(Uri.parse("$_baseUrl/api/trips"),
        headers: await _headers());
    if (response.statusCode != 200) {
      throw Exception("Unable to fetch trips: ${response.body}");
    }
    return jsonDecode(response.body) as List<dynamic>;
  }

  Future<Map<String, dynamic>> getTripDetail(int tripId) async {
    final response = await http.get(Uri.parse("$_baseUrl/api/trips/$tripId"), headers: await _headers());
    if (response.statusCode != 200) {
      throw Exception("Unable to fetch trip detail: ${response.body}");
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> tripAction(int tripId, String action,
      double latitude, double longitude, double? odometerKm) async {
    final response = await http.post(
      Uri.parse("$_baseUrl/api/trips/$tripId/$action"),
      headers: await _headers(),
      body: jsonEncode({
        "latitude": latitude,
        "longitude": longitude,
        "odometer_km": odometerKm,
      }),
    );
    if (response.statusCode != 200) {
      throw Exception("Trip action failed: ${response.body}");
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> arriveTripStop(
    int tripId,
    int stopId, {
    required double latitude,
    required double longitude,
    double? odometerKm,
  }) async {
    final response = await http.post(
      Uri.parse("$_baseUrl/api/trips/$tripId/stops/$stopId/arrive"),
      headers: await _headers(),
      body: jsonEncode({
        "latitude": latitude,
        "longitude": longitude,
        "odometer_km": odometerKm,
      }),
    );
    if (response.statusCode != 200) {
      throw Exception(_responseErrorMessage("Stop arrival failed.", response.body));
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> completeTripSubmission(
    int tripId, {
    required double latitude,
    required double longitude,
    required double odometerKm,
    required AttachmentFile attachment,
  }) async {
    final request = http.MultipartRequest(
      "POST",
      Uri.parse("$_baseUrl/api/trips/$tripId/complete-submission"),
    );
    request.headers.addAll(await _authHeaders());
    request.fields["latitude"] = latitude.toString();
    request.fields["longitude"] = longitude.toString();
    request.fields["odometer_km"] = odometerKm.toString();
    request.files.add(await _multipartAttachment("attachment", attachment));

    final response = await request.send();
    final body = await response.stream.bytesToString();
    if (response.statusCode != 200) {
      throw Exception("Trip completion failed: $body");
    }
    return jsonDecode(body) as Map<String, dynamic>;
  }

  Future<http.MultipartFile> _multipartAttachment(String field, AttachmentFile attachment) async {
    if (attachment.path != null) {
      return http.MultipartFile.fromPath(field, attachment.path!, filename: attachment.name);
    }
    final bytes = attachment.bytes;
    if (bytes != null) {
      return http.MultipartFile.fromBytes(field, bytes, filename: attachment.name);
    }
    throw Exception("Selected attachment is not readable.");
  }

  Future<void> uploadGps(int tripId, Map<String, dynamic> payload) async {
    final response = await http.post(
      Uri.parse("$_baseUrl/api/trips/$tripId/gps"),
      headers: await _headers(),
      body: jsonEncode(payload),
    );
    if (response.statusCode != 200) {
      throw Exception("GPS upload failed: ${response.body}");
    }
  }
}
