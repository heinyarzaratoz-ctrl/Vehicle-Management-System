import "package:flutter/foundation.dart";
import "package:flutter_local_notifications/flutter_local_notifications.dart";
import "package:shared_preferences/shared_preferences.dart";
import "package:timezone/data/latest.dart" as tz;
import "package:timezone/timezone.dart" as tz;

import "../models/task.dart";

class NotificationService {
  NotificationService() : _plugin = FlutterLocalNotificationsPlugin();

  final FlutterLocalNotificationsPlugin _plugin;
  bool _initialized = false;

  static const _announcedKey = "vms_announced_task_ids";
  static const _scheduledReminderKey = "vms_scheduled_reminder_task_ids";
  static const _shownReminderKey = "vms_shown_reminder_task_ids";
  static const _assignedChannelId = "assigned_tasks";
  static const _reminderChannelId = "trip_reminders";
  static const _businessTimezone = "Asia/Rangoon";

  Future<void> initialize() async {
    if (_initialized || kIsWeb) {
      return;
    }

    tz.initializeTimeZones();
    tz.setLocalLocation(tz.getLocation(_businessTimezone));

    const androidSettings =
        AndroidInitializationSettings("@mipmap/ic_launcher");
    const settings = InitializationSettings(android: androidSettings);
    await _plugin.initialize(settings);

    final androidPlugin = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    await androidPlugin?.requestNotificationsPermission();
    await androidPlugin?.createNotificationChannel(
      const AndroidNotificationChannel(
        _assignedChannelId,
        "Assigned tasks",
        description: "Alerts the driver when a new task is assigned.",
        importance: Importance.max,
      ),
    );
    await androidPlugin?.createNotificationChannel(
      const AndroidNotificationChannel(
        _reminderChannelId,
        "Trip reminders",
        description:
            "Reminds the driver shortly before the scheduled trip time.",
        importance: Importance.max,
      ),
    );

    _initialized = true;
  }

  Future<void> syncTaskNotifications({
    required List<TaskModel> previousTasks,
    required List<TaskModel> currentTasks,
  }) async {
    if (kIsWeb) {
      return;
    }

    await initialize();

    final previousIds = previousTasks.map((task) => task.id).toSet();
    final prefs = await SharedPreferences.getInstance();
    final announced = prefs.getStringList(_announcedKey)?.toSet() ?? <String>{};
    final scheduledReminders =
        prefs.getStringList(_scheduledReminderKey)?.toSet() ?? <String>{};
    final shownReminders =
        prefs.getStringList(_shownReminderKey)?.toSet() ?? <String>{};
    final currentIds = currentTasks.map((task) => task.id.toString()).toSet();

    announced.removeWhere((taskId) => !currentIds.contains(taskId));
    scheduledReminders.removeWhere((reminderKey) {
      final taskId = reminderKey.split(":").first;
      return !currentIds.contains(taskId);
    });
    shownReminders.removeWhere((reminderKey) {
      final taskId = reminderKey.split(":").first;
      return !currentIds.contains(taskId);
    });

    for (final task in currentTasks) {
      final taskKey = task.id.toString();
      final isNewAssignment = !announced.contains(taskKey) &&
          (!previousIds.contains(task.id) || previousTasks.isEmpty);

      if (isNewAssignment) {
        await _plugin.show(
          100000 + task.id,
          "New assigned trip",
          "${task.title} has been assigned to you.",
          const NotificationDetails(
            android: AndroidNotificationDetails(
              _assignedChannelId,
              "Assigned tasks",
              channelDescription:
                  "Alerts the driver when a new task is assigned.",
              importance: Importance.max,
              priority: Priority.high,
            ),
          ),
        );
        announced.add(taskKey);
      }

      if (task.scheduledAt != null) {
        final reminderKey = "$taskKey:${task.scheduledAt}";
        final scheduledAt = DateTime.parse(task.scheduledAt!).toLocal();
        final reminderAt = scheduledAt.subtract(const Duration(minutes: 15));
        final now = DateTime.now();
        if (reminderAt.isAfter(now)) {
          if (scheduledReminders.contains(reminderKey)) {
            continue;
          }
          await _plugin.zonedSchedule(
            200000 + task.id,
            "Upcoming trip reminder",
            "${task.title} starts in 15 minutes.",
            tz.TZDateTime.from(reminderAt, tz.local),
            const NotificationDetails(
              android: AndroidNotificationDetails(
                _reminderChannelId,
                "Trip reminders",
                channelDescription:
                    "Reminds the driver shortly before the scheduled trip time.",
                importance: Importance.max,
                priority: Priority.high,
              ),
            ),
            androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
            uiLocalNotificationDateInterpretation:
                UILocalNotificationDateInterpretation.absoluteTime,
          );
          scheduledReminders.removeWhere((item) => item.startsWith("$taskKey:"));
          scheduledReminders.add(reminderKey);
        } else if (scheduledAt.isAfter(now) && !shownReminders.contains(reminderKey)) {
          await _plugin.show(
            200000 + task.id,
            "Upcoming trip reminder",
            "${task.title} starts in less than 15 minutes.",
            const NotificationDetails(
              android: AndroidNotificationDetails(
                _reminderChannelId,
                "Trip reminders",
                channelDescription:
                    "Reminds the driver shortly before the scheduled trip time.",
                importance: Importance.max,
                priority: Priority.high,
              ),
            ),
          );
          shownReminders.removeWhere((item) => item.startsWith("$taskKey:"));
          shownReminders.add(reminderKey);
        }
      }
    }

    await prefs.setStringList(_announcedKey, announced.toList()..sort());
    await prefs.setStringList(
        _scheduledReminderKey, scheduledReminders.toList()..sort());
    await prefs.setStringList(_shownReminderKey, shownReminders.toList()..sort());
  }

  Future<void> showForegroundAlert({
    required String title,
    required String body,
  }) async {
    if (kIsWeb) {
      return;
    }

    await initialize();
    await _plugin.show(
      DateTime.now().millisecondsSinceEpoch.remainder(1000000),
      title,
      body,
      const NotificationDetails(
        android: AndroidNotificationDetails(
          _assignedChannelId,
          "Assigned tasks",
          channelDescription: "Alerts the driver when a new task is assigned.",
          importance: Importance.max,
          priority: Priority.high,
        ),
      ),
    );
  }
}
