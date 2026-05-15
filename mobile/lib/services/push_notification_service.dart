import "dart:async";

import "package:firebase_core/firebase_core.dart";
import "package:firebase_messaging/firebase_messaging.dart";
import "package:flutter/foundation.dart";

import "api_service.dart";
import "notification_service.dart";

class PushNotificationService {
  PushNotificationService(this._apiService, this._notificationService);

  final ApiService _apiService;
  final NotificationService _notificationService;
  final StreamController<PushNotificationAlert> _alerts =
      StreamController<PushNotificationAlert>.broadcast();
  final Map<String, DateTime> _recentMessages = {};
  bool _initialized = false;

  Stream<PushNotificationAlert> get alerts => _alerts.stream;

  Future<void> initialize() async {
    if (_initialized || kIsWeb) {
      return;
    }

    try {
      await Firebase.initializeApp();
    } catch (error) {
      debugPrint("Firebase push notifications disabled: $error");
      _initialized = true;
      return;
    }

    final messaging = FirebaseMessaging.instance;
    await messaging.requestPermission(alert: true, badge: true, sound: true);

    final token = await messaging.getToken();
    if (token != null && token.isNotEmpty) {
      await _apiService.registerDeviceToken(token, platform: defaultTargetPlatform.name);
    }

    FirebaseMessaging.instance.onTokenRefresh.listen((token) async {
      if (token.isNotEmpty) {
        await _apiService.registerDeviceToken(token, platform: defaultTargetPlatform.name);
      }
    });

    FirebaseMessaging.onMessage.listen((message) async {
      final title = message.notification?.title ?? message.data["title"] ?? "New assigned trip";
      final body = message.notification?.body ?? message.data["body"] ?? "A new task has been assigned to you.";
      final messageKey =
          "${message.data["type"] ?? "push"}:${message.data["task_id"] ?? message.data["vehicle_request_id"] ?? message.messageId ?? body}";
      if (_isDuplicate(messageKey)) {
        return;
      }
      await _notificationService.showForegroundAlert(title: title, body: body);
      _alerts.add(
        PushNotificationAlert(
          title: title,
          body: body,
          taskId: message.data["task_id"],
          vehicleRequestId: message.data["vehicle_request_id"],
          type: message.data["type"],
        ),
      );
    });

    _initialized = true;
  }

  bool _isDuplicate(String messageKey) {
    final now = DateTime.now();
    _recentMessages.removeWhere((_, seenAt) => now.difference(seenAt) > const Duration(seconds: 20));
    if (_recentMessages.containsKey(messageKey)) {
      return true;
    }
    _recentMessages[messageKey] = now;
    return false;
  }
}

class PushNotificationAlert {
  const PushNotificationAlert({
    required this.title,
    required this.body,
    this.taskId,
    this.vehicleRequestId,
    this.type,
  });

  final String title;
  final String body;
  final String? taskId;
  final String? vehicleRequestId;
  final String? type;
}
