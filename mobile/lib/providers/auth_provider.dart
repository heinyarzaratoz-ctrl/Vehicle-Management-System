import "package:flutter/foundation.dart";

import "../services/api_service.dart";

class AuthProvider extends ChangeNotifier {
  AuthProvider(
    this._apiService, {
    String? email,
    String? role,
    String? fullName,
    String? employeeId,
    String? department,
    required bool isAuthenticated,
  })
      : _email = email,
        _role = role,
        _fullName = fullName,
        _employeeId = employeeId,
        _department = department,
        _isAuthenticated = isAuthenticated,
        _isInitialized = true;

  final ApiService _apiService;
  bool _isInitialized = false;
  bool _isAuthenticated = false;
  bool _isBusy = false;
  String? _email;
  String? _role;
  String? _fullName;
  String? _employeeId;
  String? _department;

  bool get isInitialized => _isInitialized;
  bool get isAuthenticated => _isAuthenticated;
  bool get isBusy => _isBusy;
  String? get email => _email;
  String? get role => _role;
  String? get fullName => _fullName;
  String? get employeeId => _employeeId;
  String? get department => _department;

  Future<void> refreshProfile() async {
    if (!_isAuthenticated) {
      return;
    }
    final user = await _apiService.getCurrentUser();
    _role = user["role"] as String?;
    _fullName = user["full_name"] as String?;
    _employeeId = user["employee_id"] as String?;
    _department = user["department"] as String?;
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    _isBusy = true;
    notifyListeners();
    try {
      final user = await _apiService.login(email, password);
      _isAuthenticated = true;
      _email = email;
      _role = user["role"] as String?;
      _fullName = user["full_name"] as String?;
      _employeeId = user["employee_id"] as String?;
      _department = user["department"] as String?;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<void> logout() async {
    await _apiService.logout();
    _isAuthenticated = false;
    _email = null;
    _role = null;
    _fullName = null;
    _employeeId = null;
    _department = null;
    notifyListeners();
  }
}
